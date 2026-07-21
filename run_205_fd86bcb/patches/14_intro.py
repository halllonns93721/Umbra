#!/usr/bin/env python3
"""
14_intro.py — Fix intro screen: dark background + Umbra logo.

Investigation findings:
  - IntroActivity.java:163 loads R.drawable.telegram_logo (the Telegram wordmark)
    as the intro screen logo. This is the "blue Telegram logo" the user sees.
  - IntroActivity.java:727 draws the GL background:
    c.drawColor(Theme.getColor(Theme.key_windowBackgroundWhite))
    which is WHITE on the day theme → white/blue flash on cold start.

Fix:
  1. Replace R.drawable.telegram_logo -> R.drawable.umbra_logo (Corona Eclipse,
     already installed at drawable-{hdpi,xhdpi,xxhdpi}/umbra_logo.png by 03_install_icons.py).
  2. Replace c.drawColor(Theme.getColor(Theme.key_windowBackgroundWhite)) ->
     c.drawColor(0xFF0E0E12) so the intro GL background is always dark graphite.

Usage: python3 14_intro.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

intro = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "IntroActivity.java")
if os.path.exists(intro):
    s = open(intro, encoding="utf-8").read()
    orig = s

    # 1. Replace Telegram wordmark logo with Umbra eclipse
    if 'R.drawable.telegram_logo' in s:
        s = s.replace('R.drawable.telegram_logo', 'R.drawable.umbra_logo')
        changed += 1
        print("  IntroActivity: R.drawable.telegram_logo -> R.drawable.umbra_logo")

    # 2. Replace GL clear color: white theme color -> fixed dark graphite
    if 'c.drawColor(Theme.getColor(Theme.key_windowBackgroundWhite))' in s:
        s = s.replace(
            'c.drawColor(Theme.getColor(Theme.key_windowBackgroundWhite))',
            'c.drawColor(0xFF0E0E12)'
        )
        changed += 1
        print("  IntroActivity: GL clear color -> 0xFF0E0E12 (dark graphite)")

    if s != orig:
        open(intro, "w", encoding="utf-8").write(s)

print(f"\n14_intro: patched {changed} spots in IntroActivity.java")
print("  - Logo: Telegram wordmark -> Umbra Corona Eclipse (@drawable/umbra_logo)")
print("  - Background: white theme color -> #0E0E12 (no white/blue flash)")
