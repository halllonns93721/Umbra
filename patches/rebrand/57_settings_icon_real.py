#!/usr/bin/env python3
"""
57_settings_icon_real.py — Fix the REAL settings-row icon in SettingsActivity.java.

ROOT CAUSE (FINALLY FOUND): The "Настройки Umbra" row is built in
SettingsActivity.java:731, NOT ProfileActivity.java:14225.

Line 731:
  items.add(SettingCell.Factory.of(100, 0xFF3CCFFF, 0xFF007AFF, R.drawable.filled_profile_settings, getString(R.string.NekoSettings)));

The blue square = 0xFF3CCFFF (gradient top) + 0xFF007AFF (gradient bottom)
The gear = R.drawable.filled_profile_settings
The label = getString(R.string.NekoSettings) = "Настройки Umbra" (from patch 48)

ProfileActivity:14225 was a DIFFERENT row (the old ProfileActivity settings list,
not the SettingsActivity that the user actually sees).

FIX: Replace the blue colors with dark violet and the gear with the eclipse icon.
  - 0xFF3CCFFF (blue top)    -> 0xFF7A5CFF (violet top = accent)
  - 0xFF007AFF (blue bottom)  -> 0xFF5A3FCC (darker violet bottom)
  - R.drawable.filled_profile_settings (gear) -> R.drawable.ic_umbra_settings (eclipse)

Usage: python3 57_settings_icon_real.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# 1. Fix SettingsActivity.java line 731
sa = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "SettingsActivity.java")
if os.path.exists(sa):
    s = open(sa, encoding="utf-8").read()
    orig = s

    # Replace the NekoSettings row: blue colors + gear -> violet colors + eclipse
    old = 'items.add(SettingCell.Factory.of(100, 0xFF3CCFFF, 0xFF007AFF, R.drawable.filled_profile_settings, getString(R.string.NekoSettings)));'
    new = 'items.add(SettingCell.Factory.of(100, 0xFF7A5CFF, 0xFF5A3FCC, R.drawable.ic_umbra_settings, getString(R.string.NekoSettings))); // Umbra: violet eclipse'

    if old in s:
        s = s.replace(old, new)
        changed += 1
        print("  SettingsActivity:731: blue gear -> violet eclipse (REAL call site)")
    else:
        # Try regex (in case prior patches changed the line)
        s = re.sub(
            r'items\.add\(SettingCell\.Factory\.of\(100,\s*0x[A-Fa-f0-9]+,\s*0x[A-Fa-f0-9]+,\s*R\.drawable\.\w+,\s*getString\(R\.string\.NekoSettings\)\s*\)\s*\);.*',
            'items.add(SettingCell.Factory.of(100, 0xFF7A5CFF, 0xFF5A3FCC, R.drawable.ic_umbra_settings, getString(R.string.NekoSettings))); // Umbra: violet eclipse',
            s
        )
        if s != orig:
            changed += 1
            print("  SettingsActivity:731: blue gear -> violet eclipse (regex fallback)")

    if s != orig:
        open(sa, "w", encoding="utf-8").write(s)

# 2. Also revert the diagnostic patch 56 (msg_calls) on ProfileActivity —
#    that line doesn't render this row, so restore to msg_settings.
profile = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ProfileActivity.java")
if os.path.exists(profile):
    s = open(profile, encoding="utf-8").read()
    orig = s
    # Revert diagnostic: msg_calls -> msg_settings
    s = re.sub(
        r'textCell\.setTextAndIcon\(getString\(R\.string\.NekoSettings\),\s*R\.drawable\.\w+,\s*false\);.*',
        'textCell.setTextAndIcon(getString(R.string.NekoSettings), R.drawable.msg_settings, false);',
        s
    )
    if s != orig:
        open(profile, "w", encoding="utf-8").write(s)
        changed += 1
        print("  ProfileActivity: reverted diagnostic msg_calls -> msg_settings")

print(f"\n57_settings_icon_real: {changed} changes")
print("  ROOT CAUSE: SettingsActivity.java:731 (not ProfileActivity:14225)")
print("  OLD: 0xFF3CCFFF + 0xFF007AFF + filled_profile_settings (blue gear)")
print("  NEW: 0xFF7A5CFF + 0xFF5A3FCC + ic_umbra_settings (violet eclipse)")
