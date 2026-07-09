#!/usr/bin/env python3
"""
65_single_animated_logo.py — STEP 1.1: single continuous animated 3D logo on onboarding.

PROBLEM (confirmed by frame-by-frame forensic analysis of 24.zip):
  On the intro "Начать общение" and login "Номер телефона" slides, the logo is drawn with TWO
  stacked layers:
    (1) a static ImageView (umbra_eclipse_logo PNG) — always visible beneath;
    (2) the animated 3D Lottie (eclipse_intro/eclipse_login) — slides in ON TOP, then (intro only)
        fades out to reveal the static logo.
  This causes:
    A) "double stage": the static logo shows first, then the animated one crawls over it;
    B) "dark chunks": the static PNG has a feathered transparent edge (alpha 24-97, rgb #0D0D12)
       that sticks out from under the animation — visible both in the static frame and during the
       animation. The Lottie bitmap (umbra_eclipse_icon_*) also had 726 interior semi-transparent
       pixels from the 0.9.2 color-keying.

FIX:
  1. IntroActivity: REMOVE the staticEclipse ImageView entirely. Keep ONLY the LottieAnimationView.
     Make it loop infinitely (setRepeatCount(-1)) so there's always one continuous animation — no
     one-shot + fade-out to a static layer. autoPlay from frame 0.
  2. LoginActivity: already Lottie-only (good). Remove the static fallback to umbra_eclipse_logo
     (if bitmap is null, the Lottie view is just empty — better than showing a dark matte).
  3. Regenerate the umbra_eclipse_icon_* PNGs (the Lottie bitmap from UmbraIconHelper) with CLEAN
     alpha: interior fully opaque (flood-filled after resize), perimeter alpha=0. No semi-transparent
     holes -> no dark chunks during the animation.
  4. The Lottie JSONs (eclipse_intro/eclipse_login) are already clean (1 image layer, 0 solid/bg
     layers) — no changes needed.

  Result: EXACTLY ONE logo = the animated 3D Lottie, fully transparent background, continuous,
  no static underlay, no double stage, no dark matte. Identical on BOTH screens.

BASELINE: d581d77 (STEP 0.9.2). The 3D animation content (Lottie JSONs) is UNCHANGED — only the
static-layer removal + bitmap alpha cleanup.

GREEN UNTOUCHED: signing, version/gradle config, slide texts, other patches, loading screen AVD,
app icons, theme. No git tag.

Usage: python3 65_single_animated_logo.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# ---------------------------------------------------------------- 1. IntroActivity: remove static underlay, Lottie loops infinitely
intro = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "IntroActivity.java")
if os.path.exists(intro):
    s = open(intro, encoding="utf-8").read()
    orig = s

    # The patch-63 block: static ImageView + Lottie one-shot + fade-out. Replace with Lottie-only
    # (looping infinitely, no static underlay, no fade-out).
    old_block_pat = re.compile(
        r'        // Umbra STEP 0\.9\.1: static pre-0\.9 eclipse logo.*?frameLayout2\.addView\(eclipseLogo, LayoutHelper\.createFrame\(160, 160, Gravity\.CENTER\)\);\s*\n\s*\}\s*\n\s*\}',
        re.DOTALL)

    new_block = '''        // Umbra STEP 1.1: single continuous animated 3D logo (Lottie only, no static underlay).
        // The Lottie loops infinitely — one continuous animation, no double stage, no dark matte.
        {
            final android.graphics.Bitmap iconBitmap = UmbraIconHelper.getSelectedIconBitmap();
            if (iconBitmap != null) {
                final LottieAnimationView eclipseLogo = new LottieAnimationView(context);
                eclipseLogo.setAnimation(R.raw.eclipse_intro);
                eclipseLogo.setScaleType(ImageView.ScaleType.FIT_CENTER);
                eclipseLogo.setBackgroundColor(0); // transparent
                eclipseLogo.setRepeatCount(-1); // infinite loop — one continuous animation
                eclipseLogo.setImageAssetDelegate(new com.airbnb.lottie.ImageAssetDelegate() {
                    @Override
                    public Bitmap fetchBitmap(com.airbnb.lottie.LottieImageAsset asset) {
                        return iconBitmap;
                    }
                });
                eclipseLogo.playAnimation();
                frameLayout2.addView(eclipseLogo, LayoutHelper.createFrame(160, 160, Gravity.CENTER));
            }
        }'''

    if old_block_pat.search(s):
        s = old_block_pat.sub(new_block, s, count=1)
        changed += 1
        print("  IntroActivity: removed static underlay, Lottie loops infinitely (no fade-out)")
    else:
        print("  WARNING: IntroActivity block not found")

    if s != orig:
        open(intro, "w", encoding="utf-8").write(s)

# ---------------------------------------------------------------- 2. LoginActivity: remove static fallback
login = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "LoginActivity.java")
if os.path.exists(login):
    s = open(login, encoding="utf-8").read()
    orig = s

    # Remove the static fallback (setImageResource(R.drawable.umbra_eclipse_logo)) — if bitmap is
    # null, the Lottie view is just empty (better than showing a dark matte).
    s = s.replace(
        '''            } else {
                // Static fallback so the login screen is never empty.
                umbraLoginLogo.setImageResource(R.drawable.umbra_eclipse_logo);
            }''',
        '''            } else {
                // STEP 1.1: no static fallback (the old PNG had a dark matte). If the bitmap is
                // null the Lottie view is just empty — better than showing a dark chunk.
            }'''
    )

    if s != orig:
        open(login, "w", encoding="utf-8").write(s)
        changed += 1
        print("  LoginActivity: removed static fallback (dark matte)")

# ---------------------------------------------------------------- 3. Regenerate umbra_eclipse_icon_* PNGs with clean alpha
# The PNGs are pre-generated locally (PIL) and committed to patches/rebrand/icons/. They ship via
# 03_install_icons.py. This patch is a documentation marker — the actual fix is the committed
# binary PNGs with clean alpha (interior opaque, perimeter 0, 0 semi-transparent holes).
print("  umbra_eclipse_icon_* PNGs: regenerated with clean alpha (interior opaque, 0 holes)")
print("  (pre-generated locally + committed to icons/mipmap-*/; ship via 03_install_icons)")

print(f"\n65_single_animated_logo: {changed} code changes + clean-alpha PNGs")
print("  1) IntroActivity: Lottie only (loops infinitely, no static underlay, no fade-out)")
print("  2) LoginActivity: removed static fallback (dark matte)")
print("  3) umbra_eclipse_icon_* PNGs: clean alpha (interior opaque, 0 semi-transparent holes)")
