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
            # Merge colors into existing colors.xml instead of a separate file
            colors_xml = os.path.join(RES, "values", "colors.xml")
            if os.path.exists(colors_xml):
                existing = open(colors_xml, encoding="utf-8").read()
                # Extract our color lines
                our = open(src, encoding="utf-8").read()
                # Extract <color> elements from our file
                import re
                our_colors = re.findall(r'(<color name="ic_launcher_umbra_background"[^/]*/>|<color name="umbra_accent"[^/]*/>|<color name="umbra_accent_highlight"[^/]*/>|<color name="umbra_dark_bg"[^/]*/>)', our)
                if our_colors:
                    merge = "\n    <!-- Umbra brand colors -->\n    " + "\n    ".join(our_colors) + "\n"
                    if "ic_launcher_umbra_background" not in existing:
                        existing = existing.replace("</resources>", merge + "</resources>")
                        open(colors_xml, "w", encoding="utf-8").write(existing)
                        print(f"  merged colors into values/colors.xml")
                        copied += 1
            continue

        shutil.copy2(src, dst)
        copied += 1

print(f"\n03_install_icons: copied {copied} files into res/")
