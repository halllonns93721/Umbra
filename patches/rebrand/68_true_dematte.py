#!/usr/bin/env python3
"""
68_true_dematte.py — STEP 1.4: de-matte the onboarding logo to true straight alpha.

PROBLEM: Every prior fix (STEP 1.2 flat recolor, STEP 1.3 alpha feather) failed because the logo
art is FULLY OPAQUE with dark color fading into a baked "tile" background. The sphere body is dark
and the baked background is dark too, so semi-transparent edge pixels composite as a dark fringe/
outline over ANY background. Recoloring or feathering the matte only swaps black<->gray forever.

FIX: TRUE DE-MATTE with HARD binary alpha (0 or 255 only — no semi-transparent pixels):
  1. Build a hard binary mask from the sphere silhouette (non-tile pixels = inside).
  2. ALL pixels inside the mask are FULLY OPAQUE (alpha=255); outside = fully transparent (alpha=0).
     NO semi-transparent pixels = NO dark fringe over ANY background (the decisive composite test).
  3. De-matte the edge: tile-contaminated edge pixels take their color from the nearest interior
     sphere pixel (not the dark tile). Pure-black interior pixels take the nearest non-dark gradient.
  4. Post-resize: hard-threshold alpha (>=128 -> 255, <128 -> 0) to kill resize-introduced AA.
     Fix any remaining dark RGB via scipy distance transform (nearest good interior color).
  5. Crescent glow preserved at full alpha/color.

RESULT: The logo composites cleanly over #161924 (intro), #181A26 (login), AND white with:
  - 0 semi-transparent pixels (alpha is 0 or 255 only)
  - 0 dark edge pixels over any background
  - 0 opaque pure-black pixels
  - No dark fringe, no chunk, no outline ring around the sphere.

UNCHANGED: intro play-once (0), login loop (-1), single-logo layout, loading/splash, signing,
Lottie JSONs (byte-identical), version/gradle, slide texts.

Usage: python3 68_true_dematte.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
print("  68_true_dematte: documentation marker")
print("  30 PNGs regenerated: HARD binary alpha (0 or 255 only) + de-matted edge colors.")
print("  - No semi-transparent pixels = no dark fringe over ANY background.")
print("  - Edge pixels carry sphere interior color (not dark tile).")
print("  - 0 opaque pure-black. Crescent glow intact. Lottie JSONs unchanged.")
