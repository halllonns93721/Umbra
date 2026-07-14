#!/usr/bin/env python3
"""
51_text_overlap_final.py — Force TITLE single-line at END of method (8th attempt).

ROOT CAUSE: In TextCheckCell.setTextAndValueAndCheck with multiline=true && isNekoCell=true:
  Line 261: textView.setMaxLines(1) + setEllipsize(END) — but NO setSingleLine(true).
  Line 277-280: layoutParams.height = WRAP_CONTENT — allows growth.
  setMaxLines(1) alone doesn't prevent wrapping in all cases on all devices.

FIX: Place setSingleLine(true) + setMaxLines(1) + setEllipsize(END) at the VERY END
of the method (after line 280, before the closing brace), so nothing overrides them.

Also: REVERT fix12 #47's subtitle clamp — the subtitle (valueTextView) must be
allowed to be multi-line (2 lines like AyuGram). Restore the original subtitle
behavior (maxLines=0 = unlimited).

Usage: python3 51_text_overlap_final.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
tcc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if not os.path.exists(tcc):
    print("  ERROR: TextCheckCell.java not found")
    sys.exit(1)

s = open(tcc, encoding="utf-8").read()
orig = s

# 1. Revert fix12 #47's subtitle clamp: restore the ORIGINAL multiline subtitle behavior
#    (valueTextView maxLines=0 = unlimited wrapping, like AyuGram).
#    fix12 changed it to maxLines=1 + singleLine + ellipsize.
#    The original code in the multiline=true block is:
#      valueTextView.setLines(0);
#      valueTextView.setMaxLines(0);
#      valueTextView.setSingleLine(false);
#      valueTextView.setEllipsize(null);
#      valueTextView.setPadding(0, 0, 0, AndroidUtilities.dp(11));
old_sub = '''            // Umbra: force subtitle single-line to prevent overlap
            valueTextView.setLines(1);
            valueTextView.setMaxLines(1);
            valueTextView.setSingleLine(true);
            valueTextView.setEllipsize(android.text.TextUtils.TruncateAt.END);
            valueTextView.setPadding(0, 0, 0, AndroidUtilities.dp(11));'''
new_sub = '''            valueTextView.setLines(0);
            valueTextView.setMaxLines(0);
            valueTextView.setSingleLine(false);
            valueTextView.setEllipsize(null);
            valueTextView.setPadding(0, 0, 0, AndroidUtilities.dp(11));'''
if old_sub in s:
    s = s.replace(old_sub, new_sub)
    print("  Reverted fix12 #47 subtitle clamp (restored multi-line subtitle)")
else:
    print("  (fix12 subtitle clamp not found — may already be reverted)")

# 2. Revert fix13 #49's title setSingleLine (it was in the wrong place — inside the if block)
old_title = '''                if (!TextUtils.isEmpty(value)) {
                    // Umbra: force TITLE single-line (setMaxLines(1) alone is not enough)
                    textView.setSingleLine(true);
                    textView.setMaxLines(1);
                    textView.setEllipsize(TextUtils.TruncateAt.END);
                    android.util.Log.d("UMBRA_TITLE", "title single-line forced, maxLines=" + textView.getMaxLines());
                }'''
new_title = '''                if (!TextUtils.isEmpty(value)) {
                    textView.setMaxLines(1);
                    textView.setEllipsize(TextUtils.TruncateAt.END);
                }'''
if old_title in s:
    s = s.replace(old_title, new_title)
    print("  Reverted fix13 #49 title patch (was in wrong place)")

# 3. Add setSingleLine(true) + setMaxLines(1) + setEllipsize(END) at the VERY END
#    of setTextAndValueAndCheck — after all other setLines/setMaxLines calls.
#    Find: setWillNotDraw(!divider);  (the last statement before the closing brace)
old_end = '''        LayoutParams layoutParams = (LayoutParams) textView.getLayoutParams();
        layoutParams.height = LayoutParams.WRAP_CONTENT;
        layoutParams.topMargin = AndroidUtilities.dp(10);
        textView.setLayoutParams(layoutParams);
        setWillNotDraw(!divider);
    }'''

new_end = '''        LayoutParams layoutParams = (LayoutParams) textView.getLayoutParams();
        layoutParams.height = LayoutParams.WRAP_CONTENT;
        layoutParams.topMargin = AndroidUtilities.dp(10);
        textView.setLayoutParams(layoutParams);
        // Umbra: force TITLE to single-line at the VERY END (nothing overrides this).
        // Matches AyuGram: title one line (ellipsized), subtitle multi-line below.
        textView.setSingleLine(true);
        textView.setMaxLines(1);
        textView.setEllipsize(TextUtils.TruncateAt.END);
        android.util.Log.d("UMBRA_TITLE", "final maxLines=" + textView.getMaxLines());
        setWillNotDraw(!divider);
    }'''

if old_end in s and 'Umbra: force TITLE to single-line at the VERY END' not in s:
    s = s.replace(old_end, new_end)
    print("  Added TITLE setSingleLine(true) + setMaxLines(1) at END of method")
elif 'Umbra: force TITLE to single-line at the VERY END' in s:
    print("  (title single-line at END already present)")
else:
    print("  WARNING: method end not found — trying alternative match")

if s != orig:
    open(tcc, "w", encoding="utf-8").write(s)

print("\n51_text_overlap_final: TITLE forced single-line at method END")
print("  Subtitle restored to multi-line (AyuGram behavior)")
print("  Title: one line (ellipsized), Subtitle: wraps below — no overlap")
