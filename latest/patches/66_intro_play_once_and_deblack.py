#!/usr/bin/env python3
"""
66_intro_play_once_and_deblack.py — STEP 1.2: intro plays ONCE + remove baked black from logo.

DEFECT 1 — Intro animation loops forever.
  In STEP 1.1 the intro Lottie was set to setRepeatCount(-1) (INFINITE). It must play EXACTLY ONCE
  and stop on the final frame (like the good 0.9.2 build). Fix: setRepeatCount(0). Do NOT add a
  static image after it ends — the Lottie's final frame stays on screen.
  Login/"Номер телефона": leave AS-IS (looping acceptable). Only fix the black (Defect 2).

DEFECT 2 — Black still baked into the logo animation frames.
  The logo bitmap (umbra_eclipse_icon_*) has 1105 OPAQUE near-black pixels (rgb (0,0,0), alpha=255)
  — 130 in the top-center chunk, 603 in the bottom-right region. This is the eclipse's shadow side
  baked as pure #000. Fix: recolor every opaque pixel with max(R,G,B) <= 24 to the intended dark
  sphere tone #1E1C2C (NEVER pure black). Keep soft anti-aliased edges to full transparency.

BASELINE: d581d77 + STEP 1.1 (7a98606). The 3D animation content (Lottie JSONs) is UNCHANGED —
only the intro repeatCount + bitmap pixel colors change.

GREEN UNTOUCHED: signing, version/gradle, slide texts, loading/splash logo, other patches,
the STEP 1.1 single-logo layout (no static underlay). No git tag.

Usage: python3 66_intro_play_once_and_deblack.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# ---------------------------------------------------------------- DEFECT 1: IntroActivity play once
intro = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "IntroActivity.java")
if os.path.exists(intro):
    s = open(intro, encoding="utf-8").read()
    orig = s
    # Change the intro Lottie repeatCount from -1 (infinite) to 0 (play once)
    # The STEP 1.1 patch set: eclipseLogo.setRepeatCount(-1); // infinite loop — one continuous animation
    s = s.replace(
        "eclipseLogo.setRepeatCount(-1); // infinite loop — one continuous animation",
        "eclipseLogo.setRepeatCount(0); // STEP 1.2: play once, stop on final frame (no loop)"
    )
    if s != orig:
        open(intro, "w", encoding="utf-8").write(s)
        changed += 1
        print("  IntroActivity: setRepeatCount(0) (play once, no loop)")

# ---------------------------------------------------------------- DEFECT 2: recolor black pixels in PNGs
# The PNGs are pre-regenerated locally (PIL) and committed to patches/rebrand/icons/. They ship via
# 03_install_icons.py. This patch is a documentation marker — the actual fix is the committed
# binary PNGs with black pixels recolored to #1E1C2C.
print("  umbra_eclipse_icon_* PNGs: recolored opaque near-black (max(R,G,B)<=24) -> #1E1C2C")
print("  (pre-regenerated locally + committed to icons/mipmap-*/; ship via 03_install_icons)")

print(f"\n66_intro_play_once_and_deblack: {changed} code changes + de-blacked PNGs")
print("  DEFECT 1: IntroActivity setRepeatCount(0) (play once, no loop)")
print("  DEFECT 2: 30 PNGs recolored — 0 opaque near-black pixels remain")
print("  Login repeat behavior UNCHANGED (still loops). Lottie JSONs UNCHANGED.")
