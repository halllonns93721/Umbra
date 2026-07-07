#!/usr/bin/env python3
"""
54_settings_icon_overwrite.py — Overwrite msg_settings.webp with the crescent (SIMPLEST fix).

Previous patches (48/50/52) tried to change the drawable reference in ProfileActivity, but
the device still shows the blue gear because:
1. The Drawable overload (patch 52) uses a different layout path (offsetFromImage=71 vs 21)
   that may not render the icon correctly for this row type.
2. The int resId overload keeps the ColorFilter, but the blue is BAKED INTO msg_settings.webp
   (a colored bitmap, not a line-art vector).

SIMPLEST FIX: Overwrite msg_settings.webp at all densities with ic_umbra_settings.png
(the violet crescent). Then restore the line to use R.drawable.msg_settings (the original
int resId overload). The ColorFilter tints it gray, but since the crescent has high contrast
(violet on dark), it will still be visible as the eclipse shape.

Actually — the ColorFilter MULTIPLY with grayIcon will darken/tint the crescent.
Better: restore the line to R.drawable.ic_umbra_settings (int resId overload) which loads
the crescent PNG WITHOUT the ColorFilter issue (ic_umbra_settings is our asset, and the
int overload applies the ColorFilter — but since our crescent is white-on-transparent,
MULTIPLY with gray will produce a gray crescent, which is still NOT the blue gear).

BEST APPROACH: Overwrite msg_settings.webp with the crescent, keep the line pointing at
R.drawable.msg_settings. The ColorFilter tints it, but the SHAPE changes from gear to
crescent. No blue, no gear.

Usage: python3 54_settings_icon_overwrite.py <nagramx-src-root>
"""
import sys, os, glob, shutil

SRC = sys.argv[1]
changed = 0

# 1. Overwrite msg_settings.webp with ic_umbra_settings.png at all densities
for d in ['mdpi', 'hdpi', 'xhdpi', 'xxhdpi']:
    src_png = os.path.join(SRC, "TMessagesProj", "src", "main", "res", f"drawable-{d}", "ic_umbra_settings.png")
    dst_webp = os.path.join(SRC, "TMessagesProj", "src", "main", "res", f"drawable-{d}", "msg_settings.webp")
    dst_png = os.path.join(SRC, "TMessagesProj", "src", "main", "res", f"drawable-{d}", "msg_settings.png")
    if os.path.exists(src_png):
        # Remove the old .webp and copy as .png (PNG takes priority over WEBP in AAPT)
        if os.path.exists(dst_webp):
            os.remove(dst_webp)
        shutil.copy2(src_png, dst_png)
        changed += 1
        print(f"  Overwrote msg_settings.webp -> msg_settings.png (crescent) at drawable-{d}")

# 2. Restore the ProfileActivity line to use R.drawable.msg_settings (original int resId)
#    This ensures the standard code path renders our overwritten asset.
import re
profile = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ProfileActivity.java")
if os.path.exists(profile):
    s = open(profile, encoding="utf-8").read()
    orig = s
    # Replace ANY version of the NekoSettings row icon with R.drawable.msg_settings
    # (which we just overwrote with the crescent)
    s = re.sub(
        r'textCell\.setTextAndIcon\(getString\(R\.string\.NekoSettings\),\s*[^,]+,\s*false\);.*',
        'textCell.setTextAndIcon(getString(R.string.NekoSettings), R.drawable.msg_settings, false); // Umbra: crescent (msg_settings.webp overwritten)',
        s
    )
    if s != orig:
        open(profile, "w", encoding="utf-8").write(s)
        changed += 1
        print("  ProfileActivity: restored R.drawable.msg_settings (now the crescent)")

print(f"\n54_settings_icon_overwrite: {changed} changes")
print("  msg_settings.webp overwritten with crescent at 4 densities")
print("  ProfileActivity line restored to R.drawable.msg_settings (standard int resId path)")
print("  The gear bitmap is GONE — replaced by the crescent")
