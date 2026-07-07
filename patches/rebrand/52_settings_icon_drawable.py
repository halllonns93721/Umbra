#!/usr/bin/env python3
"""
52_settings_icon_drawable.py — Use the Drawable overload to clear color filter (blue gear fix).

ROOT CAUSE: ProfileActivity:14225 calls:
  textCell.setTextAndIcon(getString(R.string.NekoSettings), R.drawable.msg_settings, false);
This uses the int resId overload (TextCell line 361) which calls imageView.setImageResource(resId)
but does NOT clear the ColorFilter (set at TextCell line 130).
The ColorFilter tints the icon with key_windowBackgroundWhiteGrayIcon, making it look monochrome.

BUT: the user sees a BLUE gear — this means msg_settings itself is a colored drawable
(not a simple line-art). The fix: use the Drawable overload (TextCell line 401) which
calls imageView.setColorFilter(null) at line 407, showing the full-color eclipse.

Fix:
  1. Load R.drawable.ic_umbra_settings as a Drawable.
  2. Call textCell.setTextAndIcon(getString(R.string.NekoSettings), drawable, false)
     instead of the int resId overload.

Usage: python3 52_settings_icon_drawable.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# ProfileActivity — change the nekoRow icon to use the Drawable overload
profile = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ProfileActivity.java")
if os.path.exists(profile):
    s = open(profile, encoding="utf-8").read()
    orig = s

    # Replace the int-resId call with a Drawable call that clears the color filter
    # Old: textCell.setTextAndIcon(getString(R.string.NekoSettings), R.drawable.xxx, false);
    # New: textCell.setTextAndIcon(getString(R.string.NekoSettings), androidx.core.content.ContextCompat.getDrawable(getContext(), R.drawable.ic_umbra_settings), false);
    old_pattern = r'textCell\.setTextAndIcon\(getString\(R\.string\.NekoSettings\),\s*R\.\w+\.\w+,\s*false\);'
    new_call = 'textCell.setTextAndIcon(getString(R.string.NekoSettings), androidx.core.content.ContextCompat.getDrawable(getContext(), R.drawable.ic_umbra_settings), false); // Umbra: Drawable overload clears color filter'

    if re.search(old_pattern, s):
        s = re.sub(old_pattern, new_call, s)
        changed += 1
        print("  ProfileActivity:14225: switched to Drawable overload (clears color filter)")
    else:
        print("  WARNING: NekoSettings setTextAndIcon not found")

    if s != orig:
        open(profile, "w", encoding="utf-8").write(s)

print(f"\n52_settings_icon_drawable: {changed} patches")
print("  Uses Drawable overload -> imageView.setColorFilter(null) -> full-color eclipse shows")
