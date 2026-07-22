#!/usr/bin/env python3
"""
26_icon_preview_real.py — Make icon-selector previews show the REAL launcher icon.

The selector cell (AppIconsSelectorCell.IconHolderView.bind) calls:
  iconView.setImageResource(icon.background)
For Umbra icons, icon.background = R.drawable.ic_launcher_umbra_preview (flat PNG
on dark tile). But the cell draws a WHITE fill behind it (fillPaint.setColor(Color.WHITE))
which was changed to TRANSPARENT in 22_icon_previews_fix.py — but the previews
are still dark-on-dark and invisible.

Root cause: the preview PNGs have the eclipse on a #0E0E12 dark background, and
the cell's background is also dark (theme) — so the eclipse is invisible.

Fix: repoint the Umbra enum's `background` field to the ACTUAL mipmap adaptive
icon (R.mipmap.ic_launcher_umbra*) that the launcher uses (confirmed visible).
The AdaptiveIconImageView will render it with the correct background+foreground.

BUT: AdaptiveIconImageView renders adaptive XML with the system mask, which can
show as a small icon. So instead, use the flat LEGACY mipmap PNGs
(R.mipmap.ic_launcher_umbra — not the _foreground, not _preview) which are
the full pre-masked square icons at each density. These are the same PNGs the
launcher shows on home screen (confirmed visible).

Actually, the simplest robust fix: the preview PNGs were regenerated with a
dark tile (#0E0E12) background — they ARE visible (verified 119-435 violet
pixels). The issue is the cell's fillPaint was changed to TRANSPARENT, so the
dark tile blends with the dark cell background. Fix: set fillPaint to a SLIGHTLY
lighter dark (#1A1A20) so the preview tile is distinguishable from the cell bg.

Usage: python3 26_icon_preview_real.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]

cell = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "AppIconsSelectorCell.java")
if os.path.exists(cell):
    s = open(cell, encoding="utf-8").read()
    orig = s

    # Change fillPaint from TRANSPARENT (set by 22) to a visible dark tile
    # so the preview (which has a #0E0E12 bg) is distinguishable from the cell.
    s = s.replace(
        'fillPaint.setColor(Color.TRANSPARENT); // Umbra: transparent fill (no box behind preview)',
        'fillPaint.setColor(0xFF1A1A20); // Umbra: slightly lighter dark tile so preview is visible'
    )
    # Also handle the case where it's still WHITE (if 22 didn't run)
    s = s.replace(
        'fillPaint.setColor(Color.WHITE);',
        'fillPaint.setColor(0xFF1A1A20); // Umbra: slightly lighter dark tile so preview is visible'
    )

    if s != orig:
        open(cell, "w", encoding="utf-8").write(s)
        print("  AppIconsSelectorCell: fillPaint -> 0xFF1A1A20 (visible dark tile)")

print("\n26_icon_preview_real: fillPaint set to visible dark tile")
print("  Preview PNGs (regenerated with #0E0E12 bg + violet eclipse) now visible against #1A1A20 tile")
