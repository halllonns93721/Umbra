#!/usr/bin/env python3
"""
09_app_name_fix.py — Replace ALL remaining "Nagram X" / "Nagram" variants -> "Umbra".

The rebrand-1 step only replaced "NagramX" (no space). The user-visible value
is "Nagram X" (WITH space), so it was missed in chat-list header, settings
title, notification channels, etc.

This patch:
  - In res/values*/strings*.xml: replaces the VALUE of strings (the text
    between <string name="..."> and </string>), NOT the name= attribute.
    The resource KEY (e.g. "Nagram") must stay so Java R.string.Nagram refs work.
  - In NaConfig.kt: customTitle default "Nagram X" -> "Umbra"
  - In Java/Kotlin: "Nagram X" inside string literals -> "Umbra"
  - PRESERVES GPL attribution: does NOT touch strings mentioning
    "license", "gpl", "open source", "credit", "based on", "fork",
    "github.com", "NagramX" in copyright/attribution contexts.

Usage: python3 09_app_name_fix.py <nagramx-src-root>
"""
import sys, os, re, glob

SRC = sys.argv[1]
changed = 0

def is_attribution(line):
    """True if this line contains GPL/attribution context — preserve it."""
    low = line.lower()
    return any(kw in low for kw in [
        "license", "gpl", "open source", "credit", "based on",
        "fork", "github.com", "copyright", "©", "maintained by",
        "radolyn", "nextalone", "nekomimi", "exteragram", "exterareleases",
    ])

# 1. All res/values*/strings*.xml — replace VALUES only, never the name= key
for strings_xml in glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values*", "strings*.xml")):
    s = open(strings_xml, encoding="utf-8").read()
    orig = s
    lines = s.split("\n")
    new_lines = []
    for line in lines:
        if is_attribution(line):
            new_lines.append(line)
            continue
        # Only replace inside the value part of <string name="KEY">VALUE</string>
        # Pattern: keep the opening tag intact, replace in the value.
        m = re.match(r'^(\s*<string[^>]*>)(.*)(</string>\s*)$', line)
        if m:
            open_tag, value, close_tag = m.group(1), m.group(2), m.group(3)
            # Replace in value: "Nagram X" -> "Umbra", standalone "Nagram" -> "Umbra"
            value = value.replace("Nagram X", "Umbra")
            value = re.sub(r'Nagram(?![Xx\w])', 'Umbra', value)
            line = open_tag + value + close_tag
        new_lines.append(line)
    s = "\n".join(new_lines)
    if s != orig:
        open(strings_xml, "w", encoding="utf-8").write(s)
        changed += 1

# 2. NaConfig.kt — customTitle default "Nagram X" -> "Umbra"
naconfig = os.path.join(SRC, "TMessagesProj", "src", "main", "kotlin", "xyz", "nextalone", "nagram", "NaConfig.kt")
if os.path.exists(naconfig):
    s = open(naconfig, encoding="utf-8").read()
    orig = s
    s = s.replace('"Nagram X"', '"Umbra"')
    if s != orig:
        open(naconfig, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  patched NaConfig.kt: customTitle default -> 'Umbra'")

# 3. Any Java/Kotlin source files with user-visible "Nagram X" in string literals
for ext in ("java", "kt"):
    for src_file in glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "**", f"*.{ext}"), recursive=True):
        s = open(src_file, encoding="utf-8").read()
        if "Nagram X" not in s:
            continue
        orig = s
        lines = s.split("\n")
        new_lines = []
        for line in lines:
            if is_attribution(line):
                new_lines.append(line)
                continue
            # Only replace "Nagram X" (with space) inside string literals
            # Do NOT replace "Nagram" alone in Java — it may be R.string.Nagram (resource key)
            def replace_in_strings(m):
                content = m.group(0)
                content = content.replace("Nagram X", "Umbra")
                return content
            line = re.sub(r'"[^"]*"', replace_in_strings, line)
            new_lines.append(line)
        s = "\n".join(new_lines)
        if s != orig:
            open(src_file, "w", encoding="utf-8").write(s)
            changed += 1

print(f"\n09_app_name_fix: patched {changed} files")
print("  Replaced: string VALUES 'Nagram X' -> 'Umbra' (keys + R.string refs preserved)")
print("  GPL attribution preserved.")
