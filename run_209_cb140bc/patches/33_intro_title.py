#!/usr/bin/env python3
"""
33_intro_title.py — Change intro slide-1 title from "Telegram" to "Umbra".

Page1Title string = "Telegram". patch 25 set titles[0] = Page1Title (plain text),
so the intro shows "Telegram". Change the string value to "Umbra".

Usage: python3 33_intro_title.py <nagramx-src-root>
"""
import sys, os, re, glob

SRC = sys.argv[1]
changed = 0

# Change Page1Title in all locales
for strings_xml in glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values*", "strings.xml")):
    s = open(strings_xml, encoding="utf-8").read()
    orig = s
    # <string name="Page1Title">Telegram</string> -> <string name="Page1Title">Umbra</string>
    s = re.sub(r'(<string name="Page1Title"[^>]*>)[^<]*(</string>)', r'\g<1>Umbra\g<2>', s)
    if s != orig:
        open(strings_xml, "w", encoding="utf-8").write(s)
        changed += 1

print(f"  Changed Page1Title 'Telegram' -> 'Umbra' in {changed} locale files")
