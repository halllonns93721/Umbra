#!/usr/bin/env python3
"""
20_intro_logo_fix.py — Render eclipse as a centered SQUARE ImageView, not a wordmark ImageSpan.

18_intro_fix.py swapped the wordmark drawable but kept it in the ImageSpan, which
forces the wide wordmark aspect ratio (squish) and shows a light background box.

This patch:
  1. Remove the ImageSpan from the intro title (titles[0]) — use plain text.
  2. Add a standalone centered ImageView with the eclipse logo on slide 1,
     ABOVE the text, with scaleType=fitCenter and transparent background.
  3. The eclipse logo (umbra_eclipse_logo.png) is now truly transparent
     (regenerated from the launcher foreground with alpha channel).

Investigation: IntroActivity.createView() builds the intro layout. The logo
ImageView is added to frameContainerView. We add our eclipse ImageView to
frameLayout2 (the container that also holds the GL textureView, now hidden).

Usage: python3 20_intro_logo_fix.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

intro = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "IntroActivity.java")
if not os.path.exists(intro):
    print("  ERROR: IntroActivity.java not found")
    sys.exit(1)

s = open(intro, encoding="utf-8").read()
orig = s

# 1. Remove the ImageSpan from titles[0] — replace with plain text title.
#    Original: logoDrawable = ...getDrawable(R.drawable.telegram_logo)...; ssb.setSpan(new ImageSpan(logoDrawable), ...); titles[0] = ssb;
#    We already replaced telegram_logo -> umbra_eclipse_logo in 18_intro_fix.py.
#    Now remove the ImageSpan entirely so titles[0] is plain text.
old_logo_block = r'''logoDrawable = context\.getResources\(\)\.getDrawable\(R\.drawable\.umbra_eclipse_logo\)\.mutate\(\);
        logoDrawable\.setBounds\(0, dp\(8\.666f\), dp\(115\), dp\(35\)\);
        SpannableStringBuilder ssb = new SpannableStringBuilder\(LocaleController\.getString\(R\.string\.Page1Title\)\);
        ssb\.setSpan\(new ImageSpan\(logoDrawable\), 0, ssb\.length\(\), Spanned\.SPAN_EXCLUSIVE_EXCLUSIVE\);
        titles\[0\] = ssb;'''

new_logo_block = '''// Umbra: plain text title (no ImageSpan — avoids wordmark aspect squish + white box)
        titles[0] = LocaleController.getString(R.string.Page1Title);'''

if re.search(old_logo_block, s):
    s = re.sub(old_logo_block, new_logo_block, s)
    changed += 1
    print("  Removed ImageSpan from titles[0] (plain text, no squish/box)")
else:
    # Fallback: try the original telegram_logo variant (in case 18 didn't run)
    old_logo_block2 = r'''logoDrawable = context\.getResources\(\)\.getDrawable\(R\.drawable\.telegram_logo\)\.mutate\(\);
        logoDrawable\.setBounds\(0, dp\(8\.666f\), dp\(115\), dp\(35\)\);
        SpannableStringBuilder ssb = new SpannableStringBuilder\(LocaleController\.getString\(R\.string\.Page1Title\)\);
        ssb\.setSpan\(new ImageSpan\(logoDrawable\), 0, ssb\.length\(\), Spanned\.SPAN_EXCLUSIVE_EXCLUSIVE\);
        titles\[0\] = ssb;'''
    if re.search(old_logo_block2, s):
        s = re.sub(old_logo_block2, new_logo_block, s)
        changed += 1
        print("  Removed ImageSpan from titles[0] (was telegram_logo, now plain text)")

# 2. Add a standalone centered eclipse ImageView on slide 1.
#    Find: frameLayout2.addView(textureView, ...) and add our ImageView BEFORE it.
#    The ImageView: 160dp square, fitCenter, transparent, centered.
#    We need imports for ImageView + Gravity (likely already imported).
eclipse_imageview_code = '''// Umbra: standalone centered eclipse logo (transparent, square, no box)
        android.widget.ImageView umbraLogoView = new android.widget.ImageView(context);
        umbraLogoView.setImageResource(R.drawable.umbra_eclipse_logo);
        umbraLogoView.setScaleType(android.widget.ImageView.ScaleType.FIT_CENTER);
        umbraLogoView.setBackgroundColor(android.graphics.Color.TRANSPARENT);
        umbraLogoView.setAdjustViewBounds(true);
        frameLayout2.addView(umbraLogoView, LayoutHelper.createFrame(160, 160, Gravity.CENTER));
        // Hide the GL textureView (Telegram plane animation) — already INVISIBLE from 18_intro_fix.py

'''

# Insert before textureView creation
if 'umbraLogoView' not in s:
    # Find the textureView = new TextureView line and insert before it
    s = s.replace(
        'textureView = new TextureView',
        eclipse_imageview_code + 'textureView = new TextureView',
        1
    )
    changed += 1
    print("  Added standalone eclipse ImageView (160dp, fitCenter, transparent)")

# 3. Re-assert textureView INVISIBLE (from 18_intro_fix.py, in case of re-run)
if 'textureView.setVisibility(View.INVISIBLE)' not in s:
    s = s.replace(
        'textureView = new TextureView(context)',
        'textureView = new TextureView(context);\n        textureView.setVisibility(View.INVISIBLE); // Umbra: hide GL Telegram logo',
        1
    )
    changed += 1

# 4. Re-assert GL clear color = 0xFF0E0E12
s = re.sub(r'c\.drawColor\([^)]+\)', 'c.drawColor(0xFF0E0E12)', s)

if s != orig:
    open(intro, "w", encoding="utf-8").write(s)

print(f"\n20_intro_logo_fix: {changed} changes")
print("  - ImageSpan removed (no squish/white box)")
print("  - Standalone 160dp eclipse ImageView added (fitCenter, transparent)")
print("  - GL textureView hidden (no blue plane)")
