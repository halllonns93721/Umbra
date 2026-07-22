#!/usr/bin/env python3
"""
72_settings_title_multiline.py — FIX: translated Russian setting TITLES are truncated.

ROOT CAUSE:
  In TextCheckCell.setTextAndValueAndCheck(text, value, checked, multiline, divider, isNekoCell),
  when multiline=true AND isNekoCell=true AND value (subtitle) is non-empty, the TITLE textView
  is forced to single-line + ellipsize END (lines 255-258):
    if (isNekoCell) {
        if (!TextUtils.isEmpty(value)) {
            textView.setMaxLines(1);
            textView.setEllipsize(TextUtils.TruncateAt.END);
        }
    }
  This truncates long Russian titles ("Показывать деликатный конт…" / "Отключить включение звука в…").
  Rows WITHOUT subtitles use setTextAndCheck which sets maxLines=0 (unlimited) — they wrap fine.

FIX:
  Remove the setMaxLines(1) + setEllipsize(END) on the title in the isNekoCell && multiline branch.
  Instead, set maxLines=0 (unlimited) + singleLine(false) so the title wraps to 2-3 lines like
  subtitle-less rows. The row height is already WRAP_CONTENT (line 271), so the cell grows to fit.

SURGICAL: only affects the isNekoCell=true && multiline=true && value-non-empty path (fork settings
rows with subtitles). Stock Telegram TextCheckCell (isNekoCell=false) is unchanged.

Usage: python3 72_settings_title_multiline.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
changed = 0

cell_file = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if os.path.exists(cell_file):
    s = open(cell_file, encoding="utf-8").read()
    orig = s

    # The bug: in setTextAndValueAndCheck, isNekoCell && multiline && value-non-empty forces
    # textView.setMaxLines(1) + setEllipsize(END). Replace with maxLines=0 (wrap) + singleLine(false).
    old = """            if (isNekoCell) {
                if (!TextUtils.isEmpty(value)) {
                    textView.setMaxLines(1);
                    textView.setEllipsize(TextUtils.TruncateAt.END);
                }
            }"""

    new = """            if (isNekoCell) {
                if (!TextUtils.isEmpty(value)) {
                    // Umbra STEP 1.2: allow the TITLE to wrap to multiple lines (maxLines=0)
                    // instead of truncating with ellipsize. Long Russian titles like
                    // "Показывать деликатный контент" were cut to "Показывать деликатный конт…".
                    // The cell height is WRAP_CONTENT so it grows to fit the wrapped title + subtitle.
                    textView.setMaxLines(0);
                    textView.setSingleLine(false);
                    textView.setEllipsize(null);
                }
            }"""

    if old in s:
        s = s.replace(old, new, 1)
        changed += 1
        print("  TextCheckCell: title wraps to multi-line (removed maxLines=1 + ellipsize END)")
    else:
        print("  WARNING: TextCheckCell block not found")

    if s != orig:
        open(cell_file, "w", encoding="utf-8").write(s)

print(f"\n72_settings_title_multiline: {changed} changes")
print("  TextCheckCell.setTextAndValueAndCheck: isNekoCell title maxLines 1->0 (wraps, no ellipsize)")
print("  Affects: ALL fork settings rows with subtitles (Основные, Медиа, Каналы, Экспериментальные, etc.)")
print("  Stock Telegram TextCheckCell (isNekoCell=false) UNCHANGED.")
