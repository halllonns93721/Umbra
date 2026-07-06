#!/usr/bin/env python3
"""
24_accent_safety_net.py — Safety-net remap of Telegram-blue -> #7A5CFF in Theme.getColor().

Previous patches (17, 19) changed ThemeColors.java defaults, but the running dark
theme resolves colors from the .attheme files via currentColors[] — NOT from
defaultColors[]. So the blue persists.

This patch adds a FINAL PASS in Theme.getColor(): after resolving the color
(whether from currentColors, fallbackKeys, or getDefaultColor), check if it's
one of the known Telegram-blue ARGB values and remap it to 0xFF7A5CFF.

This is the user's suggested "safety net" approach — guaranteed to catch ALL
blue regardless of source (attheme, accent derivation, hardcoded, etc.).

The blue set: 0xff229af0, 0xff1c93e3, 0xff168acd, 0xff2ca5e0, 0xff3390ec,
0xff4c8eca, 0xff50a8eb, 0xff3a95d5, 0xff4392f0, 0xff3e88f7, 0xff258de5.

Also: the "Начать общение" intro button gradient + story "ДАЛЕЕ" button use
key_chat_messagePanelSend or TELEGRAM_COLOR — both caught by the remap.

Usage: python3 24_accent_safety_net.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
VIOLET = "0xFF7A5CFF"

theme = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ActionBar", "Theme.java")
s = open(theme, encoding="utf-8").read()
orig = s

# Insert a static blue-remap set + helper near the top of the class (after fallbackKeys)
# Find a good insertion point: after the fallbackKeys declaration
insert_point = "private static SparseIntArray fallbackKeys = new SparseIntArray();"
if insert_point in s and "umbraBlueRemap" not in s:
    remap_code = '''
    // Umbra: safety-net remap of Telegram-blue -> #7A5CFF.
    // Catches ALL blue regardless of source (.attheme, accent derivation, hardcoded).
    private static final int UMBRA_VIOLET = 0xFF7A5CFF;
    private static final int[] UMBRA_BLUE_SET = {
        0xFF229AF0, 0xFF1C93E3, 0xFF168ACD, 0xFF2CA5E0, 0xFF3390EC,
        0xFF4C8ECA, 0xFF50A8EB, 0xFF3A95D5, 0xFF4392F0, 0xFF3E88F7,
        0xFF258DE5, 0xFF5890C5, 0xFF2678B6, 0xFF2F8CC9, 0xFF4092CD,
        0xFF65A9E0, 0xFF348BC1, 0xFF19A7E8, 0xFF3A8CCF, 0xFF377AAE,
    };
    private static int umbraRemapBlue(int color) {
        int rgb = color | 0xFF000000; // normalize alpha to full
        for (int blue : UMBRA_BLUE_SET) {
            if (rgb == blue) {
                return UMBRA_VIOLET;
            }
        }
        return color;
    }

'''
    s = s.replace(insert_point, insert_point + "\n" + remap_code)

# Now patch getColor() to call umbraRemapBlue on the return value.
# Find: return getDefaultColor(key);  (appears twice in getColor)
# And: return color;  (at the end of getColor)
# We wrap each return in umbraRemapBlue().

# 1. return getDefaultColor(key); -> return umbraRemapBlue(getDefaultColor(key));
s = s.replace("return getDefaultColor(key);", "return umbraRemapBlue(getDefaultColor(key));")

# 2. The final "return color;" in getColor -> "return umbraRemapBlue(color);"
#    But only the one in getColor, not everywhere. Find the getColor method end.
#    The getColor method ends with: return color;  (after the | 0xff000000 line)
#    We find it by context: the line before is the color |= 0xff000000 block.
old_end = '''        if (key_windowBackgroundWhite == key || key_windowBackgroundGray == key || key_actionBarDefault == key || key_actionBarDefaultArchived == key) {
            color |= 0xff000000;
        }
        return color;
    }'''
new_end = '''        if (key_windowBackgroundWhite == key || key_windowBackgroundGray == key || key_actionBarDefault == key || key_actionBarDefaultArchived == key) {
            color |= 0xff000000;
        }
        return umbraRemapBlue(color);
    }'''
if old_end in s:
    s = s.replace(old_end, new_end)

if s != orig:
    open(theme, "w", encoding="utf-8").write(s)
    print("  Theme.java: added umbraBlueRemap + wrapped getColor() returns")
    print("  Known Telegram-blue ARGBs -> 0xFF7A5CFF (safety net)")
else:
    print("  WARNING: no changes made to Theme.java")
