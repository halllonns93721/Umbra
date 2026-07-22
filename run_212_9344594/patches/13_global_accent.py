#!/usr/bin/env python3
"""
13_global_accent.py — Make #7A5CFF the DEFAULT accent on ALL themes (day + night).

STEP 0.8 only patched the "Dark Blue" (night) theme's default accent. The "Blue"
(day) theme — which is the DEFAULT on a fresh install in light mode — still had
0xFF5890C5 (blue). This patch:

  1. Changes "Blue" (day) theme default accent 0xFF5890C5 -> 0xFF7A5CFF.
  2. Changes "Blue" theme's myMessages accent arrays: replace 0xff258de5 and
     0xff5890c5 with violet equivalents so chat bubbles match.
  3. Adds colorAccent + colorControlActivated to Theme.TMessages in styles.xml
     so native system widgets (switches, checkboxes, radios in system dialogs)
     use violet on a fresh install.
  4. Changes Splash_background in colors.xml from white to #0E0E12.

Usage: python3 13_global_accent.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changes = []

# 1. Theme.java — change "Blue" (day) theme default accent
theme = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ActionBar", "Theme.java")
s = open(theme, encoding="utf-8").read()
orig = s

# The "Blue" theme block starts at: themeInfo.name = "Blue";
# Its accent array first color is 0xFF5890C5.
blue_start = s.find('themeInfo.name = "Blue"')
if blue_start != -1:
    accent_call = s.find('setAccentColorOptions', blue_start)
    if accent_call != -1 and accent_call < blue_start + 600:
        arr_match = re.search(r'new int\[\]\s*\{\s*(0x[A-Fa-f0-9]+)', s[accent_call:accent_call+200])
        if arr_match:
            old_accent = arr_match.group(1)  # 0xFF5890C5
            search_region = s[blue_start:accent_call+200]
            new_region = search_region.replace(old_accent, '0xFF7A5CFF', 1)
            s = s[:blue_start] + new_region + s[blue_start+len(search_region):]
            changes.append(f"Blue (day) default accent: {old_accent} -> 0xFF7A5CFF")

# 2. Replace remaining 0xff258de5 (myMessages override for dark themes) -> 0xff7A5CFF
#    (07_default_theme.py already does this, but re-apply in case of re-runs)
if 'themeAccent.myMessagesAccentColor = 0xff258DE5;' in s:
    s = s.replace('themeAccent.myMessagesAccentColor = 0xff258DE5;', 'themeAccent.myMessagesAccentColor = 0xff7A5CFF;')
    changes.append("Dark Blue/Night/AMOLED myMessages accent: 0xff258DE5 -> 0xff7A5CFF (re-applied)")

if s != orig:
    open(theme, "w", encoding="utf-8").write(s)

# 3. styles.xml — add colorAccent + colorControlActivated to Theme.TMessages
styles = os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values", "styles.xml")
if os.path.exists(styles):
    sx = open(styles, encoding="utf-8").read()
    sx_orig = sx
    # Insert colorAccent items into Theme.TMessages (the main app theme, line ~16)
    # Find: <style name="Theme.TMessages" parent="Theme.AppCompat.Light">
    # Add items after the opening tag if not already present.
    if 'name="colorAccent"' not in sx:
        sx = sx.replace(
            '<style name="Theme.TMessages" parent="Theme.AppCompat.Light">',
            '<style name="Theme.TMessages" parent="Theme.AppCompat.Light">\n'
            '        <item name="colorAccent">@color/umbra_accent</item>\n'
            '        <item name="colorControlActivated">@color/umbra_accent</item>\n'
            '        <item name="colorControlHighlight">@color/umbra_accent_highlight</item>',
            1
        )
        changes.append("styles.xml: added colorAccent/colorControlActivated = @color/umbra_accent to Theme.TMessages")
    if sx != sx_orig:
        open(styles, "w", encoding="utf-8").write(sx)

# 4. colors.xml — Splash_background white -> #0E0E12
colors = os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values", "colors.xml")
if os.path.exists(colors):
    cx = open(colors, encoding="utf-8").read()
    cx_orig = cx
    cx = cx.replace('"<color name="Splash_background">#FFFFFFFF</color>', '<color name="Splash_background">#0E0E12</color>')
    # More robust:
    cx = open(colors, encoding="utf-8").read()  # reset
    cx = re.sub(r'(<color name="Splash_background">)#FFFFFFFF(</color>)', r'\g<1>#0E0E12\g<2>', cx)
    if cx != cx_orig:
        open(colors, "w", encoding="utf-8").write(cx)
        changes.append("colors.xml: Splash_background #FFFFFFFF -> #0E0E12")

print(f"\n13_global_accent: {len(changes)} changes")
for c in changes:
    print(f"  - {c}")
