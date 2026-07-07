#!/usr/bin/env python3
"""
45_notification_icon_fix.py — Fix notification icon (root cause: patch 40's method-match failed).

Root cause: 05_notification_icon.py renamed neko_notification -> umbra_notification.
40_notification_icon.py expected the original method body — match failed.

This patch uses a robust regex to replace getNotificationIconResId() regardless of
what drawable names it references. Also overwrites notification.webp with the crescent.

Usage: python3 45_notification_icon_fix.py <nagramx-src-root>
"""
import sys, os, re, glob, shutil

SRC = sys.argv[1]
changed = 0

# 1. NotificationsController.java — replace getNotificationIconResId method
nc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "messenger", "NotificationsController.java")
if os.path.exists(nc):
    s = open(nc, encoding="utf-8").read()
    orig = s
    
    # Find the method by signature, then use brace counting to find its end
    method_sig = "private int getNotificationIconResId()"
    idx = s.find(method_sig)
    if idx != -1:
        # Find the opening brace
        brace_start = s.find('{', idx)
        if brace_start != -1:
            # Count braces to find the matching close
            depth = 0
            method_end = brace_start
            for i in range(brace_start, len(s)):
                if s[i] == '{':
                    depth += 1
                elif s[i] == '}':
                    depth -= 1
                    if depth == 0:
                        method_end = i + 1
                        break
            # Replace the entire method
            new_method = '''private int getNotificationIconResId() {
        // Umbra: always use the Umbra crescent notification icon
        return R.drawable.ic_stat_umbra;
    }'''
            s = s[:idx] + new_method + s[method_end:]
            changed += 1
            print("  NotificationsController.getNotificationIconResId -> R.drawable.ic_stat_umbra (brace-counted)")
    
    if s != orig:
        open(nc, "w", encoding="utf-8").write(s)

# 2. Replace ALL R.drawable.notification refs (word boundary, not _bg etc.)
for java_file in glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "**", "*.java"), recursive=True):
    s = open(java_file, encoding="utf-8").read()
    orig = s
    s = re.sub(r'R\.drawable\.notification\b(?!_)', 'R.drawable.ic_stat_umbra', s)
    s = s.replace('R.drawable.umbra_notification', 'R.drawable.ic_stat_umbra')
    s = s.replace('R.drawable.neko_notification', 'R.drawable.ic_stat_umbra')
    s = s.replace('R.drawable.nagramx_notification', 'R.drawable.ic_stat_umbra')
    s = s.replace('R.drawable.nagram_notification', 'R.drawable.ic_stat_umbra')
    if s != orig:
        open(java_file, "w", encoding="utf-8").write(s)
        changed += 1

# 3. Overwrite notification.webp with ic_stat_umbra.png
for d in ['mdpi', 'hdpi', 'xhdpi', 'xxhdpi']:
    src_png = os.path.join(SRC, "TMessagesProj", "src", "main", "res", f"drawable-{d}", "ic_stat_umbra.png")
    dst_webp = os.path.join(SRC, "TMessagesProj", "src", "main", "res", f"drawable-{d}", "notification.webp")
    dst_png = os.path.join(SRC, "TMessagesProj", "src", "main", "res", f"drawable-{d}", "notification.png")
    if os.path.exists(src_png):
        if os.path.exists(dst_webp):
            os.remove(dst_webp)
        shutil.copy2(src_png, dst_png)
        print(f"  Overwrote notification.webp -> notification.png (crescent) at drawable-{d}")

print(f"\n45_notification_icon_fix: {changed} files patched + notification.webp overwritten")
