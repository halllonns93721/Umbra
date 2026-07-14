#!/usr/bin/env python3
"""
32_rename_settings.py — Rename "N-Settings" to "Umbra" + replace gear icon with eclipse.

ProfileActivity.java:14225:
  textCell.setTextAndIcon(getString(R.string.NekoSettings), R.drawable.msg_settings, false);

This patch:
  1. Change the string NekoSettings value -> "Umbra" in all locales.
  2. Replace R.drawable.msg_settings -> R.drawable.ic_launcher_umbra_preview (the eclipse).

Usage: python3 32_rename_settings.py <nagramx-src-root>
"""
import sys, os, re, glob

SRC = sys.argv[1]

# 1. Rename NekoSettings string -> "Umbra" in all locales
changed = 0
for strings_xml in glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values*", "strings_neko.xml")):
    s = open(strings_xml, encoding="utf-8").read()
    orig = s
    # <string name="NekoSettings">N-Settings</string> -> <string name="NekoSettings">Umbra</string>
    s = re.sub(r'(<string name="NekoSettings"[^>]*>)[^<]*(</string>)', r'\g<1>Umbra\g<2>', s)
    if s != orig:
        open(strings_xml, "w", encoding="utf-8").write(s)
        changed += 1

# Also patch the default values/strings_neko.xml if the value isn't "N-Settings"
for strings_xml in glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values", "strings_neko.xml")):
    s = open(strings_xml, encoding="utf-8").read()
    orig = s
    s = re.sub(r'(<string name="NekoSettings"[^>]*>)[^<]*(</string>)', r'\g<1>Umbra\g<2>', s)
    if s != orig:
        open(strings_xml, "w", encoding="utf-8").write(s)

print(f"  Renamed NekoSettings -> 'Umbra' in {changed} locale files")

# 2. Replace the gear icon with the eclipse in ProfileActivity
profile = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ProfileActivity.java")
if os.path.exists(profile):
    s = open(profile, encoding="utf-8").read()
    orig = s
    # Replace: R.drawable.msg_settings, false (the NekoSettings row icon)
    # with: R.drawable.ic_launcher_umbra_preview, false
    old = 'textCell.setTextAndIcon(getString(R.string.NekoSettings), R.drawable.msg_settings, false);'
    new = 'textCell.setTextAndIcon(getString(R.string.NekoSettings), R.drawable.ic_launcher_umbra_preview, false);'
    if old in s:
        s = s.replace(old, new)
        print("  ProfileActivity: NekoSettings icon R.drawable.msg_settings -> R.drawable.ic_launcher_umbra_preview")
    if s != orig:
        open(profile, "w", encoding="utf-8").write(s)

print("\n32_rename_settings: 'N-Settings' -> 'Umbra' + gear icon -> eclipse")
