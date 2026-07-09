#!/usr/bin/env python3
"""
44_photoviewer_menu_fix.py — Fix PhotoViewer 3-dot menu color (dark violet surface, not bright accent).

fix9 #39 changed the popup background to 0xf97A5CFF (pure accent) — too bright.
This patch uses a dark violet-tinted SURFACE instead:
  - popup background (0xf97A5CFF)                 -> 0xF01A1626
  - swipeBackForeground + speed-item background   -> 0xFF201A2E
  - gap separator (0xFF0E0E12)                    -> keep
  - item text/icon tint                           -> keep white/light

This matches the FALLBACK approach from the user's instructions.

Usage: python3 44_photoviewer_menu_fix.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
pv = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "PhotoViewer.java")
if not os.path.exists(pv):
    print("  ERROR: PhotoViewer.java not found")
    sys.exit(1)

s = open(pv, encoding="utf-8").read()
orig = s
count = 0

# Replace the bright accent colors with dark violet-tinted surface
c = s.count('0xf97A5CFF')
s = s.replace('0xf97A5CFF', '0xF01A1626')  # dark violet-tinted surface
if c: count += c; print(f"  Replaced {c}x 0xf97A5CFF -> 0xF01A1626 (popup bg)")

c = s.count('0xFF7A5CFF')
s = s.replace('0xFF7A5CFF', '0xFF201A2E')  # darker violet surface
if c: count += c; print(f"  Replaced {c}x 0xFF7A5CFF -> 0xFF201A2E (swipe-back/speed)")

if s != orig:
    open(pv, "w", encoding="utf-8").write(s)

print(f"\n44_photoviewer_menu_fix: {count} color replacements")
print("  PhotoViewer popup now uses dark violet surface (not bright accent)")
