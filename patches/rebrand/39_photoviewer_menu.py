#!/usr/bin/env python3
"""
39_photoviewer_menu.py — Theme the PhotoViewer 3-dot popup menu to Umbra violet.

The PhotoViewer overflow menu (Save to Gallery, Open in..., Show all media, etc.)
uses hardcoded dark colors (0xf9222222, 0xff222222, 0xff181818) instead of
themed keys. This patch replaces them with violet-themed colors.

Files: PhotoViewer.java
  - menuItem.redrawPopup(0xf9222222) -> 0xf97A5CFF (violet with alpha)
  - videoItem.redrawPopup(0xf9222222) -> 0xf97A5CFF
  - menuItem.getPopupLayout().setSwipeBackForegroundColor(0xff222222) -> 0xFF7A5CFF
  - videoItem.getPopupLayout().setSwipeBackForegroundColor(0xff222222) -> 0xFF7A5CFF
  - speedItem.setBackgroundColor(0xff222222) -> 0xFF7A5CFF
  - galleryGap.setColor(0xff181818) -> 0xFF0E0E12 (dark bg, matches theme)
  - speedGap.setColor(0xff181818) -> 0xFF0E0E12
  - gap.setColor(0xff181818) -> 0xFF0E0E12

Usage: python3 39_photoviewer_menu.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
pv = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "PhotoViewer.java")
if not os.path.exists(pv):
    print("  ERROR: PhotoViewer.java not found")
    sys.exit(1)

s = open(pv, encoding="utf-8").read()
orig = s
count = 0

# Replace popup background colors (0xf9222222 -> 0xf97A5CFF)
c = s.count('0xf9222222')
s = s.replace('0xf9222222', '0xf97A5CFF')  # violet with alpha
if c: count += c; print(f"  Replaced {c}x 0xf9222222 -> 0xf97A5CFF (popup bg)")

# Replace swipe-back foreground colors (0xff222222 -> 0xFF7A5CFF)
c = s.count('0xff222222')
s = s.replace('0xff222222', '0xFF7A5CFF')
if c: count += c; print(f"  Replaced {c}x 0xff222222 -> 0xFF7A5CFF (swipe-back fg)")

# Replace speed item background (already covered by 0xff222222 above)

# Replace gap colors (0xff181818 -> 0xFF0E0E12 dark bg)
c = s.count('0xff181818')
s = s.replace('0xff181818', '0xFF0E0E12')
if c: count += c; print(f"  Replaced {c}x 0xff181818 -> 0xFF0E0E12 (gap color)")

if s != orig:
    open(pv, "w", encoding="utf-8").write(s)

print(f"\n39_photoviewer_menu: {count} color replacements in PhotoViewer.java")
print("  3-dot popup menu now uses Umbra violet background")
