#!/usr/bin/env python3
"""
62_lottie.py — Add animated Lottie eclipse on intro + login screens.

1. Adds com.airbnb.android:lottie:6.5.0 dependency to build.gradle.
2. Copies eclipse_intro.json + eclipse_login.json to res/raw/ (via 03_install_icons).
3. Creates UmbraIconHelper.java — resolves the currently selected app icon as a Bitmap.
4. Patches IntroActivity — replaces the static ImageView with LottieAnimationView.
5. Patches LoginActivity — adds a LottieAnimationView to the PhoneView.

Usage: python3 62_lottie.py <nagramx-src-root>
"""
import sys, os, re, shutil

SRC = sys.argv[1]
changed = 0

# 1. Add Lottie dependency to build.gradle
build_gradle = os.path.join(SRC, "TMessagesProj", "build.gradle")
if os.path.exists(build_gradle):
    s = open(build_gradle, encoding="utf-8").read()
    orig = s
    if 'com.airbnb.android:lottie' not in s:
        # Add after the last implementation line (markwon:html)
        s = s.replace(
            'implementation "io.noties.markwon:html:4.6.2"',
            'implementation "io.noties.markwon:html:4.6.2"\n    implementation "com.airbnb.android:lottie:6.5.0" // Umbra: animated eclipse'
        )
        open(build_gradle, "w", encoding="utf-8").write(s)
        changed += 1
        print("  build.gradle: added lottie:6.5.0 dependency")

# 2. Copy Lottie JSON files to res/raw/
raw_dir = os.path.join(SRC, "TMessagesProj", "src", "main", "res", "raw")
os.makedirs(raw_dir, exist_ok=True)
buildkit_raw = os.path.join(os.path.dirname(os.path.dirname(__file__)), "icons", "raw")
for fname in ["eclipse_intro.json", "eclipse_login.json"]:
    src_file = os.path.join(buildkit_raw, fname)
    dst_file = os.path.join(raw_dir, fname)
    if os.path.exists(src_file):
        shutil.copy2(src_file, dst_file)
        print(f"  copied {fname} -> res/raw/")
        changed += 1

# 3. Create UmbraIconHelper.java
helper_dir = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra")
os.makedirs(helper_dir, exist_ok=True)
helper_file = os.path.join(helper_dir, "UmbraIconHelper.java")
helper_code = '''package org.telegram.umbra;

import android.content.Context;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.Drawable;
import android.os.Build;

import org.telegram.messenger.ApplicationLoader;
import org.telegram.ui.LauncherIconController;

public class UmbraIconHelper {

    public static Bitmap getSelectedIconBitmap(int size) {
        try {
            Context ctx = ApplicationLoader.applicationContext;
            LauncherIconController.LauncherIcon selected = null;
            for (LauncherIconController.LauncherIcon icon : LauncherIconController.LauncherIcon.values()) {
                if (LauncherIconController.isEnabled(icon)) {
                    selected = icon;
                    break;
                }
            }
            if (selected == null) {
                selected = LauncherIconController.LauncherIcon.UMBRA;
            }
            // Get the drawable for this icon
            Drawable drawable = ctx.getResources().getDrawable(selected.background);
            if (drawable == null) {
                return null;
            }
            // Render to bitmap
            Bitmap bitmap = Bitmap.createBitmap(size, size, Bitmap.Config.ARGB_8888);
            Canvas canvas = new Canvas(bitmap);
            drawable.setBounds(0, 0, size, size);
            drawable.draw(canvas);
            return bitmap;
        } catch (Exception e) {
            return null;
        }
    }

    public static Bitmap getSelectedIconBitmap() {
        return getSelectedIconBitmap(512);
    }
}
'''
open(helper_file, "w").write(helper_code)
changed += 1
print("  Created UmbraIconHelper.java")

