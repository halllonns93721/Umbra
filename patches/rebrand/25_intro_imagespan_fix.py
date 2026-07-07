#!/usr/bin/env python3
"""
25_intro_imagespan_fix.py — Actually remove the ImageSpan from titles[0].

20_intro_logo_fix.py tried to remove the ImageSpan but its regex didn't match
the actual code (which still references R.drawable.telegram_logo, not
umbra_eclipse_logo — 18_intro_fix.py's replacement may have been reverted by
the git checkout reset, or the regex was wrong).

This patch uses a simpler, more robust approach: find the exact 4-line block
and replace it with plain text.

Usage: python3 25_intro_imagespan_fix.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
intro = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "IntroActivity.java")
s = open(intro, encoding="utf-8").read()
orig = s

# The exact block (works whether telegram_logo or umbra_eclipse_logo):
#   logoDrawable = context.getResources().getDrawable(R.drawable.XXX).mutate();
#   logoDrawable.setBounds(0, dp(8.666f), dp(115), dp(35));
#   SpannableStringBuilder ssb = new SpannableStringBuilder(LocaleController.getString(R.string.Page1Title));
#   ssb.setSpan(new ImageSpan(logoDrawable), 0, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
#   titles[0] = ssb;

pattern = r'logoDrawable = context\.getResources\(\)\.getDrawable\(R\.drawable\.\w+\)\.mutate\(\);\s*'
pattern += r'logoDrawable\.setBounds\(0, dp\(8\.666f\), dp\(115\), dp\(35\)\);\s*'
pattern += r'SpannableStringBuilder ssb = new SpannableStringBuilder\(LocaleController\.getString\(R\.string\.Page1Title\)\);\s*'
pattern += r'ssb\.setSpan\(new ImageSpan\(logoDrawable\), 0, ssb\.length\(\), Spanned\.SPAN_EXCLUSIVE_EXCLUSIVE\);\s*'
pattern += r'titles\[0\] = ssb;'

replacement = '// Umbra: plain text title (ImageSpan removed — no squish/box)\n        titles[0] = LocaleController.getString(R.string.Page1Title);'

if re.search(pattern, s):
    s = re.sub(pattern, replacement, s)
    print("  Removed ImageSpan from titles[0] (plain text)")
else:
    print("  WARNING: ImageSpan block not found — may already be removed")
    # Check if it's already plain text
    if 'titles[0] = LocaleController.getString(R.string.Page1Title);' in s:
        print("  (titles[0] is already plain text — OK)")

if s != orig:
    open(intro, "w", encoding="utf-8").write(s)
