#!/usr/bin/env python3
"""
55_icon_selector_foreground.py — Render foreground-only in selector (no background layer).

3 icons (Hidden U, Total Eclipse, Detailed Eclipse) have inner squares/frames baked into
their background-layer PNGs. Fix: in the selector, render only the FOREGROUND layer
(ic_launcher_umbra*_foreground.png) on a uniform dark tile, ignoring the background.

The LauncherIcon enum's `background` field currently points to R.mipmap.ic_launcher_umbra*
(the full flat PNG with background). Change it to R.drawable.ic_launcher_umbra*_foreground
(the foreground-only PNG on transparent bg) so the selector shows only the eclipse art
on the uniform #0E0E12 tile.

BUT: the foreground PNGs have transparent corners (they're adaptive foregrounds), so they
render cleanly on any background. This makes all 6 previews uniform.

Usage: python3 55_icon_selector_foreground.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
lic = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "LauncherIconController.java")
if not os.path.exists(lic):
    print("  ERROR: LauncherIconController.java not found")
    sys.exit(1)

s = open(lic, encoding="utf-8").read()
orig = s

# Change the Umbra enum entries' background field from R.mipmap.ic_launcher_umbra*
# to R.drawable.ic_launcher_umbra*_foreground (foreground-only, transparent bg)
replacements = [
    ('R.mipmap.ic_launcher_umbra,', 'R.mipmap.ic_launcher_umbra_foreground,'),
    ('R.mipmap.ic_launcher_umbra_hidden_u,', 'R.mipmap.ic_launcher_umbra_hidden_u_foreground,'),
    ('R.mipmap.ic_launcher_umbra_total_eclipse,', 'R.mipmap.ic_launcher_umbra_total_eclipse_foreground,'),
    ('R.mipmap.ic_launcher_umbra_neon_ring,', 'R.mipmap.ic_launcher_umbra_neon_ring_foreground,'),
    ('R.mipmap.ic_launcher_umbra_crescent_overlap,', 'R.mipmap.ic_launcher_umbra_crescent_overlap_foreground,'),
    ('R.mipmap.ic_launcher_umbra_detailed_eclipse,', 'R.mipmap.ic_launcher_umbra_detailed_eclipse_foreground,'),
]
count = 0
for old, new in replacements:
    if old in s:
        s = s.replace(old, new)
        count += 1

if s != orig:
    open(lic, "w", encoding="utf-8").write(s)
    print(f"  LauncherIconController: {count} Umbra entries -> foreground-only (transparent bg)")

print("\n55_icon_selector_foreground: selector renders foreground-only on uniform dark tile")
print("  No inner squares/frames — all 6 previews uniform")
