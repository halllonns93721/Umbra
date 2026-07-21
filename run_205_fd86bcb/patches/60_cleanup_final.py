#!/usr/bin/env python3
"""
60_cleanup_final.py — Final cleanup: remove debug, restore label, neutralize dead patches.

This patch runs LAST in apply_all.sh and:
1. Removes any Log.d("UMBRA_TITLE") from TextCheckCell.
2. Re-applies NekoSettings label -> "Настройки Umbra" (since step 48 is removed).
3. Does NOT touch msg_settings (patch 54 may still run but its crescent is harmless;
   SolarIcons.kt references msg_settings so it must exist — the crescent is fine).
4. Restores ProfileActivity:14225 to stock (in case any dead patch modified it).

Usage: python3 60_cleanup_final.py <nagramx-src-root>
"""
import sys, os, re, glob

SRC = sys.argv[1]
changed = 0

# 1. Remove Log.d("UMBRA_TITLE") from TextCheckCell
tcc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if os.path.exists(tcc):
    s = open(tcc, encoding="utf-8").read()
    orig = s
    s = re.sub(r'\s*android\.util\.Log\.d\("UMBRA_TITLE"[^;]*;\n', '\n', s)
    if s != orig:
        open(tcc, "w", encoding="utf-8").write(s)
        changed += 1
        print("  TextCheckCell: removed Log.d debug")

# 2. Re-apply NekoSettings label -> "Настройки Umbra"
for strings_xml in glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values*", "strings_neko.xml")):
    s = open(strings_xml, encoding="utf-8").read()
    orig = s
    s = re.sub(r'(<string name="NekoSettings"[^>]*>)[^<]*(</string>)', r'\g<1>Настройки Umbra\g<2>', s)
    if s != orig:
        open(strings_xml, "w", encoding="utf-8").write(s)
        changed += 1
print(f"  NekoSettings label -> 'Настройки Umbra' in {changed} locales")

# 3. Restore ProfileActivity:14225 to stock
profile = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ProfileActivity.java")
if os.path.exists(profile):
    s = open(profile, encoding="utf-8").read()
    orig = s
    s = re.sub(
        r'textCell\.setTextAndIcon\(getString\(R\.string\.NekoSettings\),\s*[^,]+,\s*false\);.*',
        'textCell.setTextAndIcon(getString(R.string.NekoSettings), R.drawable.msg_settings, false);',
        s
    )
    if s != orig:
        open(profile, "w", encoding="utf-8").write(s)
        changed += 1
        print("  ProfileActivity:14225 restored to stock R.drawable.msg_settings")

print(f"\n60_cleanup_final: {changed} changes")
