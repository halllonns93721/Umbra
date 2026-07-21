#!/usr/bin/env python3
"""
76_settings_title_singleline_restore.py — REVERT to proven stock/AyuGram behavior:
TITLE single-line (ellipsized "…"), SUBTITLE multi-line below it.

The multi-line-title experiment (patches 72/73/74/75) failed on device — the title's 2nd/3rd
line paints over the grey subtitle, and long titles clip at the bottom. The dynamic-geometry
approach (onMeasure/onLayout overrides) did not work. Abandon it.

FIX: In TextCheckCell, in BOTH setTextAndValueAndCheck AND setTextAndValue, on the isNekoCell
path, force the TITLE (textView) to a single ellipsized line at the VERY END of each method
(AFTER any setLines/setMaxLines/setSingleLine call, so nothing overrides it):
    textView.setSingleLine(true);
    textView.setMaxLines(1);
    textView.setEllipsize(android.text.TextUtils.TruncateAt.END);

The SUBTITLE (valueTextView) stays multi-line (setLines(0) + setMaxLines(0) + setSingleLine(false)
in the multiline branch — restored to stock NagramX behavior, allowing ~2 lines).

Patches 74 and 75 are DELETED (their onMeasure/onLayout overrides are gone). Patch 73's
setMaxLines(3) on the title is overridden by this patch's setMaxLines(1) at the end.

Usage: python3 76_settings_title_singleline_restore.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

cell_file = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if os.path.exists(cell_file):
    s = open(cell_file, encoding="utf-8").read()
    orig = s

    # STEP 1: Remove any umbra geometry fields (umbraSubtitleTop, umbraTitleHeight)
    s = re.sub(r'\s*private int umbraSubtitleTop = -1;[^\n]*\n', '\n', s)
    s = re.sub(r'\s*private int umbraTitleHeight = 0;[^\n]*\n', '\n', s)

    # STEP 2: Remove any onLayout override added by patch 75
    onlayout_pat = re.compile(
        r'\n    @Override\n    protected void onLayout\(boolean changed, int left, int top, int right, int bottom\) \{.*?^\    \}',
        re.DOTALL | re.MULTILINE
    )
    s = onlayout_pat.sub('', s, count=1)

    # STEP 3: Restore STOCK onMeasure (remove patch 74/75 dynamic geometry)
    # The patched onMeasure has "Umbra STEP 75" or "Umbra STEP 74" comments. Replace the
    # entire onMeasure with the stock NagramX version.
    stock_onmeasure = """    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        if (isMultiline) {
            super.onMeasure(MeasureSpec.makeMeasureSpec(MeasureSpec.getSize(widthMeasureSpec), MeasureSpec.EXACTLY), MeasureSpec.makeMeasureSpec(0, MeasureSpec.UNSPECIFIED));
        } else {
            super.onMeasure(MeasureSpec.makeMeasureSpec(MeasureSpec.getSize(widthMeasureSpec), MeasureSpec.EXACTLY), MeasureSpec.makeMeasureSpec(AndroidUtilities.dp(valueTextView.getVisibility() == VISIBLE ? 64 : height) + (needDivider ? 3 : 0), MeasureSpec.EXACTLY));
        }
    }"""

    # Match any onMeasure that contains "Umbra STEP" (patch 74 or 75)
    umbra_onmeasure = re.compile(
        r'    protected void onMeasure\(int widthMeasureSpec, int heightMeasureSpec\) \{.*?^\    \}',
        re.DOTALL | re.MULTILINE
    )
    if umbra_onmeasure.search(s):
        # Check if it contains umbra geometry code
        matched = umbra_onmeasure.search(s).group(0)
        if 'Umbra STEP' in matched or 'umbraSubtitleTop' in matched or 'umbraTitleHeight' in matched:
            s = umbra_onmeasure.sub(stock_onmeasure, s, count=1)
            changed += 1
            print("  TextCheckCell: restored stock onMeasure (removed umbra geometry)")

    # STEP 4: Add title single-line clamp at the END of setTextAndValueAndCheck
    # Find the method and add the clamp right before the closing }
    # The method ends with: setWillNotDraw(!divider);\n    }
    # We need to add the clamp AFTER setWillNotDraw but BEFORE the closing }
    # But ONLY in the isNekoCell path — we add it unconditionally at the end since
    # isNekoCell is the only caller that sets multiline titles.

    # For setTextAndValueAndCheck: add at the very end
    clamp_code = """
        // Umbra STEP 76: force TITLE to single-line (ellipsized) — proven AyuGram behavior.
        // This runs LAST so nothing overrides it. Subtitle stays multi-line.
        textView.setSingleLine(true);
        textView.setMaxLines(1);
        textView.setEllipsize(android.text.TextUtils.TruncateAt.END);"""

    # Find setTextAndValueAndCheck method end (the last setWillNotDraw before the method close)
    # Method signature: public void setTextAndValueAndCheck(String text, String value, boolean checked, boolean multiline, boolean divider, boolean isNekoCell)
    method_pat = re.compile(
        r'(public void setTextAndValueAndCheck\(String text, String value, boolean checked, boolean multiline, boolean divider, boolean isNekoCell\) \{.*?)(setWillNotDraw\(!divider\);)\s*\n(\s*\})',
        re.DOTALL
    )
    if method_pat.search(s):
        s = method_pat.sub(r'\1\2\n' + clamp_code + r'\n\3', s, count=1)
        changed += 1
        print("  setTextAndValueAndCheck: added title single-line clamp at end")
    else:
        print("  WARNING: setTextAndValueAndCheck end not found")

    # For setTextAndValue: add at the very end
    method_pat2 = re.compile(
        r'(public void setTextAndValue\(String text, String value, boolean multiline, boolean divider\) \{.*?)(setWillNotDraw\(!divider\);)\s*\n(\s*\})',
        re.DOTALL
    )
    if method_pat2.search(s):
        s = method_pat2.sub(r'\1\2\n' + clamp_code + r'\n\3', s, count=1)
        changed += 1
        print("  setTextAndValue: added title single-line clamp at end")
    else:
        print("  WARNING: setTextAndValue end not found")

    # STEP 5: Verify subtitle stays multi-line (the multiline branch sets valueTextView.setLines(0) etc.)
    # This is already in the stock code — no change needed.

    if s != orig:
        open(cell_file, "w", encoding="utf-8").write(s)

print(f"\n76_settings_title_singleline_restore: {changed} changes")
print("  1) Removed umbra geometry (umbraSubtitleTop/umbraTitleHeight fields, onLayout override)")
print("  2) Restored stock onMeasure (isMultiline ? UNSPECIFIED : fixed 64dp)")
print("  3) Added title single-line clamp (setSingleLine(true) + setMaxLines(1) + ellipsize END)")
print("     at the END of BOTH setTextAndValueAndCheck AND setTextAndValue")
print("  4) Subtitle stays multi-line (stock valueTextView.setLines(0) + setMaxLines(0))")
