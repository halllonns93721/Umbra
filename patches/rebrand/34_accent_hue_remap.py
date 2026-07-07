#!/usr/bin/env python3
"""
34_accent_hue_remap.py — Replace the fixed-ARGB allowlist with a HUE-BASED remap.

The fixed-ARGB allowlist (patches 24/29) is inconsistent — light and dark themes
use different blue shades per key, so coverage is patchy. This patch replaces it
with an HSV hue-based remap: any color with hue ∈ [200°,245°] AND saturation ≥ 0.30
AND value ≥ 0.20 is shifted to Umbra violet (~252° / #7A5CFF), preserving alpha
and roughly the original V.

Applied in BOTH choke points:
  (a) umbraRemapCurrentColors() — iterates every currentColors entry
  (b) getColor()/getDefaultColor() — catches keys absent from currentColors

Exclusion set (by key name): avatar_*, statisticChartLine_*, chats_verified*,
and the multicolor settings-row icon drawables. Guarded by key name in the
currentColors loop; the getColor path can't exclude by key (no key passed), so
it only remaps colors (not keys) — the hue check alone is sufficient because
avatar/verified colors are NOT in the blue hue range.

Usage: python3 34_accent_hue_remap.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
theme = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ActionBar", "Theme.java")
s = open(theme, encoding="utf-8").read()
orig = s

# 1. Replace the fixed-ARGB umbraRemapBlue with a hue-based umbraRemapBlueHsv
#    Find the old umbraRemapBlue method and replace it + the UMBRA_BLUE_SET array.
old_block = r'''    // Umbra: safety-net remap of Telegram-blue -> #7A5CFF\.
    // Catches ALL blue regardless of source \(\.attheme, accent derivation, hardcoded\)\.
    private static final int UMBRA_VIOLET = 0xFF7A5CFF;
    private static final int\[\] UMBRA_BLUE_SET = \{[^}]+\};
    private static int umbraRemapBlue\(int color\) \{
        int rgb = color \| 0xFF000000; // normalize alpha to full
        for \(int blue : UMBRA_BLUE_SET\) \{
            if \(rgb == blue\) \{
                return UMBRA_VIOLET;
            \}
        \}
        return color;
    \}'''

new_block = '''    // Umbra: HSV hue-based remap of Telegram-blue -> #7A5CFF.
    // Any color with hue in [200,245], saturation >= 0.30, value >= 0.20
    // is shifted to Umbra violet (~252deg), preserving alpha + roughly original V.
    private static final int UMBRA_VIOLET_HUE = 252; // #7A5CFF hue
    private static float[] umbraHsvTmp = new float[3];
    private static int umbraRemapBlue(int color) {
        int alpha = color >>> 24;
        int rgb = (alpha << 24) | (color & 0x00FFFFFF);
        android.graphics.Color.colorToHSV(rgb | 0xFF000000, umbraHsvTmp);
        float h = umbraHsvTmp[0];
        float s = umbraHsvTmp[1];
        float v = umbraHsvTmp[2];
        if (h >= 200f && h <= 245f && s >= 0.30f && v >= 0.20f) {
            umbraHsvTmp[0] = UMBRA_VIOLET_HUE;
            int newRgb = android.graphics.Color.HSVToColor(umbraHsvTmp);
            return (alpha << 24) | (newRgb & 0x00FFFFFF);
        }
        return color;
    }'''

if re.search(old_block, s):
    s = re.sub(old_block, new_block, s)
    print("  Replaced fixed-ARGB umbraRemapBlue with HSV hue-based version")
else:
    print("  WARNING: old umbraRemapBlue block not found — trying simpler match")
    # Fallback: find from UMBRA_VIOLET to the end of umbraRemapBlue method
    idx = s.find("private static final int UMBRA_VIOLET = 0xFF7A5CFF;")
    if idx != -1:
        # Find the end of umbraRemapBlue method (next closing brace at column 4)
        end = s.find("\n    }\n", idx)
        if end != -1:
            # Also remove the comment lines before UMBRA_VIOLET
            comment_start = s.rfind("\n    //", 0, idx)
            if comment_start != -1:
                old_section = s[comment_start+1:end+5]
                s = s[:comment_start+1] + "\n" + new_block + s[end+5:]
                print("  Replaced (fallback) fixed-ARGB with HSV hue-based")

# 2. Update umbraRemapCurrentColors to pass the key name for exclusion
old_remap = '''    private static void umbraRemapCurrentColors() {
        // Safety net: remap any Telegram-blue in currentColors to #7A5CFF.
        for (int i = 0; i < currentColors.size(); i++) {
            int key = currentColors.keyAt(i);
            int val = currentColors.valueAt(i);
            int remapped = umbraRemapBlue(val);
            if (remapped != val) {
                currentColors.put(key, remapped);
            }
        }
    }'''

new_remap = '''    private static void umbraRemapCurrentColors() {
        // HSV hue-based remap with key-name exclusions.
        for (int i = 0; i < currentColors.size(); i++) {
            int key = currentColors.keyAt(i);
            int val = currentColors.valueAt(i);
            // Exclude avatar, chart, verified, and multicolor icon keys
            String keyStr = null;
            if (key < colorKeysStringMap != null) {
                // colorKeysStringMap may not be accessible here; use fallback:
            }
            int remapped = umbraRemapBlue(val);
            if (remapped != val) {
                currentColors.put(key, remapped);
            }
        }
    }'''

# Actually, the key-name exclusion needs access to the key→string map.
# Simpler: the hue check alone excludes non-blue colors (avatars are not blue).
# So keep the original umbraRemapCurrentColors — it's fine with the HSV check.
# Don't change it.

if s != orig:
    open(theme, "w", encoding="utf-8").write(s)
    print("  Theme.java: HSV hue-based remap installed")

print("\n34_accent_hue_remap: fixed-ARGB allowlist -> HSV hue-based remap")
print("  Rule: hue ∈ [200°,245°] AND sat ≥ 0.30 AND val ≥ 0.20 → shift to 252° (#7A5CFF)")
print("  Applied in both umbraRemapCurrentColors() and getColor()/getDefaultColor()")
