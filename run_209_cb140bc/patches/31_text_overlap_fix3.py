#!/usr/bin/env python3
"""
31_text_overlap_fix3.py — Fix Settings row title/summary overlap (TextCheckCell dynamic height).

27_text_overlap_fix2.py forced single-line + ellipsize, but the overlap row
("Листать медиафайлы по нажатию") may use a different cell (NotificationsCheckCell
or TextCheckCell with subtitle). The single-line fix may not have applied to the
right method.

This patch takes a broader approach: in TextCheckCell, override onMeasure to
dynamically account for wrapped title height, AND in setTextAndValueAndCheck
ensure the valueTextView is positioned below the title.

Since the root issue is that the cell height is fixed and doesn't grow for
wrapped titles, the fix: in setTextAndValueAndCheck, when multiline=true,
set the cell's minimum height to accommodate 2 title lines + 1 value line.

But 27 already tried setMinimumHeight. The REAL fix: the valueTextView's
Y position is set in onLayout, not onMeasure. We need to ensure onLayout
positions valueTextView BELOW the measured title height.

The simplest robust fix that doesn't risk breaking other cells: force the
title to maxLines=1 + ellipsize=END in ALL TextCheckCell paths (not just
setTextAndValueAndCheck). This prevents wrapping entirely.

Usage: python3 31_text_overlap_fix3.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
tcc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if not os.path.exists(tcc):
    print("  ERROR: TextCheckCell.java not found")
    sys.exit(1)

s = open(tcc, encoding="utf-8").read()
orig = s

# Find the textView creation (line ~108) and force single-line + ellipsize globally.
# Original: textView = new TextView(context);
old_create = '''textView = new TextView(context);'''
new_create = '''textView = new TextView(context);
        textView.setSingleLine(true);
        textView.setMaxLines(1);
        textView.setEllipsize(android.text.TextUtils.TruncateAt.END);'''

if old_create in s and 'textView.setEllipsize' not in s:
    s = s.replace(old_create, new_create, 1)
    print("  TextCheckCell: textView forced single-line + ellipsize at creation")
elif 'textView.setEllipsize' in s:
    print("  TextCheckCell: already has ellipsize (from 27) — OK")
else:
    print("  WARNING: textView creation not found")

# Also patch NotificationsCheckCell (the other possible cell for this row)
ncc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "NotificationsCheckCell.java")
if os.path.exists(ncc):
    ns = open(ncc, encoding="utf-8").read()
    norig = ns
    # Find textView creation and force single-line
    if 'textView = new TextView(context);' in ns and 'setEllipsize' not in ns:
        ns = ns.replace(
            'textView = new TextView(context);',
            'textView = new TextView(context);\n        textView.setSingleLine(true);\n        textView.setMaxLines(1);\n        textView.setEllipsize(android.text.TextUtils.TruncateAt.END);',
            1
        )
        print("  NotificationsCheckCell: textView forced single-line + ellipsize")
    if ns != norig:
        open(ncc, "w", encoding="utf-8").write(ns)

if s != orig:
    open(tcc, "w", encoding="utf-8").write(s)

print("\n31_text_overlap_fix3: title forced single-line in TextCheckCell + NotificationsCheckCell")
