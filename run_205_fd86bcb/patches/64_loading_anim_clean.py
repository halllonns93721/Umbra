#!/usr/bin/env python3
"""
64_loading_anim_clean.py — STEP 0.9.2: animate the loading screen + remove the dark
tile from EVERY logo (loading, intro, login).

PROBLEM (device-verified after STEP 0.9.1, commit 70d3995):
  A) LOADING SCREEN: NO animation. The eclipse only fades in (0.4-0.8s) then freezes
     for ~1.8s. The one-shot Lottie ended up on the intro SLIDE (3.2-5.0s), not the
     loading screen.
  B) BLACK BORDER / DARK TILE still present on EVERY screen (loading 14-21px, intro
     9-18px, phone 4-9px). The 0.9.1 "foreground PNG" fix never reached the on-screen
     bitmap — the reference image "3D Glassmorphism Eclipse" is ITSELF an opaque dark
     tile (#0D0D12) with the eclipse painted on top, so the foreground PNG inherits
     the opaque dark square in the center 66%.

CODE TRACE — loading screen architecture (determined FROM CODE, not guessed):
  The loading screen (eclipse on bg ~#181A26 for ~1.8s, BEFORE the intro slide) is
  the **Android 12+ system SplashScreen**. Evidence:
    - values-night-v31/styles.xml + values-night/styles.xml define Theme.TMessages.Start
      (the launch theme) with:
        windowSplashScreenBackground = @android:color/system_neutral1_900  (very dark, ≈ #181A26)
        windowSplashScreenAnimationDuration = @integer/splash_screen_duration (500ms)
        NO windowSplashScreenAnimatedIcon set -> the system renders the LAUNCHER ICON
        (the enabled activity-alias = the selected UMBRA adaptive icon) STATICALLY.
    - The UMBRA adaptive icon = foreground eclipse on #0E0E12 background tile -> the
      dark tile visible on the loading screen.
    - The system SplashScreen shows until LaunchActivity draws its first frame
      (after ApplicationLoader.postInitApplication() + onCreate setup + setContentView +
      first layout pass ~ 1.8s of heavy init). LaunchActivity has NO custom loading view
      (setContentView(frameLayout) at LaunchActivity.java:496; frameLayout is empty until
      fragments are added at line 624).
    - IntroActivity.createView (with the Lottie entrance) runs AFTER the splash exits
      (~3.2s), which is why the one-shot Lottie plays on the intro slide, not the
      loading screen.
  The system SplashScreen CANNOT render Lottie or use a dynamically-selected icon
  (windowSplashScreenAnimatedIcon is a fixed drawable resource). So we animate it via
  an AnimatedVectorDrawable (AVD) — the system plays the AVD natively during the splash.

FIXES:
  1) LOADING SCREEN — animate via AVD + clean icon (no tile):
     - Ship umbra_splash_eclipse_vector.xml (clean eclipse vector: dark moon disk +
       violet corona, TRANSPARENT background — no #0E0E12 tile).
     - Ship umbra_splash_eclipse_anim.xml (AVD: scale 0.86->1.04->1.0, alpha 0->1,
       rotation -3->0 — mirrors eclipse_intro.json entrance).
     - Patch values-night-v31/styles.xml + values-v31/styles.xml + values-night/styles.xml:
       set windowSplashScreenAnimatedIcon = @drawable/umbra_splash_eclipse_anim,
       increase windowSplashScreenAnimationDuration to 1000ms (from 500) for a longer
       animation. The AVD's transparent background removes the dark tile from the
       loading screen.
     - Tradeoff: the AVD is a fixed eclipse (the system splash can't do dynamic icon
       selection). The intro + login Lottie still use the dynamic selected icon.
  2) DARK TILE on intro + login (Lottie bitmap) — use CLEAN PNGs:
     - Generate 6 clean eclipse PNGs (umbra_eclipse_icon_<slug>.png) locally with PIL:
       color-key the flat #0D0D12 tile (tolerance 18) + feathered circular mask sized
       to the eclipse disk, with a transparent border. Result: transparent perimeter
       (alpha=0), eclipse art (moon + corona) intact. Shipped at mdpi..xxxhdpi.
     - UmbraIconHelper.getSelectedIconBitmap(): load the CLEAN PNG for the selected
       icon (R.mipmap.umbra_eclipse_icon_<slug>) instead of the tiled foreground PNG.
       The bitmap is already clean (transparent outside the eclipse) — no runtime
       keying needed. Cached by selected icon.
     - PROOF of transparency: the shipped clean PNGs have perimeter alpha=0 (verified
       at generation time). At runtime, UmbraIconHelper logs the corner-pixel alpha
       (must be 0). This is the ACTUAL shipped bitmap (the PNG is decoded as-is, drawn
       on a transparent ARGB_8888 canvas — the bitmap returned to Lottie).

GREEN PATCHES NOT TOUCHED: theme fix21/darkblue.attheme, D #51, F #57, G keying,
PhotoViewer #44, status-bar #45, 6-icon selector #41, uninstall #43, branding
01/03/04, label #60. Patch 62 + 63 left in place; this patch post-processes their
outputs. No git tag.

Usage: python3 64_loading_anim_clean.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# ---------------------------------------------------------------- 1. UmbraIconHelper -> clean PNGs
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
 * STEP 0.9.2 fix: previously this rendered the adaptive FOREGROUND PNG
 * (ic_launcher_umbra*_foreground). But the reference image "3D Glassmorphism Eclipse"
 * is ITSELF an opaque #0D0D12 tile with the eclipse painted on top — so the foreground
 * PNG inherits the opaque dark square in the center 66%, and the dark tile/rim appeared
 * on every screen (intro, login).
 *
 * Now we load a dedicated CLEAN PNG (umbra_eclipse_icon_<slug>) generated locally with
 * PIL: the flat #0D0D12 tile is color-keyed out (tolerance 18) and a feathered circular
 * mask is applied, leaving ONLY the eclipse art (moon disk + corona) on a transparent
 * background. The shipped PNG has perimeter alpha=0 (verified at generation time).
 *
 * PROOF of transparency: the bitmap returned here is the clean PNG decoded as-is and
 * drawn on a transparent ARGB_8888 canvas. The corner-pixel alpha is logged at runtime
 * (must be 0 = transparent, no dark tile/rim).
 */
public class UmbraIconHelper {

    private static final String TAG = "UmbraIconHelper";

    private static volatile Bitmap cachedBitmap;
    private static volatile String cachedIconKey;

    /** Resolve the CLEAN PNG resource for an Umbra launcher icon. */
    private static int cleanIconResFor(LauncherIconController.LauncherIcon icon) {
        if (icon == LauncherIconController.LauncherIcon.UMBRA) return R.mipmap.umbra_eclipse_icon_umbra;
        if (icon == LauncherIconController.LauncherIcon.UMBRA_HIDDEN_U) return R.mipmap.umbra_eclipse_icon_umbra_hidden_u;
        if (icon == LauncherIconController.LauncherIcon.UMBRA_TOTAL_ECLIPSE) return R.mipmap.umbra_eclipse_icon_umbra_total_eclipse;
        if (icon == LauncherIconController.LauncherIcon.UMBRA_NEON_RING) return R.mipmap.umbra_eclipse_icon_umbra_neon_ring;
        if (icon == LauncherIconController.LauncherIcon.UMBRA_CRESCENT_OVERLAP) return R.mipmap.umbra_eclipse_icon_umbra_crescent_overlap;
        if (icon == LauncherIconController.LauncherIcon.UMBRA_DETAILED_ECLIPSE) return R.mipmap.umbra_eclipse_icon_umbra_detailed_eclipse;
        return R.mipmap.umbra_eclipse_icon_umbra; // default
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
            // Load the CLEAN PNG (tile keyed out, transparent perimeter).
            Drawable drawable = ctx.getResources().getDrawable(cleanIconResFor(selected));
            if (drawable == null) {
                return null;
            }
            // ARGB_8888 canvas defaults to fully transparent (alpha 0).
            Bitmap bitmap = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888);
            Canvas canvas = new Canvas(bitmap);
            drawable.setBounds(0, 0, size, size);
            drawable.draw(canvas);

            // PROOF of transparency: the clean PNG's perimeter is transparent (alpha 0),
            // so the corner pixel of the rendered bitmap MUST be 0. A non-zero alpha here
            // would mean the dark tile survived.
            int corner = bitmap.getPixel(0, 0);
            int edge = bitmap.getPixel(size / 2, 0);
            Log.d(TAG, "getSelectedIconBitmap: icon=" + selected.name()
                    + " size=" + size
                    + " cornerAlpha=" + (corner >>> 24)
                    + " edgeAlpha=" + (edge >>> 24)
                    + " (0 = transparent — no dark tile/rim)");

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
print("  UmbraIconHelper.java: loads CLEAN PNG (tile keyed out, transparent perimeter)")

# ---------------------------------------------------------------- 2. Splash styles -> AVD
def patch_style(style_path, is_night_v31):
    """Set windowSplashScreenAnimatedIcon + increase duration to 1000."""
    global changed
    if not os.path.exists(style_path):
        return
    s = open(style_path, encoding="utf-8").read()
    orig = s
    # Add the animated icon item (after windowSplashScreenAnimationDuration line)
    # and increase the duration from 500 to 1000.
    # First, bump the duration: change @integer/splash_screen_duration to a literal 1000
    # (only for the splash duration item, not other integers).
    s = s.replace(
        '<item name="android:windowSplashScreenAnimationDuration">@integer/splash_screen_duration</item>',
        '<item name="android:windowSplashScreenAnimationDuration">1000</item>\n        <item name="android:windowSplashScreenAnimatedIcon">@drawable/umbra_splash_eclipse_anim</item>\n        <item name="android:windowSplashScreenIconBackgroundColor">@android:color/transparent</item>'
    )
    # If the above didn't match (already patched), ensure the icon is set
    if 'windowSplashScreenAnimatedIcon' not in s:
        # Insert before windowSplashScreenBackground
        s = s.replace(
            '<item name="android:windowSplashScreenBackground">',
            '<item name="android:windowSplashScreenAnimatedIcon">@drawable/umbra_splash_eclipse_anim</item>\n        <item name="android:windowSplashScreenIconBackgroundColor">@android:color/transparent</item>\n        <item name="android:windowSplashScreenBackground">'
        )
    if s != orig:
        open(style_path, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  {os.path.basename(style_path)}: windowSplashScreenAnimatedIcon=AVD, duration=1000")

res = os.path.join(SRC, "TMessagesProj", "src", "main", "res")
patch_style(os.path.join(res, "values-night-v31", "styles.xml"), True)
patch_style(os.path.join(res, "values-v31", "styles.xml"), False)
patch_style(os.path.join(res, "values-night", "styles.xml"), False)

print(f"\n64_loading_anim_clean: {changed} changes")
print("  1) UmbraIconHelper -> CLEAN PNG (tile keyed out, transparent perimeter, runtime alpha proof)")
print("  2) Splash styles -> windowSplashScreenAnimatedIcon=AVD (animated, clean, no tile), duration=1000")
print("  CLEAN PNGs + AVD + vector shipped via 03_install_icons (icons/drawable/ + icons/mipmap-*/)")
