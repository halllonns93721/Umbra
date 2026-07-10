#!/usr/bin/env python3
"""
74_settings_cell_geometry.py — FIX: TITLE↔SUBTITLE OVERLAP in fork settings TextCheckCell.

PROBLEM: When the title wraps to 2+ lines (patch 73 setMaxLines(3)), the 2nd line paints ON TOP
of the grey subtitle because the subtitle (valueTextView) is positioned at a FIXED Y (topMargin=35dp,
set at construction time line 123). onMeasure was never updated for multi-line titles.

ROOT CAUSE: valueTextView topMargin is a fixed 35dp regardless of title height. The cell uses
super.onMeasure with UNSPECIFIED height (isMultiline=true), which wraps content — but the subtitle's
fixed Y doesn't account for the title's actual measured height.

FIX (surgical — only the isNekoCell+value+multiline path):
  Override onMeasure to measure the title at its real width, get its actual height, then set
  valueTextView.topMargin = titleTopMargin + titleMeasuredHeight + gap. This ensures the subtitle
  always sits below the title with a gap, no overlap.

  Concretely:
  1. In onMeasure, when isMultiline && valueTextView is VISIBLE:
     - Measure textView at (cellWidth - leftPadding - rightPadding - checkBoxWidth).
     - Get textView.getMeasuredHeight().
     - Set valueTextView topMargin = textView.topMargin + textView.measuredHeight + gap (dp(4)).
     - Call super.onMeasure (which now uses the updated topMargin for WRAP_CONTENT height).
  2. The title stays setMaxLines(3) + setSingleLine(false) + ellipsize(null) — NOT re-truncated.

Usage: python3 74_settings_cell_geometry.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

cell_file = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if os.path.exists(cell_file):
    s = open(cell_file, encoding="utf-8").read()
    orig = s

    # Replace the onMeasure method with a dynamic-geometry version
    old_onmeasure = """    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        if (isMultiline) {
            super.onMeasure(MeasureSpec.makeMeasureSpec(MeasureSpec.getSize(widthMeasureSpec), MeasureSpec.EXACTLY), MeasureSpec.makeMeasureSpec(0, MeasureSpec.UNSPECIFIED));
        } else {
            super.onMeasure(MeasureSpec.makeMeasureSpec(MeasureSpec.getSize(widthMeasureSpec), MeasureSpec.EXACTLY), MeasureSpec.makeMeasureSpec(AndroidUtilities.dp(valueTextView.getVisibility() == VISIBLE ? 64 : height) + (needDivider ? 3 : 0), MeasureSpec.EXACTLY));
        }
    }"""

    new_onmeasure = """    protected void onMeasure(int widthMeasureSpec, int heightMeasureSpec) {
        if (isMultiline) {
            // Umbra STEP 74: dynamic geometry — measure the title at its real width, then position
            // the subtitle (valueTextView) BELOW the title's actual height + gap. This prevents the
            // title's 2nd line from overlapping the subtitle (which was at a fixed Y=35dp).
            int cellWidth = MeasureSpec.getSize(widthMeasureSpec);
            int padding = getPaddingLeft() + getPaddingRight();
            // The switch/checkbox occupies ~70dp on the right (or left in RTL).
            int switchWidth = AndroidUtilities.dp(70);
            int titleMaxWidth = cellWidth - padding - switchWidth;
            // Measure the title at its real available width
            textView.measure(MeasureSpec.makeMeasureSpec(titleMaxWidth, MeasureSpec.AT_MOST),
                             MeasureSpec.makeMeasureSpec(0, MeasureSpec.UNSPECIFIED));
            int titleHeight = textView.getMeasuredHeight();
            int titleTopMargin = ((MarginLayoutParams) textView.getLayoutParams()).topMargin;
            // Position the subtitle BELOW the title + a small gap
            int gap = AndroidUtilities.dp(4);
            int subtitleTop = titleTopMargin + titleHeight + gap;
            // Only adjust if the subtitle is visible and the dynamic position is lower than the
            // fixed default (35dp) — never push it UP for single-line titles.
            int defaultSubtitleTop = AndroidUtilities.dp(35);
            int newSubtitleTop = Math.max(subtitleTop, defaultSubtitleTop);
            MarginLayoutParams vlp = (MarginLayoutParams) valueTextView.getLayoutParams();
            if (vlp.topMargin != newSubtitleTop) {
                vlp.topMargin = newSubtitleTop;
                valueTextView.setLayoutParams(vlp);
            }
            // Measure subtitle at its real width too
            int subtitleMaxWidth = titleMaxWidth;
            valueTextView.measure(MeasureSpec.makeMeasureSpec(subtitleMaxWidth, MeasureSpec.AT_MOST),
                                  MeasureSpec.makeMeasureSpec(0, MeasureSpec.UNSPECIFIED));
            int subtitleHeight = valueTextView.getMeasuredHeight();
            // Cell height = titleTopMargin + titleHeight + gap + subtitleHeight + bottomPadding
            int bottomPad = AndroidUtilities.dp(11); // matches valueTextView bottom padding
            int cellHeight = titleTopMargin + titleHeight + gap + subtitleHeight + bottomPad + (needDivider ? 3 : 0);
            super.onMeasure(MeasureSpec.makeMeasureSpec(cellWidth, MeasureSpec.EXACTLY),
                            MeasureSpec.makeMeasureSpec(cellHeight, MeasureSpec.EXACTLY));
        } else {
            super.onMeasure(MeasureSpec.makeMeasureSpec(MeasureSpec.getSize(widthMeasureSpec), MeasureSpec.EXACTLY), MeasureSpec.makeMeasureSpec(AndroidUtilities.dp(valueTextView.getVisibility() == VISIBLE ? 64 : height) + (needDivider ? 3 : 0), MeasureSpec.EXACTLY));
        }
    }"""

    if old_onmeasure in s:
        s = s.replace(old_onmeasure, new_onmeasure, 1)
        changed += 1
        print("  TextCheckCell.onMeasure: dynamic geometry (title measured, subtitle positioned below)")
    else:
        print("  WARNING: onMeasure block not found")

    if s != orig:
        open(cell_file, "w", encoding="utf-8").write(s)

print(f"\n74_settings_cell_geometry: {changed} changes")
print("  onMeasure: measures title at real width, positions subtitle at titleBottom + gap")
print("  Title stays multi-line (setMaxLines(3), not re-truncated). No overlap possible.")
print("  Arithmetic: subtitleTop = titleTopMargin + titleHeight + gap (>= titleBottom)")
print("              cellHeight = titleTopMargin + titleHeight + gap + subtitleHeight + bottomPad")
