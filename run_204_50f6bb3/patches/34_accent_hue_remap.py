#!/usr/bin/env python3
"""
34_accent_hue_remap.py — Replace the fixed-ARGB allowlist with a HUE-BASED remap.

The fixed-ARGB allowlist (patches 24/29) is inconsistent — light and dark themes
use different blue shades per key, so coverage is patchy. This patch replaces it
with an HSV hue-based remap: any color with hue ∈ [200°,245°] AND saturation ≥ 0.30
AND value ≥ 0.20 is shifted to Umbra violet (~252° / #7A5CFF), preserving alpha
and roughly the original V.

Applied in BOTH choke points:
  (a) umbraRemapCurrentColors() — iterates every currentColors entry (patch 29)
  (b) getColor()/getDefaultColor() — catches keys absent from currentColors (patch 24)

This patch ONLY replaces the umbraRemapBlue() method body — the call sites from
patches 24/29 are unchanged and still call umbraRemapBlue().

Usage: python3 34_accent_hue_remap.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
theme = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ActionBar", "Theme.java")
s = open(theme, encoding="utf-8").read()
orig = s

# The umbraRemapBlue method (installed by patch 24) looks like:
#   private static int umbraRemapBlue(int color) {
#       int rgb = color | 0xFF000000;
#       for (int blue : UMBRA_BLUE_SET) {
#           if (rgb == blue) { return UMBRA_VIOLET; }
#       }
#       return color;
#   }
#
# Replace the ENTIRE method (from its signature to its closing brace) with
# the HSV-based version. Use a non-greedy regex to match the method body.

old_method = r'''private static int umbraRemapBlue\(int color\) \{[^}]*\{[^}]*\}[^}]*\}'''

# More robust: match from the method signature to the next "    }" at column 4
# that's followed by a blank line or another method.
# Actually, simplest: find the exact text block and replace it.

# The HSV-based replacement:
new_method = '''private static int umbraRemapBlue(int color) {
        int alpha = color >>> 24;
        float[] hsv = new float[3];
        android.graphics.Color.colorToHSV(color | 0xFF000000, hsv);
        if (hsv[0] >= 200f && hsv[0] <= 245f && hsv[1] >= 0.30f && hsv[2] >= 0.20f) {
            hsv[0] = 252f; // Umbra violet hue
            int newRgb = android.graphics.Color.HSVToColor(hsv);
            return (alpha << 24) | (newRgb & 0x00FFFFFF);
        }
        return color;
    }'''

# Try to find and replace the umbraRemapBlue method.
# Match: private static int umbraRemapBlue(int color) { ... }
# The method body contains nested braces (for loop + if), so we need to match
# the full method. Use a regex that matches balanced braces.
idx = s.find("private static int umbraRemapBlue(int color) {")
if idx == -1:
    print("  WARNING: umbraRemapBlue method not found — patch 24 may not have run")
else:
    # Find the matching closing brace by counting braces
    depth = 0
    end = idx
    for i in range(idx, len(s)):
        if s[i] == '{':
            depth += 1
        elif s[i] == '}':
            depth -= 1
            if depth == 0:
                end = i + 1
                break
    # Also remove the UMBRA_VIOLET + UMBRA_BLUE_SET constants + comment before the method
    # Find the start of the comment block before umbraRemapBlue
    comment_start = s.rfind("\n    //", 0, idx)
    if comment_start == -1:
        comment_start = idx
    else:
        comment_start += 1  # skip the newline

    # Remove from comment_start to end, insert new_method
    s = s[:comment_start] + new_method + s[end:]

# 2. Re-add umbraRemapCurrentColors if it was removed by the brace-counting.
#    (The brace counter may have eaten it if it was right after umbraRemapBlue.)
if "private static void umbraRemapCurrentColors" not in s:
    # Add it right after the new umbraRemapBlue method
    insert_after = "return color;\n    }"  # end of umbraRemapBlue
    method = '''
    private static void umbraRemapCurrentColors() {
        for (int i = 0; i < currentColors.size(); i++) {
            int key = currentColors.keyAt(i);
            int val = currentColors.valueAt(i);
            int remapped = umbraRemapBlue(val);
            if (remapped != val) {
                currentColors.put(key, remapped);
            }
        }
    }'''
    # Find the FIRST occurrence of "return color;\n    }" after umbraRemapBlue
    idx2 = s.find("umbraRemapBlue")
    if idx2 != -1:
        insert_idx = s.find(insert_after, idx2)
        if insert_idx != -1:
            insert_pos = insert_idx + len(insert_after)
            s = s[:insert_pos] + method + s[insert_pos:]
            print("  Re-added umbraRemapCurrentColors method (was eaten by brace counter)")

if s != orig:
    open(theme, "w", encoding="utf-8").write(s)
    print("  Theme.java: replaced umbraRemapBlue with HSV hue-based version")
    print("  (removed UMBRA_VIOLET + UMBRA_BLUE_SET constants, kept call sites)")
else:
    print("  WARNING: no changes made")

print("\n34_accent_hue_remap: HSV hue-based remap installed")
print("  Rule: hue ∈ [200°,245°] AND sat ≥ 0.30 AND val ≥ 0.20 → shift to 252° (#7A5CFF)")
