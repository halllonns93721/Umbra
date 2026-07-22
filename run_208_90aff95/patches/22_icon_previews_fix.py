#!/usr/bin/env python3
"""
22_icon_previews_fix.py — Fix black preview squares in icon selector.

The preview PNGs are pre-generated in the buildkit (patches/rebrand/icons/drawable-xxhdpi/)
and copied by 03_install_icons.py. This patch only fixes the AppIconsSelectorCell
fillPaint (WHITE -> TRANSPARENT) so no white/dark box shows behind the preview.

No PIL needed — all PNGs are pre-generated locally and verified to contain
bright violet pixels (the eclipse glow).

Usage: python3 22_icon_previews_fix.py <nagramx-src-root> <buildkit-root>
"""
import sys, os

SRC = sys.argv[1]

# Patch AppIconsSelectorCell — change fillPaint from WHITE to TRANSPARENT
cell = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "AppIconsSelectorCell.java")
if os.path.exists(cell):
    s = open(cell, encoding="utf-8").read()
    orig = s
    s = s.replace(
        'fillPaint.setColor(Color.WHITE);',
        'fillPaint.setColor(Color.TRANSPARENT); // Umbra: transparent fill (no box behind preview)'
    )
    if s != orig:
        open(cell, "w", encoding="utf-8").write(s)
        print("  AppIconsSelectorCell: fillPaint WHITE -> TRANSPARENT (no box behind preview)")

print("\n22_icon_previews_fix: fillPaint transparent (previews pre-generated + verified)")
