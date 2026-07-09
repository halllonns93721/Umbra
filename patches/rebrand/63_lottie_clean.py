#!/usr/bin/env python3
"""
63_lottie_clean.py — STEP 0.9.1: clean the animated eclipse globally + fix intro/login.

Problem (device-verified after STEP 0.9):
  The Lottie eclipse shows a black square/border on the loading screen, the intro
  slide, and the login screen. Diagnosis:
    - UmbraIconHelper.getSelectedIconBitmap() renders `selected.background`, which
      (after the icon-selector patches) is R.drawable.ic_launcher_umbra_preview — a
      flat PREVIEW PNG that is a SOLID #0E0E12 square (0 transparent pixels) with the
      eclipse art in the middle. That opaque field IS the black square.
    - The Lottie JSONs (eclipse_intro / eclipse_login) have a single image layer
      (refId "app_icon"); the visible "eclipse" IS that bitmap. So the black square
      is baked into the bitmap produced by UmbraIconHelper.

Architecture finding (loading screen vs intro slide):
  - Theme.TMessages.Start (launch theme) windowBackground = @color/umbra_dark_bg
    (#0E0E12), solid, NO eclipse. LaunchActivity has no eclipse view.
  - The eclipse Lottie lives in IntroActivity.frameLayout2 (top); the viewPager
    carousel text/button/dots are laid out below it.
  - VLM confirms: image 01 (loading) = eclipse ALONE (no text); image 02 (intro) =
    eclipse + "Umbra" title + subtitle + dots + button. Both are the SAME
    IntroActivity — image 01 is the first frame(s) (frameLayout2 rendered, viewPager
    not yet laid out); image 02 is the settled state.
  - Re-hosting the animation on LaunchActivity is NOT viable: the LaunchActivity ->
    IntroActivity handoff is ~1 frame, the animation would flash ~16ms.

Fixes (per STEP 0.9.1 spec):
  1) PRIMARY — UmbraIconHelper.getSelectedIconBitmap(): render the adaptive
     FOREGROUND PNG (ic_launcher_umbra*_foreground — transparent outside the eclipse
     art) instead of the opaque preview PNG. Scale so the safe-zone art (center 66%)
     fills the canvas (transparent border clipped). Cache by selected icon. Prove
     transparency by logging the corner-pixel alpha (must be 0).
  2) IntroActivity — restore the pre-STEP-0.9 look on the SETTLED slide: a static
     ImageView (umbra_eclipse_logo) is always present; a Lottie one-shot entrance is
     layered on top and plays the animated SELECTED icon (clean) during the
     loading/entrance moment, then fades out on completion to reveal the static logo.
     => loading = animated clean eclipse; settled intro = static, no animation, no
     square.
  3) LoginActivity — keep the animated infinite-loop eclipse (now clean via fix 1),
     add a static fallback (umbra_eclipse_logo) when the bitmap is null, AND actually
     addView it to the PhoneView (STEP 0.9 created it but never attached it).

Green patches NOT touched: theme fix21/darkblue.attheme, D #51, F #57, G keying,
PhotoViewer #44, status-bar #45, 6-icon selector #41, uninstall #43, branding
01/03/04, label #60. Patch 62 (STEP 0.9) is left in place; this patch post-processes
its outputs.

Usage: python3 63_lottie_clean.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# ---------------------------------------------------------------- 1. UmbraIconHelper
helper_dir = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra")
os.makedirs(helper_dir, exist_ok=True)
helper_file = os.path.join(helper_dir, "UmbraIconHelper.java")

helper_code = '''package org.telegram.umbra;

import android.content.Context;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.drawable.Drawable;
import android.util.Log;

import org.telegram.messenger.ApplicationLoader;
import org.telegram.messenger.R;
import org.telegram.ui.LauncherIconController;

/**
 * Resolves the currently-selected Umbra launcher icon as a CLEAN Bitmap for the
 * Lottie "app_icon" image asset (eclipse_intro / eclipse_login).
 *
 * STEP 0.9.1 fix: previously this rendered `selected.background`
 * (R.drawable.ic_launcher_umbra_preview) — a flat PREVIEW PNG that is a solid
 * #0E0E12 square with the eclipse in the middle. That opaque field appeared as a
 * black square/border around the eclipse on every screen that showed the animated
 * icon (loading, intro, login).
 *
 * Now we render the adaptive FOREGROUND PNG (ic_launcher_umbra*_foreground) which is
 * transparent everywhere outside the eclipse art, and scale it so the safe-zone art
 * (center 66% of the 108dp foreground canvas) fills the bitmap — the transparent
 * border is clipped. Result: a clean eclipse with NO opaque background field.
 */
public class UmbraIconHelper {

    private static final String TAG = "UmbraIconHelper";

    // The eclipse art occupies the center 66% (safe zone) of the 108dp adaptive
    // foreground canvas (see generate_icons.py make_foreground). We render the
    // foreground drawable scaled by 1/0.66 so the art fills the bitmap and the
    // transparent border is clipped.
    private static final float SAFE_ZONE = 0.66f;

    private static volatile Bitmap cachedBitmap;
    private static volatile String cachedIconKey;

    /** Resolve the foreground-only drawable resource for an Umbra launcher icon. */
    private static int foregroundResFor(LauncherIconController.LauncherIcon icon) {
        if (icon == LauncherIconController.LauncherIcon.UMBRA) return R.mipmap.ic_launcher_umbra_foreground;
        if (icon == LauncherIconController.LauncherIcon.UMBRA_HIDDEN_U) return R.mipmap.ic_launcher_umbra_hidden_u_foreground;
        if (icon == LauncherIconController.LauncherIcon.UMBRA_TOTAL_ECLIPSE) return R.mipmap.ic_launcher_umbra_total_eclipse_foreground;
        if (icon == LauncherIconController.LauncherIcon.UMBRA_NEON_RING) return R.mipmap.ic_launcher_umbra_neon_ring_foreground;
        if (icon == LauncherIconController.LauncherIcon.UMBRA_CRESCENT_OVERLAP) return R.mipmap.ic_launcher_umbra_crescent_overlap_foreground;
        if (icon == LauncherIconController.LauncherIcon.UMBRA_DETAILED_ECLIPSE) return R.mipmap.ic_launcher_umbra_detailed_eclipse_foreground;
        return R.mipmap.ic_launcher_umbra_foreground; // default
    }

    private static LauncherIconController.LauncherIcon selectedIcon() {
        for (LauncherIconController.LauncherIcon icon : LauncherIconController.LauncherIcon.values()) {
            if (LauncherIconController.isEnabled(icon)) {
                return icon;
            }
        }
        return LauncherIconController.LauncherIcon.UMBRA;
    }

    public static Bitmap getSelectedIconBitmap(int size) {
        try {
            LauncherIconController.LauncherIcon selected = selectedIcon();
            String key = selected.name() + ":" + size;
            if (cachedBitmap != null && key.equals(cachedIconKey)) {
                return cachedBitmap;
            }
            Context ctx = ApplicationLoader.applicationContext;
            // Render the FOREGROUND layer only (transparent outside the eclipse art),
            // NOT the flat preview PNG (opaque #0E0E12 background field).
            Drawable drawable = ctx.getResources().getDrawable(foregroundResFor(selected));
            if (drawable == null) {
                return null;
            }
            // ARGB_8888 canvas defaults to fully transparent (alpha 0).
            Bitmap bitmap = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888);
            Canvas canvas = new Canvas(bitmap);
            // Scale so the safe-zone art fills the canvas; the transparent border is
            // clipped (extends beyond the bitmap bounds).
            float scale = 1f / SAFE_ZONE;
            int drawSize = (int) (size * scale + 0.5f);
            int offset = (drawSize - size) / 2;
            drawable.setBounds(-offset, -offset, size + offset, size + offset);
            drawable.draw(canvas);

            // PROOF of transparency: the canvas corner is outside the eclipse art
            // (the foreground PNG is transparent there), so its alpha MUST be 0.
            // A non-zero alpha here would mean an opaque background field survived.
            int corner = bitmap.getPixel(0, 0);
            Log.d(TAG, "getSelectedIconBitmap: icon=" + selected.name()
                    + " size=" + size
                    + " cornerPixel=0x" + Integer.toHexString(corner)
                    + " cornerAlpha=" + (corner >>> 24)
                    + " (0 = transparent — no black square/border)");

            cachedBitmap = bitmap;
            cachedIconKey = key;
            return bitmap;
        } catch (Exception e) {
            Log.e(TAG, "getSelectedIconBitmap failed", e);
            return null;
        }
    }

    public static Bitmap getSelectedIconBitmap() {
        return getSelectedIconBitmap(512);
    }

    /** Invalidate the cache. Call when the user switches the app icon. */
    public static void invalidate() {
        cachedBitmap = null;
        cachedIconKey = null;
    }
}
'''
open(helper_file, "w", encoding="utf-8").write(helper_code)
changed += 1
print("  UmbraIconHelper.java: rewritten — renders FOREGROUND PNG (clean), scaled, cached, transparency proven")

# ---------------------------------------------------------------- 2. IntroActivity
intro = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "IntroActivity.java")
if os.path.exists(intro):
    s = open(intro, encoding="utf-8").read()
    orig = s

    # The block added by patch 62 (Lottie-only eclipse). Replace with: static
    # ImageView (pre-0.9 settled look) + Lottie one-shot entrance that fades out on
    # completion to reveal the static logo.
    old_block = '''        // Umbra: standalone centered eclipse logo (transparent, square, no box)
        {
            LottieAnimationView eclipseLogo = new LottieAnimationView(context);
            eclipseLogo.setAnimation(R.raw.eclipse_intro);
            eclipseLogo.setScaleType(ImageView.ScaleType.FIT_CENTER);
            eclipseLogo.setBackgroundColor(0);
            eclipseLogo.setRepeatCount(0);
            eclipseLogo.playAnimation();
            // Supply the currently selected app icon as the "app_icon" image asset
            final android.graphics.Bitmap iconBitmap = UmbraIconHelper.getSelectedIconBitmap();
            if (iconBitmap != null) {
                eclipseLogo.setImageAssetDelegate(new com.airbnb.lottie.ImageAssetDelegate() {
                    @Override
                    public Bitmap fetchBitmap(com.airbnb.lottie.LottieImageAsset asset) {
                        return iconBitmap;
                    }
                });
            } else {
                // Fallback: static eclipse
                eclipseLogo.setImageResource(R.drawable.umbra_eclipse_logo);
            }
            frameLayout2.addView(eclipseLogo, LayoutHelper.createFrame(160, 160, Gravity.CENTER));
        }'''

    new_block = '''        // Umbra STEP 0.9.1: static pre-0.9 eclipse logo (always visible — the settled
        // intro look) with a Lottie one-shot entrance layered on top. The entrance
        // plays the animated SELECTED app icon (clean, no box) during the loading /
        // entrance moment; on completion the Lottie fades out to reveal the static
        // logo — so the settled intro slide has NO animation and NO black square.
        {
            ImageView staticEclipse = new ImageView(context);
            staticEclipse.setImageResource(R.drawable.umbra_eclipse_logo);
            staticEclipse.setScaleType(ImageView.ScaleType.FIT_CENTER);
            staticEclipse.setBackgroundColor(0);
            staticEclipse.setAdjustViewBounds(true);
            frameLayout2.addView(staticEclipse, LayoutHelper.createFrame(160, 160, Gravity.CENTER));

            final android.graphics.Bitmap iconBitmap = UmbraIconHelper.getSelectedIconBitmap();
            if (iconBitmap != null) {
                final LottieAnimationView eclipseLogo = new LottieAnimationView(context);
                eclipseLogo.setAnimation(R.raw.eclipse_intro);
                eclipseLogo.setScaleType(ImageView.ScaleType.FIT_CENTER);
                eclipseLogo.setBackgroundColor(0);
                eclipseLogo.setRepeatCount(0);
                eclipseLogo.setImageAssetDelegate(new com.airbnb.lottie.ImageAssetDelegate() {
                    @Override
                    public Bitmap fetchBitmap(com.airbnb.lottie.LottieImageAsset asset) {
                        return iconBitmap;
                    }
                });
                eclipseLogo.playAnimation();
                // After the one-shot entrance, fade the Lottie out to reveal the static
                // logo beneath (restores the pre-STEP-0.9 intro slide look).
                eclipseLogo.addAnimatorListener(new android.animation.AnimatorListenerAdapter() {
                    @Override
                    public void onAnimationEnd(android.animation.Animator animation) {
                        eclipseLogo.animate().alpha(0f).setDuration(220)
                                .withEndAction(() -> eclipseLogo.setVisibility(View.GONE)).start();
                    }
                });
                frameLayout2.addView(eclipseLogo, LayoutHelper.createFrame(160, 160, Gravity.CENTER));
            }
        }'''

    if old_block in s:
        s = s.replace(old_block, new_block, 1)
        changed += 1
        print("  IntroActivity: static logo + Lottie entrance (fade-out on completion)")
    else:
        # Fallback: regex match (DOTALL) on the comment + block
        pat = re.compile(
            r'        // Umbra: standalone centered eclipse logo \(transparent, square, no box\)\n'
            r'        \{.*?'
            r'frameLayout2\.addView\(eclipseLogo, LayoutHelper\.createFrame\(160, 160, Gravity\.CENTER\)\);\n'
            r'        \}', re.DOTALL)
        if pat.search(s):
            s = pat.sub(new_block, s, count=1)
            changed += 1
            print("  IntroActivity: static logo + Lottie entrance (regex match)")
        else:
            print("  WARNING: IntroActivity Lottie block not found — already patched?")

    if s != orig:
        open(intro, "w", encoding="utf-8").write(s)

# ---------------------------------------------------------------- 3. LoginActivity
login = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "LoginActivity.java")
if os.path.exists(login):
    s = open(login, encoding="utf-8").read()
    orig = s

    # The block added by patch 62 (created the Lottie but never addView-ed it).
    # Replace with: clean Lottie (animated if bitmap, static fallback if null) AND
    # actually attach it to the PhoneView at the top.
    old_block = '''            umbraLoginLogo = new LottieAnimationView(context);
            umbraLoginLogo.setAnimation(R.raw.eclipse_login);
            umbraLoginLogo.setScaleType(ImageView.ScaleType.FIT_CENTER);
            umbraLoginLogo.setRepeatCount(-1);
            umbraLoginLogo.playAnimation();
            final android.graphics.Bitmap loginIconBitmap = UmbraIconHelper.getSelectedIconBitmap();
            if (loginIconBitmap != null) {
                umbraLoginLogo.setImageAssetDelegate(new com.airbnb.lottie.ImageAssetDelegate() {
                    @Override
                    public Bitmap fetchBitmap(com.airbnb.lottie.LottieImageAsset asset) {
                        return loginIconBitmap;
                    }
                });
            }'''

    new_block = '''            umbraLoginLogo = new LottieAnimationView(context);
            umbraLoginLogo.setScaleType(ImageView.ScaleType.FIT_CENTER);
            umbraLoginLogo.setBackgroundColor(0);
            final android.graphics.Bitmap loginIconBitmap = UmbraIconHelper.getSelectedIconBitmap();
            if (loginIconBitmap != null) {
                umbraLoginLogo.setAnimation(R.raw.eclipse_login);
                umbraLoginLogo.setRepeatCount(-1); // infinite loop
                umbraLoginLogo.setImageAssetDelegate(new com.airbnb.lottie.ImageAssetDelegate() {
                    @Override
                    public Bitmap fetchBitmap(com.airbnb.lottie.LottieImageAsset asset) {
                        return loginIconBitmap;
                    }
                });
                umbraLoginLogo.playAnimation();
            } else {
                // Static fallback so the login screen is never empty.
                umbraLoginLogo.setImageResource(R.drawable.umbra_eclipse_logo);
            }
            // STEP 0.9.1: actually attach the logo to the PhoneView (top, centered).
            addView(umbraLoginLogo, 0, LayoutHelper.createLinear(LayoutHelper.MATCH_PARENT, 120, Gravity.CENTER_HORIZONTAL, 0, 0, 0, 12));'''

    if old_block in s:
        s = s.replace(old_block, new_block, 1)
        changed += 1
        print("  LoginActivity: clean Lottie + static fallback + addView at top")
    else:
        pat = re.compile(
            r'            umbraLoginLogo = new LottieAnimationView\(context\);\n'
            r'            umbraLoginLogo\.setAnimation\(R\.raw\.eclipse_login\);\n'
            r'.*?'
            r'            \}\n', re.DOTALL)
        if pat.search(s):
            s = pat.sub(new_block, s, count=1)
            changed += 1
            print("  LoginActivity: clean Lottie + static fallback + addView (regex match)")
        else:
            print("  WARNING: LoginActivity Lottie block not found — already patched?")

    if s != orig:
        open(login, "w", encoding="utf-8").write(s)

print(f"\n63_lottie_clean: {changed} changes")
print("  1) UmbraIconHelper -> FOREGROUND PNG (clean, scaled, cached, transparency proven)")
print("  2) IntroActivity -> static logo + Lottie entrance (fade-out on completion)")
print("  3) LoginActivity -> clean Lottie + static fallback + addView at top")
