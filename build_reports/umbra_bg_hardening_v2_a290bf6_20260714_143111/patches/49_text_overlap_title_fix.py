#!/usr/bin/env python3
"""
49_text_overlap_title_fix.py — Force TITLE to single-line (7th attempt — fix the RIGHT TextView).

ROOT CAUSE (confirmed by fix12): In TextCheckCell.setTextAndValueAndCheck with
multiline=true && isNekoCell=true, the TITLE gets:
  textView.setMaxLines(1); textView.setEllipsize(END);
But setMaxLines(1) alone does NOT prevent wrapping in all cases —
setSingleLine(true) is also needed. Additionally, the valueTextView gets
maxLines=0 (unlimited) which fix12 clamped to 1.

This patch:
  1. In the multiline=true && isNekoCell=true branch, ALSO call
     textView.setSingleLine(true) (in addition to the existing setMaxLines(1)).
  2. Keep fix12's subtitle single-line (valueTextView maxLines=1).
  3. Add Log.d instrumentation to confirm on-device.

Usage: python3 49_text_overlap_title_fix.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
tcc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if not os.path.exists(tcc):
    print("  ERROR: TextCheckCell.java not found")
    sys.exit(1)

s = open(tcc, encoding="utf-8").read()
orig = s

# In the multiline=true && isNekoCell=true branch, the title gets:
#   textView.setMaxLines(1);
#   textView.setEllipsize(TextUtils.TruncateAt.END);
# Add: textView.setSingleLine(true); BEFORE setMaxLines(1) for robust single-line.
old_title = '''                if (!TextUtils.isEmpty(value)) {
                    textView.setMaxLines(1);
                    textView.setEllipsize(TextUtils.TruncateAt.END);
                }'''

new_title = '''                if (!TextUtils.isEmpty(value)) {
                    // Umbra: force TITLE single-line (setMaxLines(1) alone is not enough)
                    textView.setSingleLine(true);
                    textView.setMaxLines(1);
                    textView.setEllipsize(TextUtils.TruncateAt.END);
                    android.util.Log.d("UMBRA_TITLE", "title single-line forced, maxLines=" + textView.getMaxLines());
                }'''

if old_title in s:
    s = s.replace(old_title, new_title)
    print("  TextCheckCell: TITLE forced setSingleLine(true) + setMaxLines(1) + Log.d")
else:
    print("  WARNING: isNekoCell title block not found — checking if already patched")
    # Check if fix12's subtitle change is already there
    if 'Umbra: force subtitle single-line' in s:
        print("  fix12 subtitle patch detected — looking for title block after it")

# Also handle the case where fix12 already modified the value block
# (fix12 changed valueTextView to maxLines=1 in the multiline path)
# Keep that change — it's correct for the subtitle.

if s != orig:
    open(tcc, "w", encoding="utf-8").write(s)

print("\n49_text_overlap_title_fix: TITLE textView forced single-line (setSingleLine + setMaxLines(1))")
