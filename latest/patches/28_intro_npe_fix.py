#!/usr/bin/env python3
"""
28_intro_npe_fix.py — Fix crash: NPE in IntroActivity.updateColors() line 1028.

VERBATIM CRASH:
  FATAL EXCEPTION: main
  java.lang.NullPointerException: Attempt to invoke virtual method
  'void android.graphics.drawable.Drawable.setColorFilter(int, android.graphics.PorterDuff$Mode)'
  on a null object reference
    at org.telegram.ui.IntroActivity.updateColors(IntroActivity.java:1037)
    at org.telegram.ui.IntroActivity.createView(IntroActivity.java:442)

ROOT CAUSE: patch 25 removed the logoDrawable initialization (lines 163-166)
but updateColors() at line 1028 still calls:
  logoDrawable.setColorFilter(Theme.multAlpha(...), PorterDuff.Mode.MULTIPLY);
on the now-null field → NPE → crash-restart loop.

Fix: add a null guard so updateColors() skips setColorFilter when logoDrawable
is null. Do NOT apply any color filter to the new standalone eclipse ImageView.

Usage: python3 28_intro_npe_fix.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
intro = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "IntroActivity.java")
s = open(intro, encoding="utf-8").read()
orig = s

# The NPE line (line ~1028):
#   logoDrawable.setColorFilter(Theme.multAlpha(getThemedColor(Theme.key_actionBarDefaultTitle), 0.9f), PorterDuff.Mode.MULTIPLY);
# Wrap in a null guard.
old = 'logoDrawable.setColorFilter(Theme.multAlpha(getThemedColor(Theme.key_actionBarDefaultTitle), 0.9f), PorterDuff.Mode.MULTIPLY);'
new = 'if (logoDrawable != null) logoDrawable.setColorFilter(Theme.multAlpha(getThemedColor(Theme.key_actionBarDefaultTitle), 0.9f), PorterDuff.Mode.MULTIPLY);'

if old in s:
    s = s.replace(old, new)
    print("  Patched line 1028: null guard on logoDrawable.setColorFilter")
else:
    # Try with possible whitespace variations
    pattern = r'logoDrawable\.setColorFilter\(Theme\.multAlpha\(getThemedColor\(Theme\.key_actionBarDefaultTitle\),\s*0\.9f\),\s*PorterDuff\.Mode\.MULTIPLY\);'
    if re.search(pattern, s):
        s = re.sub(pattern, new, s)
        print("  Patched line 1028: null guard on logoDrawable.setColorFilter (regex)")
    else:
        print("  WARNING: logoDrawable.setColorFilter line not found — may already be guarded")

if s != orig:
    open(intro, "w", encoding="utf-8").write(s)
    print("  IntroActivity.java: null guard added — crash fixed")
