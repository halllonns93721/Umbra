#!/usr/bin/env python3
"""
48_settings_row_icon.py — Fix the 'Umbra' settings row: blue gear -> eclipse icon + label.

ProfileActivity.java:14225:
  textCell.setTextAndIcon(getString(R.string.NekoSettings), R.drawable.msg_settings, false);

Fix:
  1. Change R.drawable.msg_settings -> R.mipmap.ic_launcher_umbra (the flat launcher PNG,
     confirmed visible on home screen).
  2. Change the NekoSettings string value from "Umbra" to "Настройки Umbra" in all locales.

Usage: python3 48_settings_row_icon.py <nagramx-src-root>
"""
import sys, os, re, glob

SRC = sys.argv[1]
changed = 0

# 1. ProfileActivity — change the icon drawable
profile = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ProfileActivity.java")
if os.path.exists(profile):
    s = open(profile, encoding="utf-8").read()
    orig = s
    # Replace R.drawable.msg_settings with R.mipmap.ic_launcher_umbra for the NekoSettings row
    old = 'textCell.setTextAndIcon(getString(R.string.NekoSettings), R.drawable.msg_settings, false);'
    new = 'textCell.setTextAndIcon(getString(R.string.NekoSettings), R.mipmap.ic_launcher_umbra, false); // Umbra: eclipse icon'
    if old in s:
        s = s.replace(old, new)
        changed += 1
        print("  ProfileActivity:14225: R.drawable.msg_settings -> R.mipmap.ic_launcher_umbra")
    # Also handle the case where patch 32 already changed it to ic_launcher_umbra_preview
    old2 = 'textCell.setTextAndIcon(getString(R.string.NekoSettings), R.drawable.ic_launcher_umbra_preview, false);'
    if old2 in s:
        s = s.replace(old2, new)
        changed += 1
        print("  ProfileActivity: R.drawable.ic_launcher_umbra_preview -> R.mipmap.ic_launcher_umbra")
    if s != orig:
        open(profile, "w", encoding="utf-8").write(s)

# 2. Change NekoSettings string from "Umbra" to "Настройки Umbra" in ALL locales
for strings_xml in glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values*", "strings_neko.xml")):
    s = open(strings_xml, encoding="utf-8").read()
    orig = s
    # Replace the value: "Umbra" -> "Настройки Umbra" (or "N-Settings" -> "Настройки Umbra")
    s = re.sub(r'(<string name="NekoSettings"[^>]*>)[^<]*(</string>)', r'\g<1>Настройки Umbra\g<2>', s)
    if s != orig:
        open(strings_xml, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  {os.path.relpath(strings_xml, SRC)}: NekoSettings -> 'Настройки Umbra'")

print(f"\n48_settings_row_icon: {changed} patches")
print("  Icon: R.drawable.msg_settings (blue gear) -> R.mipmap.ic_launcher_umbra (eclipse)")
print("  Label: 'Umbra' -> 'Настройки Umbra'")
