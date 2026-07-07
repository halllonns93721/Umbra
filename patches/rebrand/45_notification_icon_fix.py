#!/usr/bin/env python3
"""
45_notification_icon_fix.py — Fix notification icon (root cause: patch 40's method-match failed).

Root cause: 05_notification_icon.py (step 05) renamed neko_notification -> umbra_notification
in ALL Java files. 40_notification_icon.py (step 40) expected the ORIGINAL method body with
R.drawable.neko_notification, but by step 40 it's already R.drawable.umbra_notification.
So 40's old-method-match FAILED -> getNotificationIconResId() was never patched -> returns
R.drawable.notification (the old NagramX 'N' icon from notification.webp).

This patch:
  1. Replaces getNotificationIconResId() using a regex that matches ANY drawable reference
     (neko_notification, umbra_notification, notification, nagramx_notification, nagram_notification).
  2. Overwrites notification.webp with ic_stat_umbra.png so even the fallback is the crescent.
  3. Replaces ALL remaining R.drawable.notification refs with R.drawable.ic_stat_umbra.

Usage: python3 45_notification_icon_fix.py <nagramx-src-root>
"""
import sys, os, re, glob, shutil

SRC = sys.argv[1]
changed = 0

# 1. NotificationsController.java — regex-replace getNotificationIconResId (robust)
nc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "messenger", "NotificationsController.java")
if os.path.exists(nc):
    s = open(nc, encoding="utf-8").read()
    orig = s
    # Match the entire method regardless of what drawable names it uses
    s = re.sub(
        r'private int getNotificationIconResId\(\)\s*\{[^}]*\}',
        'private int getNotificationIconResId() {\n        // Umbra: always use the Umbra crescent notification icon\n        return R.drawable.ic_stat_umbra;\n    }',
        s, count=1, flags=re.DOTALL
    )
    if s != orig:
        open(nc, "w", encoding="utf-8").write(s)
        changed += 1
        print("  NotificationsController.getNotificationIconResId -> R.drawable.ic_stat_umbra (regex)")

# 2. Replace ALL remaining R.drawable.notification refs in Java (not just specific files)
for java_file in glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "**", "*.java"), recursive=True):
    s = open(java_file, encoding="utf-8").read()
    orig = s
    # Replace R.drawable.notification (but NOT R.drawable.notification_bg, _bg_low, etc.)
    s = re.sub(r'R\.drawable\.notification\b(?!_)', 'R.drawable.ic_stat_umbra', s)
    # Also replace any remaining neko_notification / umbra_notification / nagram* notification
    s = s.replace('R.drawable.umbra_notification', 'R.drawable.ic_stat_umbra')
    s = s.replace('R.drawable.neko_notification', 'R.drawable.ic_stat_umbra')
    s = s.replace('R.drawable.nagramx_notification', 'R.drawable.ic_stat_umbra')
    s = s.replace('R.drawable.nagram_notification', 'R.drawable.ic_stat_umbra')
    if s != orig:
        open(java_file, "w", encoding="utf-8").write(s)
        changed += 1

# 3. Overwrite notification.webp with ic_stat_umbra.png at all densities
for d in ['mdpi', 'hdpi', 'xhdpi', 'xxhdpi']:
    src_png = os.path.join(SRC, "TMessagesProj", "src", "main", "res", f"drawable-{d}", "ic_stat_umbra.png")
    dst_webp = os.path.join(SRC, "TMessagesProj", "src", "main", "res", f"drawable-{d}", "notification.webp")
    if os.path.exists(src_png):
        # Remove the old .webp and copy the crescent .png as notification.png
        # (Android resolves R.drawable.notification to .png or .webp — .png takes priority)
        if os.path.exists(dst_webp):
            os.remove(dst_webp)
        shutil.copy2(src_png, os.path.join(SRC, "TMessagesProj", "src", "main", "res", f"drawable-{d}", "notification.png"))
        print(f"  Overwrote notification.webp -> notification.png (crescent) at drawable-{d}")

print(f"\n45_notification_icon_fix: {changed} Java files patched + notification.webp overwritten")
print("  Root cause: patch 40's old-method-match failed (05 already renamed neko_notification)")
