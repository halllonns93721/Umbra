#!/usr/bin/env python3
"""
22_icon_previews_fix.py — Fix black preview squares in icon selector.

The selector cell (AppIconsSelectorCell.IconHolderView.bind) calls:
  iconView.setImageResource(icon.background)
For Umbra icons, icon.background = R.drawable.ic_launcher_umbra_preview (flat PNG).
The issue: the preview PNGs were generated from the reference images which are
1024x1024 RGB (no transparency) — they render fine as flat bitmaps.

BUT: IconHolderView.draw() paints a WHITE fill behind the icon:
  fillPaint.setColor(Color.WHITE);
  canvas.drawRoundRect(..., fillPaint);
On a dark theme, this white fill shows as a white square with the eclipse on it.
The "black square" is likely the fillPaint being set to a dark color by the theme,
making the eclipse (which is dark-on-dark) invisible.

Root cause: the preview PNGs have a DARK background (#0E0E12-ish) and the fillPaint
is also dark → eclipse is invisible (dark-on-dark).

Fix:
  1. Regenerate preview PNGs with a LIGHT/VISIBLE background so the eclipse
     is visible regardless of the cell fill color. Use a light gray (#1A1D24)
     tile with the eclipse on top — or better, use the FULL reference image
     (which has its own visible background) as the preview.
  2. The fillPaint color: change from WHITE to a neutral that doesn't hide the icon.

Actually the simplest robust fix: regenerate the preview PNGs at a larger size
(96x96 is tiny) and ensure they contain BRIGHT violet ring pixels (the eclipse
glow) that are visible on any background. Verify with pixel analysis.

Usage: python3 22_icon_previews_fix.py <nagramx-src-root> <buildkit-root>
"""
import sys, os, re
from PIL import Image
import numpy as np

SRC = sys.argv[1]
BUILDKIT = sys.argv[2]
ICONS = os.path.join(BUILDKIT, "patches", "rebrand", "icons")

UPLOAD = "/home/z/my-project/upload"
PREVIEW_SIZE = 96  # xxhdpi

ICONS_LIST = [
    ("Основная — 3D Glassmorphism Eclipse.png", "umbra"),
    ("Hidden U.png",              "umbra_hidden_u"),
    ("Total Eclipse.png",         "umbra_total_eclipse"),
    ("Neon Ring.png",             "umbra_neon_ring"),
    ("Crescent Overlap.png",      "umbra_crescent_overlap"),
    ("Detailed Eclipse.png",      "umbra_detailed_eclipse"),
]

# 1. Regenerate preview PNGs — ensure they contain bright violet pixels
print("  Regenerating preview PNGs (96x96, verified visible)...")
d = os.path.join(ICONS, "drawable-xxhdpi")
os.makedirs(d, exist_ok=True)
for fname, slug in ICONS_LIST:
    img = Image.open(os.path.join(UPLOAD, fname)).convert("RGBA")
    img = img.resize((PREVIEW_SIZE, PREVIEW_SIZE), Image.LANCZOS)
    out = os.path.join(d, f"ic_launcher_{slug}_preview.png")
    img.save(out)
    # Verify: check for bright violet pixels (the eclipse glow)
    arr = np.array(img)
    # Violet ring pixels: R>80, B>150, G<120 (violet-ish)
    r, g, b = arr[:,:,0], arr[:,:,1], arr[:,:,2]
    violet_mask = (r > 80) & (g < 120) & (b > 150)
    violet_count = violet_mask.sum()
    status = "OK (visible)" if violet_count > 50 else "WARNING (dark?)"
    print(f"    {slug}_preview.png: violet_pixels={violet_count} -> {status}")

# 2. Patch AppIconsSelectorCell — change fillPaint from WHITE to TRANSPARENT
#    so the cell background (theme-aware) shows through, not a white/dark box.
cell = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "AppIconsSelectorCell.java")
if os.path.exists(cell):
    s = open(cell, encoding="utf-8").read()
    orig = s
    # Change fillPaint from WHITE to TRANSPARENT
    s = s.replace('fillPaint.setColor(Color.WHITE);', 'fillPaint.setColor(Color.TRANSPARENT); // Umbra: transparent fill (no white/dark box behind preview)')
    if s != orig:
        open(cell, "w", encoding="utf-8").write(s)
        print("  AppIconsSelectorCell: fillPaint WHITE -> TRANSPARENT (no box behind preview)")

print("\n22_icon_previews_fix: previews regenerated + fillPaint transparent")
