#!/usr/bin/env python3
"""
01_app_name.py — Rename app to "Umbra" across all locales.

Changes:
  - strings_nax.xml: <string name="NagramX">Nagram X</string>  ->  <string name="NagramX">Umbra</string>
  - strings_nax.xml: <string name="XChannel">Nagram X Channel</string>  ->  <string name="XChannel">Umbra Channel</string>
  - All values*/strings.xml: <string name="AppName">...</string>  ->  <string name="AppName">Umbra</string>

Usage: python3 01_app_name.py <nagramx-src-root>
"""
import sys, os, re, glob

SRC = sys.argv[1]
RES = os.path.join(SRC, "TMessagesProj", "src", "main", "res")

changed = 0

# 1. strings_nax.xml — NagramX + XChannel strings (in values/ only)
nax = os.path.join(RES, "values", "strings_nax.xml")
if os.path.exists(nax):
    s = open(nax, encoding="utf-8").read()
    orig = s
    s = re.sub(r'(<string name="NagramX"[^>]*>)Nagram X(</string>)', r'\g<1>Umbra\g<2>', s)
    s = re.sub(r'(<string name="XChannel"[^>]*>)Nagram X Channel(</string>)', r'\g<1>Umbra Channel\g<2>', s)
    if s != orig:
        open(nax, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  patched {nax}")

# 2. All values*/strings.xml — AppName
for strings_xml in sorted(glob.glob(os.path.join(RES, "values*", "strings.xml"))):
    s = open(strings_xml, encoding="utf-8").read()
    orig = s
    # <string name="AppName">Nagram X</string>  or  <string name="AppName">Telegram</string> etc.
    s = re.sub(r'(<string name="AppName"[^>]*>)[^<]*(</string>)', r'\g<1>Umbra\g<2>', s)
    if s != orig:
        open(strings_xml, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  patched {os.path.relpath(strings_xml, SRC)}")

print(f"\n01_app_name: patched {changed} files")
