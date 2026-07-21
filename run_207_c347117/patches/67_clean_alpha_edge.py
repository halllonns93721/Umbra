#!/usr/bin/env python3
"""
67_clean_alpha_edge.py — STEP 1.3: fix gray edge patches with clean anti-aliased alpha edge.

DEFECT: STEP 1.2 removed the black by recoloring every opaque near-black pixel (max(R,G,B)<=24)
to a FLAT #1E1C2C (340,933 px). This created flat gray patches with a ragged edge along the
sphere's TOP and LEFT rim — visible on close inspection. The flat recolor destroyed the
anti-aliased edge gradient.

FIX (apply to EVERY logo animation frame, all densities: umbra_eclipse_icon_*):
  1. Revert the flat #1E1C2C recolor of edge/rim pixels — rebuild from the original reference.
  2. Rebuild a clean anti-aliased edge via ALPHA, not color:
     - Geometry-based circular alpha mask: fully opaque inside (rad - feather), cosine feather to 0
       at (rad + feather). Smooth, monotonic, no ragged fringe, no flat band.
     - Feather band = ~3% of radius.
  3. Preserve the crescent glow (bright violet pixels, b > 100) at full alpha — not clipped/dimmed.
  4. Interior pure-black (max<=24) recolored to #1E1C2C (no pure black), but the rim edge is defined
     by ALPHA (smooth feather), NOT by flat color — so no flat gray patches at the rim.
  5. Natural gradient from the original render is preserved in the interior.

UNCHANGED: intro play-once (setRepeatCount 0), login loop (setRepeatCount -1), single-logo layout
(STEP 1.1), loading/splash logo, signing, Lottie JSONs (byte-identical), version/gradle, slide texts.

Usage: python3 67_clean_alpha_edge.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
# The PNGs are pre-regenerated locally (PIL) and committed to patches/rebrand/icons/. They ship via
# 03_install_icons.py. This patch is a documentation marker.
print("  67_clean_alpha_edge: documentation marker")
print("  30 PNGs regenerated: smooth alpha feather at sphere boundary (no flat rim patches).")
print("  - Reverted flat #1E1C2C rim recolor; edge defined by alpha (cosine feather).")
print("  - Interior pure-black recolored to #1E1C2C; natural gradient preserved.")
print("  - Crescent glow preserved at full alpha.")
print("  - Lottie JSONs unchanged; intro/login repeatCount unchanged.")
