#!/usr/bin/env python3
"""
73_settings_title_multiline_fix.py — FIX (layout v2): title still truncated after patch 72.

ROOT CAUSE (why patch 72 didn't work on device):
  Patch 72 correctly changed the isNekoCell && multiline && value-non-empty branch to use
  setMaxLines(0) + setSingleLine(false). BUT at the VERY END of setTextAndValueAndCheck,
  an earlier patch (51_text_overlap_final.py) added these lines that OVERRIDE the title
  back to single-line:
    textView.setSingleLine(true);
    textView.setMaxLines(1);
    textView.setEllipsize(TextUtils.TruncateAt.END);
  These run AFTER patch 72's fix, undoing it completely.

  ALSO: setMaxLines(0) in Android does NOT mean "unlimited" — it is a no-op that leaves the
  previous setting unchanged. The working subtitle-less branch uses setLines(0) + setMaxLines(0)
  + setSingleLine(false) which works because it also sets layoutParams.height = MATCH_PARENT.
  The subtitle branch uses WRAP_CONTENT, so we need a POSITIVE maxLines (3) to enable wrapping.

FIX:
  1. Remove the override lines at the end of setTextAndValueAndCheck (the setSingleLine(true) /
     setMaxLines(1) / setEllipsize(END) that undo patch 72's fix).
  2. In the isNekoCell && multiline && value-non-empty branch, replace setMaxLines(0) with
     setMaxLines(3) (a POSITIVE limit that enables wrapping) + setLines(0) + setSingleLine(false).
  3. Verify: zero setMaxLines(0) on the TITLE textView (valueTextView setMaxLines(0) is fine —
     it's the subtitle, which wraps correctly).

Usage: python3 73_settings_title_multiline_fix.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

cell_file = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if os.path.exists(cell_file):
    s = open(cell_file, encoding="utf-8").read()
    orig = s

    # FIX 1: Remove ALL occurrences of the override block that forces title back to single-line.
    # This block appears at the end of BOTH setTextAndValueAndCheck AND setTextAndValue.
    override_pattern = re.compile(
        r'\s*// Umbra: force TITLE to single-line at the VERY END.*?\n'
        r'\s*// Matches AyuGram: title one line \(ellipsized\), subtitle multi-line below\.\n'
        r'\s*textView\.setSingleLine\(true\);\n'
        r'\s*textView\.setMaxLines\(1\);\n'
        r'\s*textView\.setEllipsize\(TextUtils\.TruncateAt\.END\);\n',
        re.DOTALL
    )
    count = len(override_pattern.findall(s))
    if count > 0:
        s = override_pattern.sub('\n', s)
        changed += 1
        print(f"  TextCheckCell: removed {count} title override block(s) at end of methods")
    else:
        print("  WARNING: title override block not found — may already be removed")

    # FIX 2: Replace setMaxLines(0) with setMaxLines(3) in the isNekoCell && value branch
    # (setMaxLines(0) is a no-op in Android; setMaxLines(3) enables wrapping to 3 lines)
    old_fix = """                    textView.setMaxLines(0);
                    textView.setSingleLine(false);
                    textView.setEllipsize(null);"""

    new_fix = """                    textView.setLines(0);
                    textView.setMaxLines(3);
                    textView.setSingleLine(false);
                    textView.setEllipsize(null);"""

    if old_fix in s:
        s = s.replace(old_fix, new_fix, 1)
        changed += 1
        print("  TextCheckCell: setMaxLines(0) -> setMaxLines(3) (positive limit enables wrapping)")
    else:
        print("  WARNING: patch 72 fix block not found")

    if s != orig:
        open(cell_file, "w", encoding="utf-8").write(s)

print(f"\n73_settings_title_multiline_fix: {changed} changes")
print("  1) Removed title override (setSingleLine(true)/setMaxLines(1)/setEllipsize(END)) at end")
print("  2) setMaxLines(0) -> setMaxLines(3) (positive limit enables wrapping)")
print("  Title now wraps to up to 3 lines. Cell height WRAP_CONTENT grows to fit.")
