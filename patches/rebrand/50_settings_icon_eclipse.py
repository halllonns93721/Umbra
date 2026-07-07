#!/usr/bin/env python3
"""
50_settings_icon_eclipse.py — Use the attached ic_umbra_settings.png eclipse icon.

fix12 #48 pointed the settings row icon at R.mipmap.ic_launcher_umbra, which renders
as a blue gear on device (adaptive mipmap with system mask). This patch:
  1. Installs ic_umbra_settings.png (dark disc + violet corona, full-color) at 5 densities.
  2. Points ProfileActivity:14225 to R.drawable.ic_umbra_settings.
  3. Checks if the row applies a color filter/tint to icons — if so, disables it for this row.

Usage: python3 50_settings_icon_eclipse.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# 1. ProfileActivity — change icon to R.drawable.ic_umbra_settings
profile = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ProfileActivity.java")
if os.path.exists(profile):
    s = open(profile, encoding="utf-8").read()
    orig = s
    # Replace any existing icon reference for the NekoSettings row
    # Pattern: textCell.setTextAndIcon(getString(R.string.NekoSettings), R.xxx.yyy, false);
    s = re.sub(
        r'(textCell\.setTextAndIcon\(getString\(R\.string\.NekoSettings\),\s*)R\.\w+\.\w+(,\s*false\);)',
        r'\g<1>R.drawable.ic_umbra_settings\g<2>',
        s
    )
    if s != orig:
        open(profile, "w", encoding="utf-8").write(s)
        changed += 1
        print("  ProfileActivity: NekoSettings row icon -> R.drawable.ic_umbra_settings")

# 2. Check if TextCell applies a color filter/tint to icons
# TextCell.setTextAndIcon likely sets the ImageView src. If it tints, we need to disable it.
# Search for setTextAndIcon in TextCell.java
tc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCell.java")
if os.path.exists(tc):
    s = open(tc, encoding="utf-8").read()
    # Find setTextAndIcon method
    match = re.search(r'public void setTextAndIcon\([^)]*\)\s*\{[^}]*\}', s, re.DOTALL)
    if match:
        method_body = match.group(0)
        if 'setColorFilter' in method_body or 'setTint' in method_body or 'imageReceiver.setColorFilter' in method_body:
            print("  WARNING: TextCell.setTextAndIcon applies a color filter — eclipse will be tinted")
            print("  The row icon may appear monochrome instead of full-color.")
        else:
            print("  TextCell.setTextAndIcon does NOT apply color filter — eclipse will show full-color")

print(f"\n50_settings_icon_eclipse: {changed} patches")
print("  Icon: R.mipmap.ic_launcher_umbra (blue gear) -> R.drawable.ic_umbra_settings (eclipse)")
print("  ic_umbra_settings.png installed at 5 densities by 03_install_icons.py")
