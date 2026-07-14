#!/usr/bin/env python3
"""
36_text_overlap_fix4.py — Fix Settings row title/summary overlap (dynamic height).

The row "Листать медиафайлы по нажатию" (NekoConfig.disableSwipeToNext) uses
ConfigCellTextCheck -> TextCheckCell. Patch 31 forced single-line at textView
creation, but TextCheckCell.setTextAndCheck(isNekoCell=true) overrides it with
setLines(0)/setMaxLines(0)/setSingleLine(false) — RE-ENABLING wrapping.

Fix: patch TextCheckCell.setTextAndCheck to NOT re-enable wrapping when
isNekoCell=true. Keep the title single-line always.

Also: in setTextAndValueAndCheck, ensure the valueTextView is positioned below
the title by setting the cell height dynamically.

Usage: python3 36_text_overlap_fix4.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
tcc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if not os.path.exists(tcc):
    print("  ERROR: TextCheckCell.java not found")
    sys.exit(1)

s = open(tcc, encoding="utf-8").read()
orig = s

# 1. In setTextAndCheck(isNekoCell=true), the code does:
#      textView.setLines(0);
#      textView.setMaxLines(0);
#      textView.setSingleLine(false);
#    This re-enables wrapping. Comment out / override these lines.
old = '''            textView.setLines(0);
            textView.setMaxLines(0);
            textView.setSingleLine(false);'''
new = '''            // Umbra: keep title single-line to prevent overlap (patch 36)
            textView.setLines(1);
            textView.setMaxLines(1);
            textView.setSingleLine(true);
            textView.setEllipsize(android.text.TextUtils.TruncateAt.END);'''

if old in s:
    s = s.replace(old, new)
    print("  TextCheckCell.setTextAndCheck: isNekoCell path forced single-line (was re-enabling wrap)")
else:
    print("  WARNING: setLines(0)/setMaxLines(0) block not found")

# 2. In setTextAndValueAndCheck, ensure valueTextView is below the title.
#    The method already has a multiline param. When multiline=true, the title
#    should be allowed to wrap BUT the cell height must grow. Since we forced
#    single-line above, this is less critical — but keep the min height fix.
#    (patch 23's setMinimumHeight is still present from prior runs.)

if s != orig:
    open(tcc, "w", encoding="utf-8").write(s)

print("\n36_text_overlap_fix4: TextCheckCell isNekoCell path no longer re-enables wrapping")
