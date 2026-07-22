#!/usr/bin/env python3
"""
59_icon_selector_fg_uniform.py — Render foreground-only in selector (uniform previews).

Patch 55 already changes the enum background to R.mipmap.ic_launcher_umbra*_foreground.
But some foreground PNGs may still have opaque backgrounds (from the reference images).
This patch ensures the selector cell renders ONLY the foreground on a uniform dark tile
by setting the iconView background to #0E0E12 and clipping to a rounded square.

Since patch 35 already changed IconHolderView to a plain ImageView, and patch 53
added a uniform dark tile + rounded clip, and patch 55 changed the enum to use
foreground-only drawables, the previews should already be uniform.

This patch is a BELT-AND-SUSPENDERS: it re-asserts the uniform tile and clip
in case prior patches' changes were inconsistent.

Usage: python3 59_icon_selector_fg_uniform.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
cell = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "AppIconsSelectorCell.java")
if not os.path.exists(cell):
    print("  ERROR: AppIconsSelectorCell.java not found")
    sys.exit(1)

s = open(cell, encoding="utf-8").read()
orig = s
changed = False

# 1. Ensure iconView has uniform dark background + rounded clip
#    (patch 53 may have set this, but re-assert)
if 'iconView.setBackgroundColor(0xFF0E0E12)' not in s:
    old = 'iconView = new ImageView(context);'
    if old in s:
        s = s.replace(old, '''iconView = new ImageView(context);
            iconView.setBackgroundColor(0xFF0E0E12);
            iconView.setClipToOutline(true);
            iconView.setOutlineProvider(new android.view.ViewOutlineProvider() {
                @Override
                public void getOutline(View view, android.graphics.Outline outline) {
                    outline.setRoundRect(0, 0, view.getWidth(), view.getHeight(), AndroidUtilities.dp(12));
                }
            });''')
        changed = True
        print("  AppIconsSelectorCell: added uniform dark tile + rounded clip")

# 2. Ensure fillPaint matches the tile color
s = s.replace('fillPaint.setColor(Color.WHITE);', 'fillPaint.setColor(0xFF0E0E12);')
s = s.replace('fillPaint.setColor(Color.TRANSPARENT);', 'fillPaint.setColor(0xFF0E0E12);')
s = s.replace('fillPaint.setColor(0xFF1A1A20);', 'fillPaint.setColor(0xFF0E0E12);')

if s != orig:
    open(cell, "w", encoding="utf-8").write(s)
    changed = True

if changed:
    print("\n59_icon_selector_fg_uniform: uniform dark tile + rounded clip re-asserted")
else:
    print("\n59_icon_selector_fg_uniform: already uniform (no changes needed)")
