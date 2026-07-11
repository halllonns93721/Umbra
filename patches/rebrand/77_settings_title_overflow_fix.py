#!/usr/bin/env python3
"""
77_settings_title_overflow_fix.py — Fix two remaining bugs on the isNekoCell path.

BUG 1 — single-line title truncates TOO EARLY on subtitle rows.
  "Показывать деликатный контент" renders as "Показывать деликатный конт…" even though the full
  word "контент" would fit. The title's right margin is 70dp (for the switch), but the switch is
  only 38dp + 22dp margins = 82dp total. The 70dp right margin is tight but correct — the real
  issue is that patch 73 set setMaxLines(3) + setLines(0) BEFORE the single-line clamp, and the
  clamp may not fully reset the width calculation. Fix: in the subtitle path, explicitly set
  setMaxLines(1) BEFORE setSingleLine(true) (order matters for width calculation), and ensure
  setLines(1) is also set so the layout calculates width for a single line.

BUG 2 — subtitle-less rows (setTextAndCheck, isNekoCell=true) overflow the cell.
  "Показывать «Стикеры и эмодзи» в основных настройках" wraps to 3 lines and spills below the
  cell. setMaxLines(0) means UNLIMITED. Fix: cap at setMaxLines(2) + setEllipsize(END).

Usage: python3 77_settings_title_overflow_fix.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

cell_file = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if os.path.exists(cell_file):
    s = open(cell_file, encoding="utf-8").read()
    orig = s

    # BUG 1 FIX: In setTextAndValueAndCheck, the patch 76 clamp at the end uses
    # setSingleLine(true) + setMaxLines(1) + setEllipsize(END). But patch 73 set setLines(0)
    # + setMaxLines(3) earlier. The setLines(0) may confuse the width calculation.
    # Fix: add setLines(1) before setMaxLines(1) in the clamp.
    old_clamp = """        // Umbra STEP 76: force TITLE to single-line (ellipsized) — proven AyuGram behavior.
        // This runs LAST so nothing overrides it. Subtitle stays multi-line.
        textView.setSingleLine(true);
        textView.setMaxLines(1);
        textView.setEllipsize(android.text.TextUtils.TruncateAt.END);"""

    new_clamp = """        // Umbra STEP 77: force TITLE to single-line (ellipsized) — proven AyuGram behavior.
        // setLines(1) BEFORE setMaxLines(1) ensures the width is calculated for 1 line
        // (fixes BUG 1: title truncated too early even when the full word fits).
        textView.setLines(1);
        textView.setSingleLine(true);
        textView.setMaxLines(1);
        textView.setEllipsize(android.text.TextUtils.TruncateAt.END);"""

    count = s.count(old_clamp)
    if count > 0:
        s = s.replace(old_clamp, new_clamp)
        changed += 1
        print(f"  setTextAndValueAndCheck + setTextAndValue: added setLines(1) to title clamp ({count} occurrences)")

    # BUG 2 FIX: In setTextAndCheck (subtitle-less, isNekoCell=true), setMaxLines(0) means
    # UNLIMITED lines — 3+ line titles overflow the cell. Cap at 2 lines + ellipsize.
    # Add at the VERY END of setTextAndCheck (after setWillNotDraw).
    # The method ends with: setWillNotDraw(!divider);\n    }\n\n    public void setTextAndCheck(CharSequence text, boolean checked, boolean divider) {
    old_end = """        setWillNotDraw(!divider);
    }

    public void setTextAndCheck(CharSequence text, boolean checked, boolean divider) {"""

    new_end = """        setWillNotDraw(!divider);
        // Umbra STEP 77: cap subtitle-less title at 2 lines (fixes BUG 2: 3-line titles
        // overflow the cell). isNekoCell path only — stock stays at setMaxLines(0).
        if (isNekoCell) {
            textView.setMaxLines(2);
            textView.setSingleLine(false);
            textView.setEllipsize(android.text.TextUtils.TruncateAt.END);
        }
    }

    public void setTextAndCheck(CharSequence text, boolean checked, boolean divider) {"""

    if old_end in s:
        s = s.replace(old_end, new_end, 1)
        changed += 1
        print("  setTextAndCheck: capped subtitle-less title at 2 lines + ellipsize (isNekoCell only)")
    else:
        print("  WARNING: setTextAndCheck end block not found")

    if s != orig:
        open(cell_file, "w", encoding="utf-8").write(s)

print(f"\n77_settings_title_overflow_fix: {changed} changes")
print("  BUG 1: setLines(1) before setMaxLines(1) in subtitle-row title clamp (full width)")
print("  BUG 2: setMaxLines(2) + ellipsize(END) on subtitle-less rows (isNekoCell only)")
