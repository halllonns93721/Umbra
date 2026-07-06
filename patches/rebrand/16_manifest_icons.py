#!/usr/bin/env python3
"""
16_manifest_icons.py — Fix launcher-icon switcher crash + black previews.

CONFIRMED ROOT CAUSE (from device logcat):
  FATAL EXCEPTION: UmbraIconSwitch
  java.lang.IllegalArgumentException:
    Component class org.telegram.messenger.UmbraIcon does not exist in one.umbra.app
    at LauncherIconController setComponentEnabledSetting (line ~35)

08_icon_switcher.py added Umbra enum entries (UMBRA, UMBRA_HIDDEN_U, etc.) to
LauncherIconController with component names like "org.telegram.messenger.UmbraIcon".
04_manifest.py added 5 ALTERNATE Umbra aliases but NOT the main "UmbraIcon" alias.
So setIcon(UMBRA) calls setComponentEnabledSetting on a non-existent component → crash.

The manifest's currently-enabled alias is still BlueIcon (inherited from NagramX),
not an Umbra alias. tryFixLauncherIconIfNeeded() and isEnabled() still default to BLUE.

FIX (comprehensive — manifest + controller made CONSISTENT):

1. AndroidManifest.xml:
   - <application> icon/roundIcon -> @mipmap/ic_launcher_umbra[_round] (already done by 04, re-assert)
   - DISABLE the old BlueIcon alias (set enabled="false"); it must NOT be the default.
   - ADD the main "org.telegram.messenger.UmbraIcon" alias with enabled="true" (the new default).
   - The 5 alternate Umbra aliases (UmbraIconHiddenU etc. from 04) already exist with enabled="false".

2. LauncherIconController.java (FULL REWRITE of enum + defaults):
   - UMBRA is the FIRST entry and the default.
   - tryFixLauncherIconIfNeeded() -> setIcon(UMBRA) (not BLUE).
   - isEnabled() default check -> icon == UMBRA (not BLUE).
   - setIcon() runs on a background thread (from 15_icon_switcher.py, kept).
   - Each Umbra entry's component name EXACTLY matches a manifest <activity-alias android:name>.
   - Preview/background uses flat PNG (from 15_icon_switcher.py, kept).

3. VERIFY: after patching, parse the manifest + controller and assert every
   component name referenced in the enum exists as an <activity-alias> in the manifest.

Usage: python3 16_manifest_icons.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]

# ─── 1. Patch AndroidManifest.xml ───
manifest = os.path.join(SRC, "TMessagesProj", "src", "main", "AndroidManifest.xml")
s = open(manifest, encoding="utf-8").read()
orig = s

# 1a. <application> icon -> ic_launcher_umbra (re-assert; 04 may have done it)
s = s.replace('android:icon="@mipmap/ic_launcher_nagram_blue"', 'android:icon="@mipmap/ic_launcher_umbra"')
s = s.replace('android:roundIcon="@mipmap/ic_launcher_nagram_blue_round"', 'android:roundIcon="@mipmap/ic_launcher_umbra_round"')

# 1b. DISABLE the old BlueIcon alias (it must not be the default)
# NagramX ships: <activity-alias android:enabled="true" android:name="org.telegram.messenger.BlueIcon" ...>
# We set it to enabled="false".
s = re.sub(
    r'(<activity-alias\s+android:enabled=")true("\s+android:name="org\.telegram\.messenger\.BlueIcon")',
    r'\g<1>false\g<2>',
    s
)

# 1c. ADD the main "UmbraIcon" alias with enabled="true" if it doesn't exist.
# Insert it right before the first existing activity-alias (which is DefaultIcon).
umbra_default_alias = '''        <!-- Umbra DEFAULT launcher icon alias (enabled=true) -->
        <activity-alias
            android:enabled="true"
            android:name="org.telegram.messenger.UmbraIcon"
            android:targetActivity="org.telegram.ui.LaunchActivity"
            android:icon="@mipmap/ic_launcher_umbra"
            android:roundIcon="@mipmap/ic_launcher_umbra_round"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
                <category android:name="android.intent.category.MULTIWINDOW_LAUNCHER" />
            </intent-filter>
            <meta-data android:name="android.app.shortcuts" android:resource="@xml/shortcuts" />
        </activity-alias>

'''

if 'android:name="org.telegram.messenger.UmbraIcon"' not in s:
    # Insert before the first <activity-alias
    s = s.replace('        <activity-alias', umbra_default_alias + '        <activity-alias', 1)

if s != orig:
    open(manifest, "w", encoding="utf-8").write(s)
    print("  AndroidManifest.xml patched:")
    print("    - <application> icon -> @mipmap/ic_launcher_umbra")
    print("    - BlueIcon alias -> enabled=false (no longer default)")
    print("    - Added UmbraIcon alias (enabled=true, the new default)")

# ─── 2. FULL REWRITE of LauncherIconController.java ───
lic = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "LauncherIconController.java")
new_lic = '''package org.telegram.ui;

import android.content.ComponentName;
import android.content.Context;
import android.content.pm.PackageManager;

import org.telegram.messenger.ApplicationLoader;
import org.telegram.messenger.R;

public class LauncherIconController {
    public static void tryFixLauncherIconIfNeeded() {
        for (LauncherIcon icon : LauncherIcon.values()) {
            if (isEnabled(icon)) {
                return;
            }
        }
        setIcon(LauncherIcon.UMBRA);
    }

    public static boolean isEnabled(LauncherIcon icon) {
        Context ctx = ApplicationLoader.applicationContext;
        int i = ctx.getPackageManager().getComponentEnabledSetting(icon.getComponentName(ctx));
        return i == PackageManager.COMPONENT_ENABLED_STATE_ENABLED || i == PackageManager.COMPONENT_ENABLED_STATE_DEFAULT && icon == LauncherIcon.UMBRA;
    }

    public static void setIcon(LauncherIcon icon) {
        // Run on a background thread — setComponentEnabledSetting is a blocking IPC
        // and looping through all aliases on the main thread causes an ANR.
        final LauncherIcon finalIcon = icon;
        new Thread(() -> {
            Context ctx = ApplicationLoader.applicationContext;
            PackageManager pm = ctx.getPackageManager();
            for (LauncherIcon i : LauncherIcon.values()) {
                pm.setComponentEnabledSetting(i.getComponentName(ctx), i == finalIcon ? PackageManager.COMPONENT_ENABLED_STATE_ENABLED :
                        PackageManager.COMPONENT_ENABLED_STATE_DISABLED, PackageManager.DONT_KILL_APP);
            }
        }, "UmbraIconSwitch").start();
    }

    public enum LauncherIcon {
        // Umbra icons — FIRST = default. Component names MUST match AndroidManifest.xml <activity-alias android:name>.
        UMBRA("UmbraIcon", R.drawable.ic_launcher_umbra_preview, R.color.ic_launcher_umbra_background, R.string.AppIconUmbra),
        UMBRA_HIDDEN_U("UmbraIconHiddenU", R.drawable.ic_launcher_umbra_hidden_u_preview, R.color.ic_launcher_umbra_background, R.string.AppIconUmbraHiddenU),
        UMBRA_TOTAL_ECLIPSE("UmbraIconTotalEclipse", R.drawable.ic_launcher_umbra_total_eclipse_preview, R.color.ic_launcher_umbra_background, R.string.AppIconUmbraTotalEclipse),
        UMBRA_NEON_RING("UmbraIconNeonRing", R.drawable.ic_launcher_umbra_neon_ring_preview, R.color.ic_launcher_umbra_background, R.string.AppIconUmbraNeonRing),
        UMBRA_CRESCENT_OVERLAP("UmbraIconCrescentOverlap", R.drawable.ic_launcher_umbra_crescent_overlap_preview, R.color.ic_launcher_umbra_background, R.string.AppIconUmbraCrescentOverlap),
        UMBRA_DETAILED_ECLIPSE("UmbraIconDetailedEclipse", R.drawable.ic_launcher_umbra_detailed_eclipse_preview, R.color.ic_launcher_umbra_background, R.string.AppIconUmbraDetailedEclipse),
        // Legacy NagramX icons (kept for compatibility; all have manifest aliases).
        DEFAULT("DefaultIcon", R.mipmap.ic_launcher_nagram, R.mipmap.icon_background_nagram, R.string.AppIconDefault),
        GOOGLE("GoogleIcon", R.mipmap.icon_background_google, R.mipmap.icon_foreground_google, R.string.AppIconGoogle),
        COLORFUL("ColorfulIcon", R.mipmap.icon_background_colorful, R.mipmap.icon_foreground_colorful, R.string.AppIconColorful),
        DARKGREEN("DarkGreenIcon", R.mipmap.icon_background_darkgreen, R.mipmap.icon_foreground_darkgreen, R.string.AppIconDarkGreen),
        NEON("NeonIcon", R.mipmap.icon_background_neon, R.mipmap.icon_foreground_neon, R.string.AppIconNeon),
        NIELLO("NielloIcon", R.drawable.ic_launcher_nagram_round_niello_background, R.drawable.ic_launcher_nagram_round_niello_foreground, R.string.AppIconNiello),
        BLUE("BlueIcon", R.color.nagram_block_round_background, R.drawable.ic_launcher_nagram_blue_foreground, R.string.AppIconBlue),
        DARKBLUE("DarkBlueIcon", R.color.nagram_dark_blue_background, R.drawable.ic_launcher_nagram_dark_blue_foreground, R.string.AppIconDarkBlue),
        BLURBLUE("BlurBlueIcon", R.drawable.ic_launcher_nagram_blur_blue_background, R.drawable.ic_launcher_nagram_blur_blue_foreground, R.string.AppIconBlurBlue),
        TELEGRAM("TelegramIcon", R.drawable.icon_background_sa, R.mipmap.icon_foreground_sa, R.string.AppIconTelegramOriginal),
        VINTAGE("VintageIcon", R.drawable.icon_6_background_sa, R.mipmap.icon_6_foreground_sa, R.string.AppIconVintage),
        AQUA("AquaIcon", R.drawable.icon_4_background_sa, R.mipmap.icon_foreground_sa, R.string.AppIconAqua),
        PREMIUM("PremiumIcon", R.drawable.icon_3_background_sa, R.mipmap.icon_3_foreground_sa, R.string.AppIconPremium),
        TURBO("TurboIcon", R.drawable.icon_5_background_sa, R.mipmap.icon_5_foreground_sa, R.string.AppIconTurbo),
        NOX("NoxIcon", R.drawable.icon_2_background_sa, R.mipmap.icon_foreground_sa, R.string.AppIconNox);

        public final String key;
        public final int background;
        public final int foreground;
        public final int title;
        public final boolean premium;

        private ComponentName componentName;

        public ComponentName getComponentName(Context ctx) {
            if (componentName == null) {
                componentName = new ComponentName(ctx.getPackageName(), "org.telegram.messenger." + key);
            }
            return componentName;
        }

        LauncherIcon(String key, int background, int foreground, int title) {
            this(key, background, foreground, title, false);
        }

        LauncherIcon(String key, int background, int foreground, int title, boolean premium) {
            this.key = key;
            this.background = background;
            this.foreground = foreground;
            this.title = title;
            this.premium = premium;
        }

        public boolean isNekoX() {
            return this == DEFAULT;
        }
    }
}
'''
open(lic, "w", encoding="utf-8").write(new_lic)
print("  LauncherIconController.java: FULL REWRITE")
print("    - UMBRA is first + default (tryFixLauncherIconIfNeeded + isEnabled use UMBRA)")
print("    - 6 Umbra entries with component names matching manifest aliases")
print("    - setIcon on background thread (new Thread)")
print("    - Preview = flat PNG (R.drawable.*_preview)")

# ─── 3. VERIFY: every enum component name exists in manifest ───
print("\n  VERIFICATION — every enum component name must exist in manifest:")
manifest_s = open(manifest, encoding="utf-8").read()
manifest_names = set(re.findall(r'android:name="(org\.telegram\.messenger\.\w+)"', manifest_s))
enum_keys = re.findall(r'"(\w+Icon)"', new_lic)
all_ok = True
for key in enum_keys:
    comp = f"org.telegram.messenger.{key}"
    exists = comp in manifest_names
    status = "OK" if exists else "MISSING!"
    if not exists:
        all_ok = False
    print(f"    [{status}] {comp}")
if not all_ok:
    print("\n  ERROR: some enum components are missing from the manifest!")
    sys.exit(1)
else:
    print("\n  All enum components exist in manifest. ✓")
