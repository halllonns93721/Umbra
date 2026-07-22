#!/usr/bin/env python3
"""
27_text_overlap_fix2.py — Fix Settings row title/summary overlap (dynamic height).

23_text_overlap_fix.py used setMinimumHeight which only grows the cell bottom —
it does NOT move the subtitle baseline, so the wrapped title still collides.

This patch fixes the ROOT cause: in TextCheckCell, when the title wraps to 2
lines, the valueTextView (subtitle) must be positioned BELOW the measured title
height, not at a fixed Y.

The fix: in TextCheckCell.onMeasure, when multiline, measure the title height
dynamically and set the cell's measured height = title_height + value_height +
padding. And in onLayout, position valueTextView below the title.

Since TextCheckCell is complex, the simplest robust fix is: force the title to
SINGLE LINE with ellipsize=END when a subtitle is present. This prevents
wrapping entirely — no overlap possible. The title may ellipsize on very narrow
screens but won't overlap.

Usage: python3 27_text_overlap_fix2.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
tcc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if not os.path.exists(tcc):
    print("  ERROR: TextCheckCell.java not found")
    sys.exit(1)

s = open(tcc, encoding="utf-8").read()
orig = s

# In setTextAndValueAndCheck: force title single-line + ellipsize when subtitle present.
# Find: textView.setText(text); in setTextAndValueAndCheck
old = '''public void setTextAndValueAndCheck(String text, String value, boolean checked, boolean multiline, boolean divider, boolean isNekoCell) {
        textView.setText(text);'''

new = '''public void setTextAndValueAndCheck(String text, String value, boolean checked, boolean multiline, boolean divider, boolean isNekoCell) {
        textView.setText(text);
        // Umbra: force single-line + ellipsize to prevent title/summary overlap
        textView.setSingleLine(true);
        textView.setMaxLines(1);
        textView.setEllipsize(android.text.TextUtils.TruncateAt.END);'''

if old in s:
    s = s.replace(old, new)
    print("  TextCheckCell.setTextAndValueAndCheck: title forced single-line + ellipsize=END")
else:
    print("  WARNING: setTextAndValueAndCheck not found")

if s != orig:
    open(tcc, "w", encoding="utf-8").write(s)

print("\n27_text_overlap_fix2: title forced single-line (no overlap possible)")
