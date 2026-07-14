#!/usr/bin/env python3
"""
56_diagnostic_icon.py — DIAGNOSTIC: change settings-row icon to msg_calls (phone icon).

This is a DIAGNOSTIC build to prove which line renders the "Настройки Umbra" row icon.
Changes ONLY the drawable arg on line 14225 from R.drawable.msg_settings to R.drawable.msg_calls.
If the row icon changes to a phone icon on device → this is the right call site.
If it stays a gear → the icon comes from elsewhere.

DO NOT touch any resources, assets, or other patches.

Usage: python3 56_diagnostic_icon.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
profile = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ProfileActivity.java")
if not os.path.exists(profile):
    print("  ERROR: ProfileActivity.java not found")
    sys.exit(1)

s = open(profile, encoding="utf-8").read()
orig = s

# Change ONLY the nekoRow icon to R.drawable.msg_calls (diagnostic)
s = re.sub(
    r'textCell\.setTextAndIcon\(getString\(R\.string\.NekoSettings\),\s*R\.\w+\.\w+,\s*false\);.*',
    'textCell.setTextAndIcon(getString(R.string.NekoSettings), R.drawable.msg_calls, false); // DIAGNOSTIC: phone icon to prove call site',
    s
)

if s != orig:
    open(profile, "w", encoding="utf-8").write(s)
    print("  ProfileActivity:14225: changed icon to R.drawable.msg_calls (DIAGNOSTIC)")
else:
    print("  WARNING: no change made — regex didn't match")
