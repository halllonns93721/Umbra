#!/usr/bin/env python3
"""
05_notification_icon.py — Replace the notification small icon with the Umbra glyph.

NagramX uses R.drawable.neko_notification in NotificationsService.java.
We copy our white crescent glyph (umbra_notification.png) to the same drawable
densities AND patch the Java to reference the new resource name.

Changes:
  - drawable-{mdpi,hdpi,xhdpi,xxhdpi}/umbra_notification.png  (copied by 03_install_icons)
  - NotificationsService.java: R.drawable.neko_notification  ->  R.drawable.umbra_notification

Usage: python3 05_notification_icon.py <nagramx-src-root>
"""
import sys, os, re, glob

SRC = sys.argv[1]
changed = 0

# Patch all Java files that reference neko_notification
for java in glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "java", "**", "*.java"), recursive=True):
    s = open(java, encoding="utf-8").read()
    if "neko_notification" in s:
        orig = s
        s = s.replace("neko_notification", "umbra_notification")
        open(java, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  patched {os.path.relpath(java, SRC)}")

print(f"\n05_notification_icon: patched {changed} Java files")
print("  (icon PNGs were copied by 03_install_icons.py)")
