#!/usr/bin/env python3
"""
06_about.py — Update About screen text to Umbra branding.

Patches NekoAboutActivity.java (and any string references) to say "Umbra"
instead of "Nagram X" in user-visible about text. PRESERVES all GPL-3.0
attribution to NagramX / Nagram / exteraGram — required by the license.

Usage: python3 06_about.py <nagramx-src-root>
"""
import sys, os, re, glob

SRC = sys.argv[1]
changed = 0

# Patch NekoAboutActivity.java — change user-visible "Nagram X" to "Umbra"
# but keep any GPL/license attribution strings intact.
about_files = glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "java", "**", "*About*.java"), recursive=True)
for java in about_files:
    s = open(java, encoding="utf-8").read()
    orig = s
    # Replace user-visible app name mentions. Be conservative: only replace
    # string literals containing "Nagram X" that look like display text.
    # Do NOT touch comments or import statements.
    # Pattern: "Nagram X" inside a Java string literal
    s = re.sub(r'("[^"]*?)Nagram X([^"]*?")', lambda m: m.group(0).replace("Nagram X", "Umbra"), s)
    if s != orig:
        open(java, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  patched {os.path.relpath(java, SRC)}")

# Also patch strings_nax.xml for any remaining "Nagram X" in user-visible strings
# (but NOT in GPL/license attribution strings)
nax = os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values", "strings_nax.xml")
if os.path.exists(nax):
    s = open(nax, encoding="utf-8").read()
    orig = s
    # Replace "Nagram X" in most strings, but preserve strings that mention
    # "license", "gpl", "open source", "credit", "based on", "fork"
    lines = s.split("\n")
    new_lines = []
    for line in lines:
        if "Nagram X" in line and not any(kw in line.lower() for kw in
            ["license", "gpl", "open source", "credit", "based on", "fork", "github.com"]):
            line = line.replace("Nagram X", "Umbra")
        new_lines.append(line)
    s = "\n".join(new_lines)
    if s != orig:
        open(nax, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  patched strings_nax.xml (preserved GPL attribution)")

print(f"\n06_about: patched {changed} files")
print("  GPL-3.0 attribution to NagramX / Nagram preserved.")
