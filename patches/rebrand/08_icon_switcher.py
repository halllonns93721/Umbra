#!/usr/bin/env python3
"""
08_icon_switcher.py — Add Umbra icons to the in-app icon switcher.

Patches LauncherIconController.java to add 6 Umbra icons to the LauncherIcon enum:
  - UMBRA (default, Glassmorphism Eclipse)
  - UMBRA_HIDDEN_U
  - UMBRA_TOTAL_ECLIPSE
  - UMBRA_NEON_RING
  - UMBRA_CRESCENT_OVERLAP
  - UMBRA_DETAILED_ECLIPSE

Each maps to its activity-alias (from 04_manifest.py) and uses the icon
drawables already installed by 03_install_icons.py.

Also patches tryFixLauncherIconIfNeeded() to default to UMBRA instead of BLUE,
so on first launch the Umbra icon is selected.

Adds AppIcon string resources for the 6 new icons.

Usage: python3 08_icon_switcher.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# 1. Patch LauncherIconController.java
lic = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "LauncherIconController.java")
s = open(lic, encoding="utf-8").read()
orig = s

# 1a. Change tryFixLauncherIconIfNeeded default: BLUE -> UMBRA
s = s.replace('setIcon(LauncherIcon.BLUE);', 'setIcon(LauncherIcon.UMBRA);')

# 1b. Change isEnabled DEFAULT fallback: icon == BLUE -> icon == UMBRA
s = s.replace(
    'return i == PackageManager.COMPONENT_ENABLED_STATE_ENABLED || i == PackageManager.COMPONENT_ENABLED_STATE_DEFAULT && icon == LauncherIcon.BLUE;',
    'return i == PackageManager.COMPONENT_ENABLED_STATE_ENABLED || i == PackageManager.COMPONENT_ENABLED_STATE_DEFAULT && icon == LauncherIcon.UMBRA;'
)

# 1c. Add 6 Umbra enum entries BEFORE the DEFAULT entry (so UMBRA is first = default)
umbra_entries = '''        UMBRA("UmbraIcon", R.mipmap.ic_launcher_umbra, R.color.ic_launcher_umbra_background, R.string.AppIconUmbra),
        UMBRA_HIDDEN_U("UmbraIconHiddenU", R.mipmap.ic_launcher_umbra_hidden_u, R.color.ic_launcher_umbra_background, R.string.AppIconUmbraHiddenU),
        UMBRA_TOTAL_ECLIPSE("UmbraIconTotalEclipse", R.mipmap.ic_launcher_umbra_total_eclipse, R.color.ic_launcher_umbra_background, R.string.AppIconUmbraTotalEclipse),
        UMBRA_NEON_RING("UmbraIconNeonRing", R.mipmap.ic_launcher_umbra_neon_ring, R.color.ic_launcher_umbra_background, R.string.AppIconUmbraNeonRing),
        UMBRA_CRESCENT_OVERLAP("UmbraIconCrescentOverlap", R.mipmap.ic_launcher_umbra_crescent_overlap, R.color.ic_launcher_umbra_background, R.string.AppIconUmbraCrescentOverlap),
        UMBRA_DETAILED_ECLIPSE("UmbraIconDetailedEclipse", R.mipmap.ic_launcher_umbra_detailed_eclipse, R.color.ic_launcher_umbra_background, R.string.AppIconUmbraDetailedEclipse),
        DEFAULT("DefaultIcon", R.mipmap.ic_launcher_nagram, R.mipmap.icon_background_nagram, R.string.AppIconDefault),'''

old_default_line = '        DEFAULT("DefaultIcon", R.mipmap.ic_launcher_nagram, R.mipmap.icon_background_nagram, R.string.AppIconDefault),'
if old_default_line in s:
    s = s.replace(old_default_line, umbra_entries)
    changed += 1

if s != orig:
    open(lic, "w", encoding="utf-8").write(s)
    print(f"  patched LauncherIconController.java: +6 Umbra icons, default = UMBRA")

# 2. Add AppIcon string resources
strings_na = os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values", "strings_na.xml")
if os.path.exists(strings_na):
    sx = open(strings_na, encoding="utf-8").read()
    orig_sx = sx
    umbra_strings = '''    <string name="AppIconUmbra">Umbra</string>
    <string name="AppIconUmbraHiddenU">Umbra: Hidden U</string>
    <string name="AppIconUmbraTotalEclipse">Umbra: Total Eclipse</string>
    <string name="AppIconUmbraNeonRing">Umbra: Neon Ring</string>
    <string name="AppIconUmbraCrescentOverlap">Umbra: Crescent Overlap</string>
    <string name="AppIconUmbraDetailedEclipse">Umbra: Detailed Eclipse</string>
'''
    if 'AppIconUmbra' not in sx:
        sx = sx.replace('</resources>', umbra_strings + '</resources>')
        open(strings_na, "w", encoding="utf-8").write(sx)
        changed += 1
        print(f"  patched strings_na.xml: +6 AppIconUmbra strings")

print(f"\n08_icon_switcher: {changed} files patched")
print("  Settings -> App Icon now shows 6 Umbra icons (first = default selected)")
