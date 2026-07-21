#!/usr/bin/env python3
"""
37_intro_title_code.py — Set intro slide-1 title to "Umbra" directly in code.

Patch 33 changed the Page1Title string, but the intro title didn't change because:
  1. titles[0] is set to an ImageSpan-wrapped Page1Title (line 165-167).
  2. Patch 25 removed the ImageSpan and set titles[0] = Page1Title (plain text).
  3. But the git checkout reset restores the ORIGINAL code before patches run.
     If patch 25's regex doesn't match (which it didn't in fix5), titles[0]
     stays as the ImageSpan-wrapped "Telegram".

This patch sets titles[0] = "Umbra" directly in code, regardless of what
Page1Title says. Also handles the case where the ImageSpan block is still present.

Usage: python3 37_intro_title_code.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
intro = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "IntroActivity.java")
s = open(intro, encoding="utf-8").read()
orig = s

# The titles array is set at line 142:
#   titles = new CharSequence[]{
#       null,    ← index 0 is null here
#       Page2Title, ...
#   };
# Then at line 165-167:
#   logoDrawable = ...getDrawable(R.drawable.telegram_logo)...
#   ssb = new SpannableStringBuilder(Page1Title)
#   ssb.setSpan(new ImageSpan(logoDrawable), ...)
#   titles[0] = ssb;
#
# Patch 25 should have removed the ImageSpan block. If it did, titles[0] = Page1Title.
# If it didn't, titles[0] = ssb (ImageSpan).
# Either way, we force titles[0] = "Umbra" AFTER the ImageSpan block.

# Find: titles[0] = ssb;  OR  titles[0] = LocaleController.getString(R.string.Page1Title);
# Replace with: titles[0] = "Umbra";
pattern = r'titles\[0\]\s*=\s*[^;]+;'
if re.search(pattern, s):
    s = re.sub(pattern, 'titles[0] = "Umbra"; // Umbra: force slide-1 title', s)
    print('  Set titles[0] = "Umbra" (direct code, regardless of Page1Title)')
else:
    print("  WARNING: titles[0] assignment not found")

if s != orig:
    open(intro, "w", encoding="utf-8").write(s)

print("\n37_intro_title_code: intro slide-1 title = 'Umbra' (direct code)")
