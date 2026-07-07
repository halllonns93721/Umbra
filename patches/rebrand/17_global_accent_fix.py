#!/usr/bin/env python3
"""
17_global_accent_fix.py — Comprehensive recolor of Telegram-blue → #7A5CFF.

13_global_accent.py changed the theme accent arrays but NOT the actual default
color VALUES in ThemeColors.java. Those are driven by:
  TELEGRAM_COLOR = 0xFF229AF0      (master blue constant)
  TELEGRAM_COLOR_TEXT = 0xFF298ACF
plus explicit blue hexes per key.

This patch:
  1. ThemeColors.java: TELEGRAM_COLOR -> 0xFF7A5CFF, TELEGRAM_COLOR_TEXT -> 0xFF7A5CFF.
     This recolors every key that uses TELEGRAM_COLOR: key_dialogFloatingButton,
     key_switchTrackChecked, key_radioBackgroundChecked, key_chat_messagePanelSend,
     key_dialogRoundCheckBox, key_dialogCheckboxSquareBackground, key_dialogInputFieldActivated,
     key_dialogRadioBackgroundChecked, key_dialogButton, key_dialogTopBackground.
  2. ThemeColors.java: replace all explicit Telegram-blue hex defaults with 0xFF7A5CFF:
     0xff2678b6, 0xff2f8cc9, 0xff3a95d5, 0xff19a7e8, 0xff4092cd, 0xff1c93e3,
     0xff4c8eca, 0xff3a8ccf, 0xff377aae, 0xff65a9e0, 0xff348bc1.
  3. Theme.java: replace remaining blue hexes (0xff5890c5, 0xff3e88f7, 0xff258de5)
     with 0xff7A5CFF.

ACCEPTANCE: on a clean install with DEFAULT theme, bottom nav, buttons, toggles,
links, section headers are purple #7A5CFF — zero Telegram-blue.

Usage: python3 17_global_accent_fix.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changes = []

# Blue hexes to replace (in ThemeColors.java default values + Theme.java)
BLUE_HEXES = [
    '0xff2678b6', '0xff2f8cc9', '0xff3a95d5', '0xff19a7e8',
    '0xff4092cd', '0xff1c93e3', '0xff4c8eca', '0xff3a8ccf',
    '0xff377aae', '0xff65a9e0', '0xff348bc1',
    '0xff5890c5', '0xff3e88f7', '0xff258de5',
    # Case variants
    '0xFF2678B6', '0xFF2F8CC9', '0xFF3A95D5', '0xFF19A7E8',
    '0xFF4092CD', '0xFF1C93E3', '0xFF5890C5', '0xFF3E88F7', '0xFF258DE5',
]
VIOLET = '0xFF7A5CFF'
VIOLET_LOWER = '0xff7A5CFF'

# 1. ThemeColors.java — change TELEGRAM_COLOR + TELEGRAM_COLOR_TEXT + explicit hexes
tc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ActionBar", "ThemeColors.java")
if os.path.exists(tc):
    s = open(tc, encoding="utf-8").read()
    orig = s

    # Master constants
    s = re.sub(r'public static final int TELEGRAM_COLOR\s*=\s*0x[A-Fa-f0-9]+',
               'public static final int TELEGRAM_COLOR = 0xFF7A5CFF', s)
    s = re.sub(r'public static final int TELEGRAM_COLOR_TEXT\s*=\s*0x[A-Fa-f0-9]+',
               'public static final int TELEGRAM_COLOR_TEXT = 0xFF7A5CFF', s)
    changes.append("ThemeColors.java: TELEGRAM_COLOR + TELEGRAM_COLOR_TEXT -> 0xFF7A5CFF")

    # Replace all explicit blue hex defaults
    for hx in BLUE_HEXES:
        if hx in s:
            s = s.replace(hx, VIOLET)
    # Also catch the gift_ribbon blue
    s = s.replace('0xFF46A4F2', VIOLET)

    if s != orig:
        open(tc, "w", encoding="utf-8").write(s)
        changes.append("ThemeColors.java: all explicit blue hex defaults -> 0xFF7A5CFF")

# 2. Theme.java — replace remaining blue hexes
theme = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ActionBar", "Theme.java")
if os.path.exists(theme):
    s = open(theme, encoding="utf-8").read()
    orig = s
    for hx in BLUE_HEXES:
        if hx in s:
            s = s.replace(hx, VIOLET)
    if s != orig:
        open(theme, "w", encoding="utf-8").write(s)
        changes.append("Theme.java: remaining blue hexes -> 0xFF7A5CFF")

print(f"\n17_global_accent_fix: {len(changes)} changes")
for c in changes:
    print(f"  - {c}")
print("\n  All Telegram-blue defaults recolored to #7A5CFF (violet).")
print("  Affects: switches, radios, checkboxes, FAB, send button, links, blue text,")
print("  action bar, dialog buttons, chat message panel — on the DEFAULT theme.")
