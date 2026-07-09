#!/usr/bin/env python3
"""
47_text_overlap_real_fix.py — Fix Settings row title/summary overlap (REAL fix).

ROOT CAUSE (found via source investigation):
ConfigCellTextCheck.onBindViewHolder calls:
  cell.setTextAndValueAndCheck(title, subtitle, checked, true, divider, true)
  (multiline=true, isNekoCell=true)

In TextCheckCell.setTextAndValueAndCheck with multiline=true && isNekoCell=true:
  - Title: setMaxLines(1) + setEllipsize(END) — GOOD (title can't wrap)
  - Value: setLines(0); setMaxLines(0); setSingleLine(false) — VALUE wraps

The title is ALREADY single-line! The overlap is because the VALUE (subtitle)
wraps to multiple lines and the cell height doesn't account for it.

Patch 42 made it WORSE by changing multiline=true -> false, which REMOVED the
title's maxLines=1 constraint (it only applies in the multiline=true path).

FIX:
1. REVERT patch 42's change (restore multiline=true in ConfigCellTextCheck).
2. In TextCheckCell.setTextAndValueAndCheck, when multiline=true && isNekoCell=true:
   keep title maxLines=1 (already there), but also force VALUE maxLines=1 + ellipsize
   so the subtitle can't wrap and push into the next row.

Also: keep the Toast instrumentation from patch 46 (but in the CORRECT cell).

Usage: python3 47_text_overlap_real_fix.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# 1. REVERT patch 42's change in ConfigCellTextCheck (restore multiline=true)
cctc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "config", "cell", "ConfigCellTextCheck.java")
if os.path.exists(cctc):
    s = open(cctc, encoding="utf-8").read()
    orig = s
    # Revert: false -> true (undo patch 42)
    s = s.replace(
        'cell.setTextAndValueAndCheck(title.toString(), subtitle, bindConfig.Bool(), false, cellGroup.needSetDivider(this), true); // Umbra: multiline=false to prevent overlap',
        'cell.setTextAndValueAndCheck(title.toString(), subtitle, bindConfig.Bool(), true, cellGroup.needSetDivider(this), true);'
    )
    # Also handle the case without the comment
    s = s.replace(
        'cell.setTextAndValueAndCheck(title.toString(), subtitle, bindConfig.Bool(), false, cellGroup.needSetDivider(this), true);',
        'cell.setTextAndValueAndCheck(title.toString(), subtitle, bindConfig.Bool(), true, cellGroup.needSetDivider(this), true);'
    )
    if s != orig:
        open(cctc, "w", encoding="utf-8").write(s)
        changed += 1
        print("  ConfigCellTextCheck: reverted multiline=false -> true (patch 42 undone)")

# 2. In TextCheckCell.setTextAndValueAndCheck, when multiline=true && isNekoCell=true:
#    Force the VALUE (subtitle) to maxLines=1 + ellipsize so it can't wrap.
tcc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if os.path.exists(tcc):
    s = open(tcc, encoding="utf-8").read()
    orig = s

    # In the multiline=true && isNekoCell=true block, the value gets:
    #   valueTextView.setLines(0); valueTextView.setMaxLines(0); valueTextView.setSingleLine(false);
    #   valueTextView.setEllipsize(null);
    # Change to: maxLines=1 + singleLine + ellipsize END
    old = '''            valueTextView.setLines(0);
            valueTextView.setMaxLines(0);
            valueTextView.setSingleLine(false);
            valueTextView.setEllipsize(null);
            valueTextView.setPadding(0, 0, 0, AndroidUtilities.dp(11));'''

    new = '''            // Umbra: force subtitle single-line to prevent overlap
            valueTextView.setLines(1);
            valueTextView.setMaxLines(1);
            valueTextView.setSingleLine(true);
            valueTextView.setEllipsize(android.text.TextUtils.TruncateAt.END);
            valueTextView.setPadding(0, 0, 0, AndroidUtilities.dp(11));'''

    if old in s:
        s = s.replace(old, new)
        changed += 1
        print("  TextCheckCell: value/subtitle forced single-line in multiline+isNekoCell path")

    # Also remove patch 42's belt-and-suspenders single-line on title (it was redundant)
    # and could cause issues in non-NekoCell paths.
    s = s.replace(
        '''        // Umbra: force title single-line to prevent overlap (final fix)
        textView.setSingleLine(true);
        textView.setMaxLines(1);
        textView.setEllipsize(android.text.TextUtils.TruncateAt.END);''',
        ''
    )

    if s != orig:
        open(tcc, "w", encoding="utf-8").write(s)

print(f"\n47_text_overlap_real_fix: {changed} patches")
print("  Root cause: subtitle (value) wraps, not the title. Title was already maxLines=1.")
print("  Fix: force subtitle maxLines=1 + ellipsize in the multiline+isNekoCell path.")
