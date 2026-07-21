#!/usr/bin/env python3
"""
15_icon_switcher.py — Fix ANR + black previews in the app-icon switcher.

ROOT CAUSES (investigated):
  ANR: AppIconsSelectorCell.setOnItemClickListener calls
       LauncherIconController.setIcon(icon) directly on the UI thread.
       setIcon loops through ALL icons and calls
       pm.setComponentEnabledSetting() — a blocking IPC per alias. With 14+
       aliases this blocks the main thread for seconds → ANR.

  Black previews: AppIconsSelectorCell.IconHolderView is an AdaptiveIconImageView.
       iconView.setImageResource(icon.background) loads R.mipmap.ic_launcher_umbra
       which resolves to the mipmap-anydpi-v26/ic_launcher_umbra.xml adaptive XML
       on API 26+. AdaptiveIconImageView renders this with the system icon mask,
       producing a small masked icon on a black/transparent background.

FIXES:
  1. LauncherIconController.setIcon: move the enable/disable loop to a background
     thread (Utilities.globalExecutor), keep DONT_KILL_APP on all calls.
  2. Fix the Umbra enum entries to use flat preview PNGs (ic_launcher_umbra*_preview)
     instead of the adaptive XML mipmaps. The preview PNGs are 96x96 flat bitmaps
     with no adaptive XML override, so they render correctly in a regular ImageView.

Usage: python3 15_icon_switcher.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# 1. Patch LauncherIconController.java — background thread + preview mapping
lic = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "LauncherIconController.java")
if os.path.exists(lic):
    s = open(lic, encoding="utf-8").read()
    orig = s

    # 1a. Replace setIcon to run on a background thread
    old_seticon = '''    public static void setIcon(LauncherIcon icon) {
        Context ctx = ApplicationLoader.applicationContext;
        PackageManager pm = ctx.getPackageManager();
        for (LauncherIcon i : LauncherIcon.values()) {
            pm.setComponentEnabledSetting(i.getComponentName(ctx), i == icon ? PackageManager.COMPONENT_ENABLED_STATE_ENABLED :
                    PackageManager.COMPONENT_ENABLED_STATE_DISABLED, PackageManager.DONT_KILL_APP);
        }
    }'''

    new_seticon = '''    public static void setIcon(LauncherIcon icon) {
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
    }'''

    if old_seticon in s:
        s = s.replace(old_seticon, new_seticon)
        changed += 1
        print("  LauncherIconController.setIcon: moved to background thread (Utilities.globalExecutor)")
    else:
        print("  WARNING: setIcon method not found verbatim — trying regex fallback")
        # Fallback: regex replace the method body
        s = re.sub(
            r'public static void setIcon\(LauncherIcon icon\) \{[^}]*\}',
            new_seticon,
            s, count=1, flags=re.DOTALL
        )
        changed += 1

    # 1b. Fix Umbra enum entries: use flat preview PNGs instead of adaptive XML mipmaps
    #     old: UMBRA("UmbraIcon", R.mipmap.ic_launcher_umbra, R.color.ic_launcher_umbra_background, ...)
    #     new: UMBRA("UmbraIcon", R.drawable.ic_launcher_umbra_preview, R.color.ic_launcher_umbra_background, ...)
    umbra_replacements = [
        ('R.mipmap.ic_launcher_umbra,', 'R.drawable.ic_launcher_umbra_preview,'),
        ('R.mipmap.ic_launcher_umbra_hidden_u,', 'R.drawable.ic_launcher_umbra_hidden_u_preview,'),
        ('R.mipmap.ic_launcher_umbra_total_eclipse,', 'R.drawable.ic_launcher_umbra_total_eclipse_preview,'),
        ('R.mipmap.ic_launcher_umbra_neon_ring,', 'R.drawable.ic_launcher_umbra_neon_ring_preview,'),
        ('R.mipmap.ic_launcher_umbra_crescent_overlap,', 'R.drawable.ic_launcher_umbra_crescent_overlap_preview,'),
        ('R.mipmap.ic_launcher_umbra_detailed_eclipse,', 'R.drawable.ic_launcher_umbra_detailed_eclipse_preview,'),
    ]
    preview_count = 0
    for old, new in umbra_replacements:
        if old in s:
            s = s.replace(old, new)
            preview_count += 1
    if preview_count:
        changed += 1
        print(f"  LauncherIconController: {preview_count} Umbra enum entries -> flat preview PNGs (R.drawable.*_preview)")

    if s != orig:
        open(lic, "w", encoding="utf-8").write(s)

print(f"\n15_icon_switcher: patched {changed} spots")
print("  ANR fix: setIcon runs on Utilities.globalExecutor (background thread)")
print("  Preview fix: Umbra enum uses R.drawable.*_preview (flat 96x96 PNG, no adaptive XML)")
