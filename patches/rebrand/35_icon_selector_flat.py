#!/usr/bin/env python3
"""
35_icon_selector_flat.py — Make icon-selector load flat mipmap PNG via plain ImageView.

The selector cell uses AdaptiveIconImageView which renders the adaptive XML
with the system mask, producing a black square. Fix: patch AppIconsSelectorCell
to load the flat density PNG directly (getResources().getDrawable(R.mipmap.ic_launcher_umbra))
and set it on the iconView as a plain drawable, bypassing the adaptive XML.

Also: replace AdaptiveIconImageView with a plain ImageView in IconHolderView
so no adaptive masking occurs.

Usage: python3 35_icon_selector_flat.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
cell = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "AppIconsSelectorCell.java")
if not os.path.exists(cell):
    print("  ERROR: AppIconsSelectorCell.java not found")
    sys.exit(1)

s = open(cell, encoding="utf-8").read()
orig = s

# 1. Replace AdaptiveIconImageView with plain ImageView in IconHolderView
#    Change BOTH the field declaration AND the instantiation.
s = s.replace(
    'private AdaptiveIconImageView iconView;',
    'private ImageView iconView; // Umbra: plain ImageView (no adaptive mask)'
)
s = s.replace(
    'iconView = new AdaptiveIconImageView(context);',
    'iconView = new ImageView(context); // Umbra: plain ImageView (no adaptive mask)'
)

# 2. Remove the setForeground call (ImageView doesn't have setForeground for adaptive)
#    The bind() method calls: holderView.iconView.setForeground(icon.foreground);
#    and: holderView.iconView.setIsNekoXIcon(icon.isNekoX());
#    Both are AdaptiveIconImageView-specific. Comment them out.
s = s.replace(
    'holderView.iconView.setForeground(icon.foreground);',
    '// Umbra: removed setForeground (plain ImageView)'
)
s = s.replace(
    'holderView.iconView.setIsNekoXIcon(icon.isNekoX());',
    '// Umbra: removed setIsNekoXIcon (plain ImageView)'
)

# 3. The bind() method calls iconView.setImageResource(icon.background).
#    For Umbra icons, icon.background = R.mipmap.ic_launcher_umbra* (from patch 30).
#    This loads the flat PNG — but with a plain ImageView it renders correctly
#    (no adaptive mask). So the existing setImageResource is fine now.

if s != orig:
    open(cell, "w", encoding="utf-8").write(s)
    print("  AppIconsSelectorCell: AdaptiveIconImageView -> plain ImageView")
    print("  (removed setForeground + setIsNekoXIcon; setImageResource loads flat PNG)")

print("\n35_icon_selector_flat: selector now renders flat launcher PNG via plain ImageView")
