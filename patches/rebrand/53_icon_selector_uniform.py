#!/usr/bin/env python3
"""
53_icon_selector_uniform.py — Make all 6 selector previews look uniform.

The 6 Umbra preview icons have mismatched baked backgrounds (black squares/frames)
that don't fill the rounded container. Fix: set a uniform tile background on the
IconHolderView's iconView and clip to a rounded-square shape.

Usage: python3 53_icon_selector_uniform.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
cell = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "AppIconsSelectorCell.java")
if not os.path.exists(cell):
    print("  ERROR: AppIconsSelectorCell.java not found")
    sys.exit(1)

s = open(cell, encoding="utf-8").read()
orig = s

# In IconHolderView constructor, after iconView creation, add:
# - setClipToOutline(true) with a round-rect ViewOutlineProvider
# - set a uniform background color (#0E0E12) so all tiles look the same
old_create = '''iconView = new ImageView(context); // Umbra: plain ImageView (no adaptive mask)
            iconView.setPadding(AndroidUtilities.dp(8), AndroidUtilities.dp(8), AndroidUtilities.dp(8), AndroidUtilities.dp(8));'''

new_create = '''iconView = new ImageView(context); // Umbra: plain ImageView (no adaptive mask)
            iconView.setPadding(AndroidUtilities.dp(8), AndroidUtilities.dp(8), AndroidUtilities.dp(8), AndroidUtilities.dp(8));
            // Umbra: uniform rounded-square tile for all previews
            iconView.setBackgroundColor(0xFF0E0E12);
            iconView.setClipToOutline(true);
            iconView.setOutlineProvider(new android.view.ViewOutlineProvider() {
                @Override
                public void getOutline(View view, android.graphics.Outline outline) {
                    outline.setRoundRect(0, 0, view.getWidth(), view.getHeight(), AndroidUtilities.dp(12));
                }
            });'''

if old_create in s:
    s = s.replace(old_create, new_create)
    print("  AppIconsSelectorCell: iconView uniform dark tile + rounded-square clip")

# Also ensure the fillPaint matches (dark tile, not light)
s = s.replace(
    'fillPaint.setColor(0xFF1A1A20); // Umbra: slightly lighter dark tile so preview is visible',
    'fillPaint.setColor(0xFF0E0E12); // Umbra: uniform dark tile'
)
s = s.replace(
    'fillPaint.setColor(Color.TRANSPARENT); // Umbra: transparent fill (no box behind preview)',
    'fillPaint.setColor(0xFF0E0E12); // Umbra: uniform dark tile'
)

if s != orig:
    open(cell, "w", encoding="utf-8").write(s)

print("\n53_icon_selector_uniform: all 6 previews use uniform dark tile + rounded clip")
