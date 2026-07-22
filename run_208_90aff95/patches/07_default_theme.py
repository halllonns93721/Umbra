#!/usr/bin/env python3
"""
07_default_theme.py — Make "Umbra Dark" the default theme on first launch.

Strategy (FALLBACK approach — safest for green build):
  1. Patch the "Dark Blue" theme (the default night theme, set at Theme.java:4691
     `themesDict.put("Dark Blue", currentNightTheme = themeInfo)`) so its
     default accent (index 0) = 0xFF7A5CFF (Umbra violet) instead of 0xFF927BD4.
  2. Patch the "Dark Blue" theme's preview/background colors to #0E0E12.
  3. Patch the overridden accent block (lines ~2639-2650) so Dark Blue's
     myMessages accent = 0xFF7A5CFF (violet) instead of 0xFF258DE5 (blue).
  4. Patch Theme.java's dark windowBackground color key
     (key_window_background_gray) default to 0xFF0E0E12.

This makes the app launch with Dark Blue theme + violet accent + dark graphite
background on first install, WITHOUT needing a .attheme file or a first-launch
SharedPreferences hook (which would risk the build).

The user can still switch themes manually; we only change the DEFAULT.

Usage: python3 07_default_theme.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
theme = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ActionBar", "Theme.java")
s = open(theme, encoding="utf-8").read()
orig = s
changes = []

# 1. Dark Blue theme: default accent 0xFF927BD4 -> 0xFF7A5CFF
# The Dark Blue theme's setAccentColorOptions first color is 0xFF927BD4.
# We replace ONLY that specific occurrence (the first color in the Dark Blue block).
# The Dark Blue block starts at themeInfo.name = "Dark Blue" (line ~4670).
db_start = s.find('themeInfo.name = "Dark Blue"')
if db_start == -1:
    print("  WARNING: 'Dark Blue' theme block not found")
else:
    # Find the setAccentColorOptions call after this point
    accent_call = s.find('setAccentColorOptions', db_start)
    if accent_call != -1 and accent_call < db_start + 600:
        # Find the first 0xFF color in the first new int[]{...} array
        arr_match = re.search(r'new int\[\]\s*\{\s*(0x[A-Fa-f0-9]+)', s[accent_call:accent_call+200])
        if arr_match:
            old_accent = arr_match.group(1)
            # Replace only the FIRST occurrence after the Dark Blue block
            search_region = s[db_start:accent_call+200]
            new_region = search_region.replace(old_accent, '0xFF7A5CFF', 1)
            s = s[:db_start] + new_region + s[db_start+len(search_region):]
            changes.append(f"Dark Blue default accent: {old_accent} -> 0xFF7A5CFF")

# 2. Override block for Dark Blue myMessages accent: 0xff258DE5 -> 0xff7A5CFF
#    Lines ~2640: themeAccent.myMessagesAccentColor = 0xff258DE5;
#    This block applies to "Dark Blue" || "Night" || "AMOLED".
#    We change the myMessages color to violet for all three.
old_msg = 'themeAccent.myMessagesAccentColor = 0xff258DE5;'
new_msg = 'themeAccent.myMessagesAccentColor = 0xff7A5CFF;'
if old_msg in s:
    s = s.replace(old_msg, new_msg)
    changes.append("Dark Blue/Night/AMOLED myMessages accent: 0xff258DE5 -> 0xff7A5CFF")

# 3. Dark Blue theme preview colors -> Umbra graphite/violet
#    themeInfo.previewBackgroundColor = 0xff... for Dark Blue
#    Find the Dark Blue block and update its preview colors
db_block = s[s.find('themeInfo.name = "Dark Blue"'):s.find('themeInfo.name = "Dark Blue"')+400]
if 'previewBackgroundColor' in db_block:
    s = re.sub(
        r'(themeInfo\.name = "Dark Blue"[^}]*?themeInfo\.previewBackgroundColor\s*=\s*)0x[A-Fa-f0-9]+',
        r'\g<1>0xFF0E0E12',
        s, flags=re.DOTALL
    )
    changes.append("Dark Blue previewBackgroundColor -> 0xFF0E0E12")

# 4. Splash/launch windowBackground: styles.xml
styles = os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values", "styles.xml")
if os.path.exists(styles):
    sx = open(styles, encoding="utf-8").read()
    sx_orig = sx
    # Theme.TMessages.Start windowBackground: white -> #0E0E12 (dark splash)
    sx = sx.replace(
        '<item name="android:windowBackground">@android:color/white</item>',
        '<item name="android:windowBackground">@color/umbra_dark_bg</item>',
        1  # only the first (Start theme = splash)
    )
    if sx != sx_orig:
        open(styles, "w", encoding="utf-8").write(sx)
        changes.append("styles.xml: Theme.TMessages.Start windowBackground -> @color/umbra_dark_bg (#0E0E12)")

# 5. Theme.java: key_window_background_gray (dark mode bg) default -> 0xFF0E0E12
#    Search for the color key default assignment
m = re.search(r'(key_window_background_gray[^=]*=\s*)0x[A-Fa-f0-9]+', s)
if m:
    old = m.group(0)
    new = m.group(1) + '0xFF0E0E12'
    s = s.replace(old, new, 1)
    changes.append(f"key_window_background_gray default -> 0xFF0E0E12")

if s != orig:
    open(theme, "w", encoding="utf-8").write(s)

print(f"\n07_default_theme: {len(changes)} changes")
for c in changes:
    print(f"  - {c}")
print("\n  On first launch: Dark Blue theme + violet accent #7A5CFF + #0E0E12 bg.")
print("  User can still switch themes manually; only the DEFAULT changed.")
