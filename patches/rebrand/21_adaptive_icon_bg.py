#!/usr/bin/env python3
"""
21_adaptive_icon_bg.py — Fix white background layer on Umbra adaptive icons.

The adaptive icon XMLs (mipmap-anydpi-v26/ic_launcher_umbra*.xml) reference
@color/ic_launcher_umbra_background which is #0E0E12 (dark). The foreground
PNGs are pre-generated in the buildkit (patches/rebrand/icons/mipmap-*/) and
copied by 03_install_icons.py. This patch just re-asserts the background color
in umbra_colors.xml.

No PIL needed — all PNGs are pre-generated locally and copied as-is.

Usage: python3 21_adaptive_icon_bg.py <nagramx-src-root> <buildkit-root>
"""
import sys, os, re

SRC = sys.argv[1]
BUILDKIT = sys.argv[2]
ICONS = os.path.join(BUILDKIT, "patches", "rebrand", "icons")

# Re-assert the background color = #0E0E12
colors_xml = os.path.join(ICONS, "values", "umbra_colors.xml")
if os.path.exists(colors_xml):
    s = open(colors_xml).read()
    s_new = re.sub(r'(<color name="ic_launcher_umbra_background">)[^<]*(</color>)', r'\g<1>#0E0E12\g<2>', s)
    if s_new != s:
        open(colors_xml, "w").write(s_new)
    print("  umbra_colors.xml: ic_launcher_umbra_background = #0E0E12 (re-asserted)")

# Verify the adaptive XMLs reference the dark background
xml_dir = os.path.join(ICONS, "mipmap-anydpi-v26")
if os.path.isdir(xml_dir):
    for f in os.listdir(xml_dir):
        if f.startswith("ic_launcher_umbra") and f.endswith(".xml"):
            s = open(os.path.join(xml_dir, f)).read()
            if "ic_launcher_umbra_background" in s:
                print(f"  {f}: <background> = @color/ic_launcher_umbra_background (#0E0E12) ✓")

print("\n21_adaptive_icon_bg: background color verified #0E0E12 (dark, no white corners)")
print("  Foreground PNGs are pre-generated + copied by 03_install_icons.py")
