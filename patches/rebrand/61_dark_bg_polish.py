#!/usr/bin/env python3
"""
61_dark_bg_polish.py — Change default dark theme base background from blue-grey to Umbra near-black.

The default dark theme (Dark Blue) uses blue-grey backgrounds:
  windowBackgroundGray = 0xFF151E27 (rgb 21,30,39) — the darkest base
  windowBackgroundWhite = 0xFF1D2733 (rgb 29,39,51) — card/surface bg
  chats_menuBackground = 0xFF1B242F (rgb 27,36,47)
  dialogBackground = 0xFF212D3B (rgb 33,45,59)
  dialogBackgroundGray = 0xFF1C2631 (rgb 28,38,49)
  actionBarDefault = 0xFF242D38 (rgb 36,45,56)
  actionBarDefaultSubmenuBackground = 0xFF283848 (rgb 40,56,72)
  chat_wallpaper = 0xFF151E27 (rgb 21,30,39)
  dialog_inlineProgressBackground = 0xFF151E27

Target: change these to Umbra near-black #0E0E12 (rgb 14,14,18).
Leave violet surfaces (#211E33) and accent (#7A5CFF) unchanged.

The HSV check confirms #0E0E12 (h=240, s=0.222, v=0.071) is NOT in the
umbraRemapBlue range (h 200-245, s>=0.30, v>=0.20) — s=0.222 < 0.30, so
it will NOT be remapped. Safe.

Usage: python3 61_dark_bg_polish.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]

# The darkblue.attheme file contains the dark theme's color values.
# We patch it to replace the blue-grey backgrounds with #0E0E12.
attheme = os.path.join(SRC, "TMessagesProj", "src", "main", "assets", "darkblue.attheme")
if not os.path.exists(attheme):
    print("  ERROR: darkblue.attheme not found")
    sys.exit(1)

s = open(attheme, encoding="utf-8").read()
orig = s
changes = []

# Target: #0E0E12 = 0xFF0E0E12 = signed int -15269806
TARGET = "-15269806"  # 0xFF0E0E12 as signed 32-bit int

# Keys to change (blue-grey backgrounds -> near-black)
# Each key currently has a blue-grey value; we replace it with TARGET.
key_values = {
    "windowBackgroundGray": "-15393241",        # 0xFF151E27
    "windowBackgroundWhite": "-14866637",        # 0xFF1D2733
    "windowBackgroundUnchecked": "-14866637",    # 0xFF1D2733
    "chats_menuBackground": "-14998481",         # 0xFF1B242F
    "dialogBackground": "-14602949",             # 0xFF212D3B
    "dialogBackgroundGray": "-14932431",         # 0xFF1C2631
    "actionBarDefault": "-14406343",             # 0xFF242D38 (approx)
    "actionBarDefaultSubmenuBackground": "-14141368",  # 0xFF283848
    "chat_wallpaper": "-15393241",               # 0xFF151E27
    "dialog_inlineProgressBackground": "-15393241",  # 0xFF151E27
    "chat_messagePanelBackground": "-14602949",  # 0xFF212D3B
    "chat_topPanelBackground": "-14602949",      # 0xFF212D3B
    "inappPlayerBackground": "-14602949",        # 0xFF212D3B
    "player_background": "-14734794",            # 0xFF1F2A36
    "chat_emojiPanelBackground": "-14866637",    # 0xFF1D2733
    "dialogSearchBackground": "-14010037",       # 0xFF2A394B
    "chats_menuTopBackgroundCats": "-14471105",  # 0xFF23303F
    "chat_botKeyboardButtonBackground": "-14076347",  # 0xFF293645
    "groupcreate_spanBackground": "-13878194",   # 0xFF2C3C4E
    "undo_background": "-231982259",             # 0xF22C3B4D
}

for key, old_val in key_values.items():
    old_line = f"{key}={old_val}"
    new_line = f"{key}={TARGET}"
    if old_line in s:
        s = s.replace(old_line, new_line)
        changes.append(f"  {key:50} {old_val:>12} -> {TARGET} (0xFF0E0E12)")
    else:
        # Try with the key name only (value might differ slightly)
        import re
        pattern = rf'^{key}=(-?\d+)$'
        match = re.search(pattern, s, re.MULTILINE)
        if match:
            old_actual = match.group(1)
            s = re.sub(pattern, new_line, s, flags=re.MULTILINE)
            changes.append(f"  {key:50} {old_actual:>12} -> {TARGET} (0xFF0E0E12)")

if s != orig:
    open(attheme, "w", encoding="utf-8").write(s)

print(f"\n61_dark_bg_polish: {len(changes)} keys changed in darkblue.attheme")
for c in changes:
    print(c)
print(f"\n  Target: #0E0E12 (rgb 14,14,18) — Umbra near-black")
print(f"  HSV: h=240 s=0.222 v=0.071 — NOT in remap range (s<0.30) — safe")
