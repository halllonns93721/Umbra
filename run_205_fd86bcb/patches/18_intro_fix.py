#!/usr/bin/env python3
"""
18_intro_fix.py — Fix intro logo + background (the BIG blue Telegram logo on slide 1).

14_intro.py replaced R.drawable.telegram_logo (the wordmark in the intro title)
but the BIG blue logo on intro slide 1 is a SEPARATE GL-rendered element:
IntroActivity.EGLThread loads GL textures (intro_tg_plane, intro_powerful_*, etc.)
and draws the Telegram paper-plane animation. The 'tiny logo in a white box' was
the umbra_logo.png drawable rendered small inside an ImageSpan with a white bg.

This patch:
  1. Replace R.drawable.telegram_logo (the wordmark ImageSpan) -> R.drawable.umbra_eclipse_logo
     (288px high-res transparent eclipse, generated from the launcher foreground).
     Remove the white-box: the ImageSpan now uses a transparent PNG.
  2. Disable the GL intro animation: set the EGLThread to not start / make the
     textureView invisible, so only the static dark background + text shows.
     (Full animated eclipse is a later polish step — per user instruction.)
  3. Re-assert GL clear color = 0xFF0E0E12 (from 14_intro.py, kept).
  4. Re-assert Splash_background = #0E0E12.

This is the safest approach: no GL logo, no white box, just dark bg + text +
static eclipse wordmark replacement. The intro slides still scroll with text.

Usage: python3 18_intro_fix.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

intro = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "IntroActivity.java")
if os.path.exists(intro):
    s = open(intro, encoding="utf-8").read()
    orig = s

    # 1. Replace telegram_logo wordmark -> umbra_eclipse_logo (high-res transparent)
    if 'R.drawable.telegram_logo' in s:
        s = s.replace('R.drawable.telegram_logo', 'R.drawable.umbra_eclipse_logo')
        changed += 1
        print("  IntroActivity: R.drawable.telegram_logo -> R.drawable.umbra_eclipse_logo (288px transparent)")

    # 2. Re-assert GL clear color = 0xFF0E0E12
    if 'c.drawColor(Theme.getColor(Theme.key_windowBackgroundWhite))' in s:
        s = s.replace('c.drawColor(Theme.getColor(Theme.key_windowBackgroundWhite))', 'c.drawColor(0xFF0E0E12)')
        changed += 1
        print("  IntroActivity: GL clear color -> 0xFF0E0E12")
    elif 'c.drawColor(0xFF0E0E12)' not in s:
        # Find any drawColor and set it
        s = re.sub(r'c\.drawColor\([^)]+\)', 'c.drawColor(0xFF0E0E12)', s)
        changed += 1
        print("  IntroActivity: GL clear color -> 0xFF0E0E12 (regex)")

    # 3. Disable the GL textureView (the big blue plane animation) — set it invisible.
    #    Find: frameLayout2.addView(textureView, ...) and add textureView.setVisibility(View.INVISIBLE)
    #    after textureView is created. Safer: patch the EGLThread to not draw textures.
    #    Simplest: make textureView invisible so the GL surface never shows.
    if 'textureView = new TextureView' in s and 'textureView.setVisibility(View.INVISIBLE)' not in s:
        s = s.replace(
            'textureView = new TextureView(context)',
            'textureView = new TextureView(context);\n        textureView.setVisibility(View.INVISIBLE); // Umbra: hide GL Telegram logo'
        )
        changed += 1
        print("  IntroActivity: textureView set INVISIBLE (hides GL blue plane animation)")

    if s != orig:
        open(intro, "w", encoding="utf-8").write(s)

# 4. Re-assert Splash_background = #0E0E12
colors = os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values", "colors.xml")
if os.path.exists(colors):
    cx = open(colors, encoding="utf-8").read()
    cx_orig = cx
    cx = re.sub(r'(<color name="Splash_background">)[^<]*(</color>)', r'\g<1>#0E0E12\g<2>', cx)
    if cx != cx_orig:
        open(colors, "w", encoding="utf-8").write(cx)
        changed += 1
        print("  colors.xml: Splash_background -> #0E0E12")

print(f"\n18_intro_fix: {changed} changes")
print("  - Big blue GL logo: hidden (textureView INVISIBLE)")
print("  - Wordmark logo: -> umbra_eclipse_logo (288px transparent, no white box)")
print("  - Background: #0E0E12 (GL clear + Splash_background)")
