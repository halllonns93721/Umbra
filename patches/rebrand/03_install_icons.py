#!/usr/bin/env python3
"""
03_install_icons.py — Copy Umbra icon assets into the NagramX res/ tree.

Copies from patches/rebrand/icons/ to TMessagesProj/src/main/res/:
  - mipmap-{mdpi..xxxhdpi}/ic_launcher_umbra{,_round,_foreground}.png  (all 6 icons)
  - mipmap-anydpi-v26/ic_launcher_umbra{,_round}.xml  (adaptive XMLs, all 6 icons)
  - drawable-{mdpi..xxhdpi}/umbra_notification.png  (monochrome notification glyph)
  - values/umbra_colors.xml  (merged into colors.xml)

Usage: python3 03_install_icons.py <nagramx-src-root> <icons-dir>
"""
import sys, os, shutil, glob

SRC = sys.argv[1]
ICONS = sys.argv[2]
RES = os.path.join(SRC, "TMessagesProj", "src", "main", "res")

copied = 0

for root, dirs, files in os.walk(ICONS):
    # Skip playstore/ — it's not a valid Android res/ qualifier dir, and AAPT2
    # rejects non-XML files there. The 512px icon stays in the buildkit for
    # Play Store upload reference only.
    rel_from_icons = os.path.relpath(root, ICONS)
    if rel_from_icons == "playstore" or rel_from_icons.startswith("playstore"):
        continue
    for f in files:
        src = os.path.join(root, f)
        rel = rel_from_icons  # e.g. "mipmap-hdpi", "values", "drawable-mdpi"
        dst_dir = os.path.join(RES, rel)
        os.makedirs(dst_dir, exist_ok=True)
        dst = os.path.join(dst_dir, f)

        if f == "umbra_colors.xml":
            # Copy as a separate values/ XML — Android's resource merger
            # automatically combines all values/*.xml files. No manual merge
            # needed. (Previous attempt to regex-merge into colors.xml failed
            # because the regex expected self-closing <color/> tags but our
            # file uses <color>#HEX</color> format.)
            dst = os.path.join(RES, "values", "umbra_colors.xml")
            shutil.copy2(src, dst)
            copied += 1
            print(f"  copied values/umbra_colors.xml")
            continue

        shutil.copy2(src, dst)
        copied += 1

print(f"\n03_install_icons: copied {copied} files into res/")
