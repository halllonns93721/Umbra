#!/usr/bin/env python3
"""
42_text_overlap_final.py — Fix Settings row title/summary overlap (FINAL fix).

Previous patches (27/31/36) patched TextCheckCell but the overlap persists.
Root cause: ConfigCellTextCheck.onBindViewHolder calls
  cell.setTextAndValueAndCheck(title, subtitle, checked, true, divider, true)
with multiline=true. This causes the title to wrap. The cell's fixed height
doesn't account for the wrapped title, so it overlaps the subtitle.

Fix: in ConfigCellTextCheck.onBindViewHolder, when subtitle is present, pass
multiline=false instead of true. This forces both title and subtitle to
single-line, preventing any wrapping/overlap. If the title is long, it will
ellipsize (acceptable per user instruction).

Usage: python3 42_text_overlap_final.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# 1. ConfigCellTextCheck.java — force multiline=false when subtitle present
cctc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "config", "cell", "ConfigCellTextCheck.java")
if os.path.exists(cctc):
    s = open(cctc, encoding="utf-8").read()
    orig = s
    # The onBindViewHolder calls:
    #   cell.setTextAndValueAndCheck(title.toString(), subtitle, bindConfig.Bool(), true, cellGroup.needSetDivider(this), true);
    # Change the 4th arg (multiline) from true to false
    s = s.replace(
        'cell.setTextAndValueAndCheck(title.toString(), subtitle, bindConfig.Bool(), true, cellGroup.needSetDivider(this), true);',
        'cell.setTextAndValueAndCheck(title.toString(), subtitle, bindConfig.Bool(), false, cellGroup.needSetDivider(this), true); // Umbra: multiline=false to prevent overlap'
    )
    if s != orig:
        open(cctc, "w", encoding="utf-8").write(s)
        changed += 1
        print("  ConfigCellTextCheck: setTextAndValueAndCheck multiline=true -> false")

# 2. Also patch ConfigCellTextCheck2 (if it has the same pattern)
cctc2 = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "config", "cell", "ConfigCellTextCheck2.java")
if os.path.exists(cctc2):
    s = open(cctc2, encoding="utf-8").read()
    orig = s
    # Look for similar multiline=true patterns
    s = re.sub(
        r'(setTextAndValueAndCheck\([^,]+,\s*[^,]+,\s*[^,]+,\s*)true(\s*,\s*[^,]+\s*,\s*true\))',
        r'\g<1>false\g<2>',
        s
    )
    if s != orig:
        open(cctc2, "w", encoding="utf-8").write(s)
        changed += 1
        print("  ConfigCellTextCheck2: multiline=true -> false")

# 3. Belt-and-suspenders: in TextCheckCell.setTextAndValueAndCheck, force title single-line
#    regardless of the multiline param.
tcc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if os.path.exists(tcc):
    s = open(tcc, encoding="utf-8").read()
    orig = s
    # Find: public void setTextAndValueAndCheck(String text, String value, boolean checked, boolean multiline, boolean divider, boolean isNekoCell) {
    # After: textView.setText(text);
    # Add: textView.setSingleLine(true); textView.setMaxLines(1); textView.setEllipsize(END);
    old = '''public void setTextAndValueAndCheck(String text, String value, boolean checked, boolean multiline, boolean divider, boolean isNekoCell) {
        textView.setText(text);'''
    new = '''public void setTextAndValueAndCheck(String text, String value, boolean checked, boolean multiline, boolean divider, boolean isNekoCell) {
        textView.setText(text);
        // Umbra: force title single-line to prevent overlap (final fix)
        textView.setSingleLine(true);
        textView.setMaxLines(1);
        textView.setEllipsize(android.text.TextUtils.TruncateAt.END);'''
    if old in s and 'Umbra: force title single-line' not in s:
        s = s.replace(old, new)
        changed += 1
        print("  TextCheckCell.setTextAndValueAndCheck: title forced single-line (belt-and-suspenders)")
    if s != orig:
        open(tcc, "w", encoding="utf-8").write(s)

print(f"\n42_text_overlap_final: {changed} patches applied")
print("  ConfigCellTextCheck: multiline=false (no wrapping)")
print("  TextCheckCell: title forced single-line (belt-and-suspenders)")
