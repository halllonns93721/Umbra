#!/usr/bin/env python3
"""
29_accent_currentcolors.py — Post-process Theme.currentColors to remap blue -> violet.

24_accent_safety_net.py wrapped getColor() returns, but the dark theme's colors
are served from Theme.currentColors and RETURN before reaching the wrapped
getDefaultColor path, so the remap never runs for them.

This patch adds a post-processing step in Theme.refreshThemeColors() — right
after currentColors is populated (currentColorsNoAccent.clone() + accent.fillAccentColors),
iterate ALL entries and replace any value in the Telegram-blue ARGB set with 0xFF7A5CFF.

Also: set the intro "Начать общение" button gradient stops to violet #7A5CFF -> corona #B9A7FF.

Usage: python3 29_accent_currentcolors.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
VIOLET = "0xFF7A5CFF"
CORONA = "0xFFB9A7FF"

# ─── 1. Theme.java: post-process currentColors in refreshThemeColors() ───
theme = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ActionBar", "Theme.java")
s = open(theme, encoding="utf-8").read()
orig = s

# Insert the remap call right after "applyCommonTheme();" in refreshThemeColors
# (which is after currentColors is fully populated).
old = '''        if (!messages) {
            boolean async = !(LaunchActivity.getLastFragment() instanceof ChatActivity);
            reloadWallpaper(async);
        }
        applyCommonTheme();'''

new = '''        if (!messages) {
            boolean async = !(LaunchActivity.getLastFragment() instanceof ChatActivity);
            reloadWallpaper(async);
        }
        applyCommonTheme();
        // Umbra: post-process currentColors — remap any Telegram-blue to #7A5CFF.
        umbraRemapCurrentColors();'''

if old in s and "umbraRemapCurrentColors" not in s:
    s = s.replace(old, new)

# Add the umbraRemapCurrentColors() method near the umbraRemapBlue helper.
if "umbraRemapCurrentColors" not in s:
    insert_after = "private static int umbraRemapBlue(int color) {"
    # Find the end of umbraRemapBlue method and add after it
    idx = s.find(insert_after)
    if idx != -1:
        # Find the closing brace of umbraRemapBlue
        brace_end = s.find("}\n", idx)
        if brace_end != -1:
            method = '''
    private static void umbraRemapCurrentColors() {
        // Safety net: remap any Telegram-blue in currentColors to #7A5CFF.
        for (int i = 0; i < currentColors.size(); i++) {
            int key = currentColors.keyAt(i);
            int val = currentColors.valueAt(i);
            int remapped = umbraRemapBlue(val);
            if (remapped != val) {
                currentColors.put(key, remapped);
            }
        }
    }
'''
            s = s[:brace_end + 2] + method + s[brace_end + 2:]

if s != orig:
    open(theme, "w", encoding="utf-8").write(s)
    print("  Theme.java: added umbraRemapCurrentColors() call in refreshThemeColors()")

# ─── 2. IntroActivity: fix the gradient button colors ───
intro = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "IntroActivity.java")
if os.path.exists(intro):
    s = open(intro, encoding="utf-8").read()
    orig = s
    # The gradient uses key_featuredStickers_addButton + key_featuredStickers_addButton2.
    # These are now violet via the currentColors remap. But to be safe, force the gradient
    # to violet -> corona explicitly.
    old_grad = 'startMessagingButtonBackground.setColors(new int[]{getThemedColor(Theme.key_featuredStickers_addButton), getThemedColor(Theme.key_featuredStickers_addButton2)});'
    new_grad = 'startMessagingButtonBackground.setColors(new int[]{0xFF7A5CFF, 0xFFB9A7FF}); // Umbra: violet -> corona gradient'
    if old_grad in s:
        s = s.replace(old_grad, new_grad)
        print("  IntroActivity: gradient -> violet #7A5CFF -> corona #B9A7FF")
    if s != orig:
        open(intro, "w", encoding="utf-8").write(s)

print("\n29_accent_currentcolors: currentColors remap + intro gradient fixed")
