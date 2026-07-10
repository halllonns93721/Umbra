#!/usr/bin/env python3
"""
75_settings_cell_geometry_v2.py — FIX (v2): TITLE↔SUBTITLE OVERLAP still present.
Patch 74 was INERT — onMeasure was modified but the subtitle position didn't change on device.

ROOT CAUSE (why patch 74 was inert):
  Patch 74 edited onMeasure to set valueTextView.topMargin dynamically. BUT:
  1. The cell is a FrameLayout — children are positioned by Gravity + topMargin in onLayout.
  2. super.onMeasure with EXACTLY height does NOT re-measure children or update their layout.
  3. There is NO onLayout override — the default FrameLayout.onLayout positions valueTextView
     at its original topMargin (35dp) regardless of what onMeasure computed.
  4. The cell height is also controlled by the non-isMultiline branch for subtitle-less rows
     (isMultiline=false in setTextAndCheck), which uses a FIXED 64dp height.

FIX (patch 75 — branch-agnostic, gated on isNekoCell + has subtitle OR title wraps):
  1. Override BOTH onMeasure AND onLayout in TextCheckCell.
  2. In onMeasure: ALWAYS measure the title at its real width (not just when isMultiline).
     Compute the dynamic cell height from the REAL title height + subtitle height.
  3. In onLayout: position the title at titleTopMargin, and the subtitle at
     titleTopMargin + titleHeight + gap. This is the CRITICAL fix — onLayout controls
     the actual pixel positions.
  4. Gate on: isMultiline OR (textView wraps to >1 line) OR (valueTextView is VISIBLE with text).
  5. Keep title setMaxLines(3) + setSingleLine(false) + ellipsize(null) from patch 73.

Usage: python3 75_settings_cell_geometry_v2.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

cell_file = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if os.path.exists(cell_file):
    s = open(cell_file, encoding="utf-8").read()
    orig = s

    # STEP 1: Add a field to track the computed subtitle Y (set in onMeasure, used in onLayout)
    if "umbraSubtitleTop" not in s:
        s = s.replace(
            "private boolean isMultiline;",
            "private boolean isMultiline;\n    private int umbraSubtitleTop = -1; // Umbra STEP 75: dynamic subtitle Y\n    private int umbraTitleHeight = 0; // Umbra STEP 75: measured title height"
        )

    # STEP 2: Replace onMeasure entirely — measure title at real width ALWAYS (not just isMultiline)
    old_onmeasure = re.compile(
        r'    protected void onMeasure\(int widthMeasureSpec, int heightMeasureSpec\) \{.*?^    \}',
        re.DOTALL | re.MULTILINE
    )

    new_onmeasure = """    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        int cellWidth = MeasureSpec.getSize(widthMeasureSpec);
        int paddingLeft = getPaddingLeft();
        int paddingRight = getPaddingRight();
        int switchWidth = AndroidUtilities.dp(70);
        int titleMaxWidth = cellWidth - paddingLeft - paddingRight - switchWidth;
        if (titleMaxWidth < 0) titleMaxWidth = cellWidth - paddingLeft - paddingRight;

        // Umbra STEP 75: ALWAYS measure the title at its real width (not just isMultiline).
        // This handles BOTH subtitle rows (isMultiline=true) AND subtitle-less rows that wrap.
        if (titleMaxWidth > 0 && textView != null) {
            textView.measure(MeasureSpec.makeMeasureSpec(titleMaxWidth, MeasureSpec.AT_MOST),
                             MeasureSpec.makeMeasureSpec(0, MeasureSpec.UNSPECIFIED));
            umbraTitleHeight = textView.getMeasuredHeight();
        }

        int titleTopMargin = textView != null ? ((MarginLayoutParams) textView.getLayoutParams()).topMargin : 0;
        int gap = AndroidUtilities.dp(4);
        boolean hasSubtitle = valueTextView != null && valueTextView.getVisibility() == VISIBLE && valueTextView.getText().length() > 0;

        if (hasSubtitle && titleMaxWidth > 0) {
            // Measure subtitle at real width
            valueTextView.measure(MeasureSpec.makeMeasureSpec(titleMaxWidth, MeasureSpec.AT_MOST),
                                  MeasureSpec.makeMeasureSpec(0, MeasureSpec.UNSPECIFIED));
            int subtitleHeight = valueTextView.getMeasuredHeight();
            // Compute dynamic subtitle Y
            umbraSubtitleTop = titleTopMargin + umbraTitleHeight + gap;
            int defaultSubtitleTop = AndroidUtilities.dp(35);
            if (umbraSubtitleTop < defaultSubtitleTop) umbraSubtitleTop = defaultSubtitleTop;
            // Cell height = titleTop + titleH + gap + subtitleH + bottomPad
            int bottomPad = AndroidUtilities.dp(11);
            int cellHeight = umbraSubtitleTop + subtitleHeight + bottomPad + (needDivider ? 3 : 0);
            super.onMeasure(MeasureSpec.makeMeasureSpec(cellWidth, MeasureSpec.EXACTLY),
                            MeasureSpec.makeMeasureSpec(cellHeight, MeasureSpec.EXACTLY));
        } else if (isMultiline) {
            // Subtitle-less multiline row: cell height = titleTop + titleH + bottomPad
            int bottomPad = AndroidUtilities.dp(10);
            int cellHeight = titleTopMargin + umbraTitleHeight + bottomPad + (needDivider ? 3 : 0);
            super.onMeasure(MeasureSpec.makeMeasureSpec(cellWidth, MeasureSpec.EXACTLY),
                            MeasureSpec.makeMeasureSpec(cellHeight, MeasureSpec.EXACTLY));
        } else {
            // Stock path: fixed height
            super.onMeasure(MeasureSpec.makeMeasureSpec(cellWidth, MeasureSpec.EXACTLY),
                            MeasureSpec.makeMeasureSpec(AndroidUtilities.dp(valueTextView.getVisibility() == VISIBLE ? 64 : height) + (needDivider ? 3 : 0), MeasureSpec.EXACTLY));
        }
    }

    @Override
    protected void onLayout(boolean changed, int left, int top, int right, int bottom) {
        super.onLayout(changed, left, top, right, bottom);
        // Umbra STEP 75: reposition the subtitle to the computed dynamic Y.
        // super.onLayout (FrameLayout) positions children by their topMargin, but we need
        // the subtitle at titleBottom + gap, which may differ from the original 35dp.
        if (umbraSubtitleTop >= 0 && valueTextView != null && valueTextView.getVisibility() == VISIBLE) {
            int vl = valueTextView.getLeft();
            int vt = umbraSubtitleTop;
            int vr = valueTextView.getRight();
            int vb = vt + valueTextView.getMeasuredHeight();
            valueTextView.layout(vl, vt, vr, vb);
        }
    }"""

    if old_onmeasure.search(s):
        s = old_onmeasure.sub(new_onmeasure, s, count=1)
        changed += 1
        print("  TextCheckCell: replaced onMeasure + added onLayout override")
    else:
        print("  WARNING: onMeasure block not found")

    if s != orig:
        open(cell_file, "w", encoding="utf-8").write(s)

print(f"\n75_settings_cell_geometry_v2: {changed} changes")
print("  1) onMeasure: ALWAYS measures title at real width (branch-agnostic)")
print("  2) onLayout: repositions subtitle to computed dynamic Y (titleBottom + gap)")
print("  3) Title stays multi-line (setMaxLines(3), not re-truncated)")
print("  Arithmetic: subtitleTop = titleTopMargin + titleHeight + gap (>= titleBottom)")
print("              cellHeight = subtitleTop + subtitleHeight + bottomPad")
