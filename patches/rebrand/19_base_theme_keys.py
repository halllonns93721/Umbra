#!/usr/bin/env python3
"""
19_base_theme_keys.py — Force base theme keys to #7A5CFF (accent) on DEFAULT themes.

17_global_accent_fix.py changed TELEGRAM_COLOR + explicit blue hexes, but many
base theme keys in the dark .attheme files (darkblue.attheme, night.attheme)
still define blue values that OVERRIDE the ThemeColors defaults at runtime.
This patch directly patches the ThemeColors.java default values for the specific
keys the user confirmed are still blue on-device.

Keys forced to 0xFF7A5CFF:
  key_windowBackgroundWhiteBlueHeader, key_windowBackgroundWhiteBlueText,
  key_windowBackgroundWhiteValueText, key_windowBackgroundWhiteLinkText,
  key_windowBackgroundWhiteBlueButton, key_windowBackgroundWhiteBlueIcon,
  key_switchTrackChecked, key_switch2TrackChecked,
  key_checkbox, key_checkboxCheck, key_radioBackgroundChecked,
  key_dialogTextBlue, key_dialogTextLink, key_dialogFloatingButton,
  key_chats_actionBackground, key_chats_menuItemCheck,
  key_chat_fieldOverlayText, key_chat_messagePanelSend,
  key_featuredStickers_addButton.

Also: bottom-nav selected tab uses key_featuredStickers_addButton (MainTabsActivity:627)
and key_windowBackgroundWhiteBlueText for the selected text — both now violet.

Usage: python3 19_base_theme_keys.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
VIOLET = "0xFF7A5CFF"
changes = []

tc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ActionBar", "ThemeColors.java")
if not os.path.exists(tc):
    print("  ERROR: ThemeColors.java not found")
    sys.exit(1)

s = open(tc, encoding="utf-8").read()
orig = s

# Keys to force to violet — these are the ones confirmed still-blue on device.
# Each is a `defaultColors[key_xxx] = 0xHEX;` line.
keys_to_force = [
    "key_windowBackgroundWhiteBlueHeader",
    "key_windowBackgroundWhiteBlueText",
    "key_windowBackgroundWhiteBlueText2",
    "key_windowBackgroundWhiteBlueText3",
    "key_windowBackgroundWhiteBlueText4",
    "key_windowBackgroundWhiteBlueText5",
    "key_windowBackgroundWhiteBlueText6",
    "key_windowBackgroundWhiteBlueText7",
    "key_windowBackgroundWhiteValueText",
    "key_windowBackgroundWhiteLinkText",
    "key_windowBackgroundWhiteBlueButton",
    "key_windowBackgroundWhiteBlueIcon",
    "key_switchTrackChecked",
    "key_switch2TrackChecked",
    "key_checkbox",
    "key_checkboxCheck",
    "key_radioBackgroundChecked",
    "key_dialogTextBlue",
    "key_dialogTextBlue2",
    "key_dialogTextBlue4",
    "key_dialogTextLink",
    "key_dialogFloatingButton",
    "key_chats_actionBackground",
    "key_chats_menuItemCheck",
    "key_chat_fieldOverlayText",
    "key_chat_messagePanelSend",
    "key_featuredStickers_addButton",
]

for key in keys_to_force:
    # Match: defaultColors[key_xxx] = 0xHEX;
    pattern = rf'(defaultColors\[{key}\]\s*=\s*)0x[A-Fa-f0-9]+'
    replacement = rf'\g<1>{VIOLET}'
    new_s, n = re.subn(pattern, replacement, s)
    if n > 0:
        s = new_s
        changes.append(key)

if s != orig:
    open(tc, "w", encoding="utf-8").write(s)

print(f"\n19_base_theme_keys: forced {len(changes)} keys to {VIOLET}")
for k in changes:
    print(f"  - {k}")
if not changes:
    print("  (no changes — keys may already be violet or not found)")