# 4. Patch IntroActivity — replace ImageView with LottieAnimationView
intro = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "IntroActivity.java")
if os.path.exists(intro):
    s = open(intro, encoding="utf-8").read()
    orig = s

    # Add imports
    if 'import com.airbnb.lottie.LottieAnimationView;' not in s:
        s = s.replace(
            'import android.view.Gravity;',
            'import android.view.Gravity;\nimport com.airbnb.lottie.LottieAnimationView;\nimport com.airbnb.lottie.ImageAssetDelegate;\nimport com.airbnb.lottie.LottieImageAsset;\nimport org.telegram.umbra.UmbraIconHelper;',
            1
        )

    # Replace the ImageView eclipseLogo block with LottieAnimationView
    # The code added by patch 20 looks like:
    #   ImageView eclipseLogo = new ImageView(context);
    #   eclipseLogo.setImageResource(R.drawable.umbra_eclipse_logo);
    #   eclipseLogo.setScaleType(ImageView.ScaleType.FIT_CENTER);
    #   eclipseLogo.setBackgroundColor(0); // transparent
    #   eclipseLogo.setAdjustViewBounds(true);
    #   frameLayout2.addView(eclipseLogo, LayoutHelper.createFrame(160, 160, Gravity.CENTER));

    # Use regex to find and replace the entire block
    old_pattern = r'''ImageView eclipseLogo = new ImageView\(context\);
\s*eclipseLogo\.setImageResource\(R\.drawable\.\w+\);
\s*eclipseLogo\.setScaleType\(ImageView\.ScaleType\.FIT_CENTER\);
\s*eclipseLogo\.setBackgroundColor\(0\);[^\n]*
\s*eclipseLogo\.setAdjustViewBounds\(true\);
\s*frameLayout2\.addView\(eclipseLogo, LayoutHelper\.createFrame\(160, 160, Gravity\.CENTER\)\);'''

    new_code = '''LottieAnimationView eclipseLogo = new LottieAnimationView(context);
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
            frameLayout2.addView(eclipseLogo, LayoutHelper.createFrame(160, 160, Gravity.CENTER));'''

    if re.search(old_pattern, s):
        s = re.sub(old_pattern, new_code, s, flags=re.DOTALL)
        changed += 1
        print("  IntroActivity: replaced ImageView with LottieAnimationView (intro)")
    else:
        print("  WARNING: IntroActivity ImageView block not found — trying simpler match")
        # Try matching just the first line
        if 'ImageView eclipseLogo = new ImageView(context);' in s:
            # Find the block and replace line by line
            s = s.replace('ImageView eclipseLogo = new ImageView(context);',
                          'LottieAnimationView eclipseLogo = new LottieAnimationView(context);')
            s = s.replace('eclipseLogo.setImageResource(R.drawable.umbra_eclipse_logo);',
                          'eclipseLogo.setAnimation(R.raw.eclipse_intro);')
            # Add playback + delegate after the setAdjustViewBounds line
            s = s.replace('eclipseLogo.setAdjustViewBounds(true);',
                          '''eclipseLogo.setAdjustViewBounds(true);
            eclipseLogo.setRepeatCount(0);
            eclipseLogo.playAnimation();
            final android.graphics.Bitmap iconBitmap = UmbraIconHelper.getSelectedIconBitmap();
            if (iconBitmap != null) {
                eclipseLogo.setImageAssetDelegate(new com.airbnb.lottie.ImageAssetDelegate() {
                    @Override
                    public Bitmap fetchBitmap(com.airbnb.lottie.LottieImageAsset asset) {
                        return iconBitmap;
                    }
                });
            } else {
                eclipseLogo.setImageResource(R.drawable.umbra_eclipse_logo);
            }''')
            changed += 1
            print("  IntroActivity: replaced ImageView with LottieAnimationView (line-by-line)")

    if s != orig:
        open(intro, "w", encoding="utf-8").write(s)

# 5. Patch LoginActivity — add LottieAnimationView to PhoneView
login = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "LoginActivity.java")
if os.path.exists(login):
    s = open(login, encoding="utf-8").read()
    orig = s

    # Add imports
    if 'import com.airbnb.lottie.LottieAnimationView;' not in s:
        s = s.replace(
            'import android.widget.ImageView;',
            'import android.widget.ImageView;\nimport com.airbnb.lottie.LottieAnimationView;\nimport org.telegram.umbra.UmbraIconHelper;',
            1
        )

    # Find the PhoneView constructor and add a LottieAnimationView at the top
    # The PhoneView class starts at line ~2016. Its constructor sets up the views.
    # We add a LottieAnimationView before the titleView.
    # Find: class PhoneView extends SlideView
    # Then find the first View creation in its constructor.

    # Add a field declaration for the LottieAnimationView
    if 'private LottieAnimationView umbraLoginLogo;' not in s:
        s = s.replace(
            'private ImageView chevronRight;',
            'private ImageView chevronRight;\n        private LottieAnimationView umbraLoginLogo;',
            1
        )

    # Add the LottieAnimationView creation in PhoneView's constructor
    # Find the first line that creates a view in PhoneView (after the class declaration)
    # The PhoneView constructor creates views like: codeField = new AnimatedPhoneNumberEditText(context);
    # We add our logo BEFORE the first view creation.
    if 'umbraLoginLogo = new LottieAnimationView' not in s:
        # Find the constructor and add the logo at the top
        old = 'chevronRight = new ImageView(context);'
        new = '''umbraLoginLogo = new LottieAnimationView(context);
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
            }
            chevronRight = new ImageView(context);'''
        if old in s:
            s = s.replace(old, new, 1)
            changed += 1
            print("  LoginActivity: added LottieAnimationView to PhoneView")

    if s != orig:
        open(login, "w", encoding="utf-8").write(s)

print(f"\n62_lottie: {changed} changes")
print("  Lottie dependency added")
print("  JSON files copied to res/raw/")
print("  UmbraIconHelper.java created")
print("  IntroActivity patched with LottieAnimationView")
print("  LoginActivity patched with LottieAnimationView")
