#!/usr/bin/env python3
"""
30_icon_selector_real.py — Make icon-selector render the ACTUAL launcher icon.

The selector cell (AppIconsSelectorCell.IconHolderView.bind) calls:
  iconView.setImageResource(icon.background)
For Umbra icons, icon.background = R.drawable.ic_launcher_umbra_preview (flat PNG).
The previews are dark-on-dark and invisible despite tile color changes.

Fix: repoint the Umbra enum's `background` field to the ACTUAL flat legacy mipmap
(R.mipmap.ic_launcher_umbra*) — the same PNG the launcher renders on the home
screen (confirmed visible). The AdaptiveIconImageView will render it as a flat
bitmap (no adaptive XML mask), showing the full eclipse.

Usage: python3 30_icon_selector_real.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
lic = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "LauncherIconController.java")
if not os.path.exists(lic):
    print("  ERROR: LauncherIconController.java not found")
    sys.exit(1)

s = open(lic, encoding="utf-8").read()
orig = s

# Replace the Umbra enum entries' background field:
# R.drawable.ic_launcher_umbra_preview -> R.mipmap.ic_launcher_umbra
# (the flat legacy PNG that the launcher actually renders)
replacements = [
    ('R.drawable.ic_launcher_umbra_preview,', 'R.mipmap.ic_launcher_umbra,'),
    ('R.drawable.ic_launcher_umbra_hidden_u_preview,', 'R.mipmap.ic_launcher_umbra_hidden_u,'),
    ('R.drawable.ic_launcher_umbra_total_eclipse_preview,', 'R.mipmap.ic_launcher_umbra_total_eclipse,'),
    ('R.drawable.ic_launcher_umbra_neon_ring_preview,', 'R.mipmap.ic_launcher_umbra_neon_ring,'),
    ('R.drawable.ic_launcher_umbra_crescent_overlap_preview,', 'R.mipmap.ic_launcher_umbra_crescent_overlap,'),
    ('R.drawable.ic_launcher_umbra_detailed_eclipse_preview,', 'R.mipmap.ic_launcher_umbra_detailed_eclipse,'),
]
count = 0
for old, new in replacements:
    if old in s:
        s = s.replace(old, new)
        count += 1

if s != orig:
    open(lic, "w", encoding="utf-8").write(s)
    print(f"  LauncherIconController: {count} Umbra entries -> R.mipmap.ic_launcher_umbra* (real launcher icon)")

print("\n30_icon_selector_real: previews now render the actual flat launcher icon")
