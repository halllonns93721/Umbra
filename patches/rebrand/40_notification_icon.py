#!/usr/bin/env python3
"""
40_notification_icon.py — Replace notification small icon with Umbra crescent.

The status bar / notification small icon is still NagramX's "N" mark.
This patch:
  1. Installs ic_stat_umbra.png (white monochrome crescent) at all 5 densities.
  2. Replaces ALL setSmallIcon references with R.drawable.ic_stat_umbra:
     - NotificationsController.getNotificationIconResId() -> always return R.drawable.ic_stat_umbra
     - NotificationsService.java:44 -> R.drawable.ic_stat_umbra
     - FilesMigrationService.java -> R.drawable.ic_stat_umbra
  3. Keeps other service icons (ImportingService, VideoEncodingService use system icons).

Usage: python3 40_notification_icon.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# 1. NotificationsController.java — replace getNotificationIconResId() to always return ic_stat_umbra
nc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "messenger", "NotificationsController.java")
if os.path.exists(nc):
    s = open(nc, encoding="utf-8").read()
    orig = s
    # Replace the entire getNotificationIconResId method body
    old = '''private int getNotificationIconResId() {
        int notificationIconConfigValue = NaConfig.INSTANCE.getNotificationIcon().Int();
        switch (notificationIconConfigValue) {
            case 0:
                return R.drawable.notification;
            case 1:
                return R.drawable.nagramx_notification;
            case 2:
                return R.drawable.nagram_notification;
            case 3:
                return R.drawable.neko_notification;
        }

        return R.drawable.notification;
    }'''
    new = '''private int getNotificationIconResId() {
        // Umbra: always use the Umbra crescent notification icon
        return R.drawable.ic_stat_umbra;
    }'''
    if old in s:
        s = s.replace(old, new)
        changed += 1
        print("  NotificationsController.getNotificationIconResId -> R.drawable.ic_stat_umbra")
    if s != orig:
        open(nc, "w", encoding="utf-8").write(s)

# 2. NotificationsService.java — replace neko_notification with ic_stat_umbra
ns = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "messenger", "NotificationsService.java")
if os.path.exists(ns):
    s = open(ns, encoding="utf-8").read()
    orig = s
    s = s.replace('R.drawable.neko_notification', 'R.drawable.ic_stat_umbra')
    s = s.replace('R.drawable.umbra_notification', 'R.drawable.ic_stat_umbra')  # in case 05_notification_icon.py already renamed it
    if s != orig:
        open(ns, "w", encoding="utf-8").write(s)
        changed += 1
        print("  NotificationsService: neko_notification -> ic_stat_umbra")

# 3. FilesMigrationService.java — replace notification with ic_stat_umbra
fms = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "messenger", "FilesMigrationService.java")
if os.path.exists(fms):
    s = open(fms, encoding="utf-8").read()
    orig = s
    s = s.replace('R.drawable.notification', 'R.drawable.ic_stat_umbra')
    if s != orig:
        open(fms, "w", encoding="utf-8").write(s)
        changed += 1
        print("  FilesMigrationService: notification -> ic_stat_umbra")

# 4. Replace ALL remaining references to neko_notification / umbra_notification in Java
import glob
for java_file in glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "**", "*.java"), recursive=True):
    s = open(java_file, encoding="utf-8").read()
    if 'neko_notification' in s or 'umbra_notification' in s:
        orig = s
        s = s.replace('neko_notification', 'ic_stat_umbra')
        s = s.replace('umbra_notification', 'ic_stat_umbra')
        if s != orig:
            open(java_file, "w", encoding="utf-8").write(s)
            changed += 1
            print(f"  {os.path.relpath(java_file, SRC)}: -> ic_stat_umbra")

print(f"\n40_notification_icon: {changed} files patched")
print("  Status bar + notifications now use the Umbra crescent (ic_stat_umbra)")
print("  (ic_stat_umbra.png installed at 5 densities by 03_install_icons.py)")
