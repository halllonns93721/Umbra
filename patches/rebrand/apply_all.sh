#!/usr/bin/env bash
# apply_all.sh — Apply all Umbra rebrand patches to a cloned NagramX tree.
# STEP 0.8 (theme-1): adds default theme, icon switcher, name fix, download path,
# login logo, real FCM, stable signing.
# Usage: bash apply_all.sh <nagramx-src-root>
set -euo pipefail

SRC="${1:?usage: apply_all.sh <nagramx-src-root>}"
PATCH_DIR="$(cd "$(dirname "$0")" && pwd)"
ICONS="$PATCH_DIR/icons"
BUILDKIT="$(cd "$PATCH_DIR/../.." && pwd)"

echo "============================================"
echo "  Applying Umbra rebrand patches to: $SRC"
echo "  (STEP 0.8 — theme-1: full identity)"
echo "============================================"

echo
echo ">>> 01 — App name -> Umbra (all locales)"
python3 "$PATCH_DIR/01_app_name.py" "$SRC"

echo
echo ">>> 02 — Package ID -> one.umbra.app"
python3 "$PATCH_DIR/02_package_id.py" "$SRC"

echo
echo ">>> 03 — Install icon assets (6 icons + Corona Eclipse logo)"
python3 "$PATCH_DIR/03_install_icons.py" "$SRC" "$ICONS"

echo
echo ">>> 04 — AndroidManifest (default icon + 5 alternate aliases)"
python3 "$PATCH_DIR/04_manifest.py" "$SRC"

echo
echo ">>> 05 — Notification icon -> Umbra glyph"
python3 "$PATCH_DIR/05_notification_icon.py" "$SRC"

echo
echo ">>> 06 — About screen text"
python3 "$PATCH_DIR/06_about.py" "$SRC"

echo
echo ">>> 07 — Default theme: Dark Blue + accent #7A5CFF + bg #0E0E12"
python3 "$PATCH_DIR/07_default_theme.py" "$SRC"

echo
echo ">>> 08 — In-app icon switcher: +6 Umbra icons, default = UMBRA"
python3 "$PATCH_DIR/08_icon_switcher.py" "$SRC"

echo
echo ">>> 09 — Fix ALL remaining 'Nagram X'/'Nagram' -> 'Umbra'"
python3 "$PATCH_DIR/09_app_name_fix.py" "$SRC"

echo
echo ">>> 10 — Download path 'Nagram' -> 'Umbra'"
python3 "$PATCH_DIR/10_download_path.py" "$SRC"

echo
echo ">>> 11 — Login logo -> Corona Eclipse"
python3 "$PATCH_DIR/11_login_logo.py" "$SRC"

echo
echo ">>> 12 — FCM: install real Firebase google-services.json (project Umbra)"
python3 "$PATCH_DIR/12_fcm.py" "$SRC" "$BUILDKIT"

echo
echo ">>> 13 — Global accent #7A5CFF (day + night themes + native widgets)"
python3 "$PATCH_DIR/13_global_accent.py" "$SRC"

echo
echo ">>> 14 — Intro screen: dark background + Umbra eclipse logo"
python3 "$PATCH_DIR/14_intro.py" "$SRC"

echo
echo ">>> 15 — Icon switcher: fix ANR (background thread) + black previews (flat PNGs)"
python3 "$PATCH_DIR/15_icon_switcher.py" "$SRC"

echo
echo ">>> 16 — Manifest icons: fix crash (UmbraIcon alias) + make Umbra the default"
python3 "$PATCH_DIR/16_manifest_icons.py" "$SRC"

echo
echo ">>> 17 — Global accent: recolor ALL Telegram-blue defaults -> #7A5CFF"
python3 "$PATCH_DIR/17_global_accent_fix.py" "$SRC"

echo
echo ">>> 18 — Intro fix: hide GL blue logo, use transparent eclipse wordmark"
python3 "$PATCH_DIR/18_intro_fix.py" "$SRC"

echo
echo ">>> 19 — Base theme keys: force 27 blue keys -> #7A5CFF (accent)"
python3 "$PATCH_DIR/19_base_theme_keys.py" "$SRC"

echo
echo ">>> 20 — Intro logo: centered square ImageView (no squish/box)"
python3 "$PATCH_DIR/20_intro_logo_fix.py" "$SRC"

echo
echo ">>> 21 — Adaptive icon: dark background layer (no white corners)"
python3 "$PATCH_DIR/21_adaptive_icon_bg.py" "$SRC" "$BUILDKIT"

echo
echo ">>> 22 — Icon previews: regenerate + transparent fill (no black squares)"
python3 "$PATCH_DIR/22_icon_previews_fix.py" "$SRC" "$BUILDKIT"

echo
echo ">>> 23 — Text overlap: increase cell height for wrapped titles"
python3 "$PATCH_DIR/23_text_overlap_fix.py" "$SRC"

echo
echo ">>> 24 — Accent safety net: remap ALL Telegram-blue -> #7A5CFF in getColor()"
python3 "$PATCH_DIR/24_accent_safety_net.py" "$SRC"

echo
echo ">>> 25 — Intro ImageSpan: actually remove it (fix squished box)"
python3 "$PATCH_DIR/25_intro_imagespan_fix.py" "$SRC"

echo
echo ">>> 26 — Icon previews: visible dark tile (#1A1A20) behind preview"
python3 "$PATCH_DIR/26_icon_preview_real.py" "$SRC"

echo
echo ">>> 27 — Text overlap fix2: force title single-line + ellipsize"
python3 "$PATCH_DIR/27_text_overlap_fix2.py" "$SRC"


echo
echo ">>> 56 — DIAGNOSTIC: change settings-row icon to msg_calls (phone)"
python3 "$PATCH_DIR/56_diagnostic_icon.py" "$SRC"

echo
echo ">>> 28 — Intro NPE fix: null guard on logoDrawable.setColorFilter"
python3 "$PATCH_DIR/28_intro_npe_fix.py" "$SRC"

echo
echo ">>> 29 — Accent: post-process currentColors + intro gradient violet->corona"
python3 "$PATCH_DIR/29_accent_currentcolors.py" "$SRC"

echo
echo ">>> 30 — Icon selector: render actual launcher icon (not dark preview PNG)"
python3 "$PATCH_DIR/30_icon_selector_real.py" "$SRC"

echo
echo ">>> 31 — Text overlap fix3: force single-line in TextCheckCell + NotificationsCheckCell"
python3 "$PATCH_DIR/31_text_overlap_fix3.py" "$SRC"

echo
echo ">>> 32 — Rename 'N-Settings' -> 'Umbra' + gear icon -> eclipse"
python3 "$PATCH_DIR/32_rename_settings.py" "$SRC"

echo
echo ">>> 33 — Intro title: 'Telegram' -> 'Umbra'"
python3 "$PATCH_DIR/33_intro_title.py" "$SRC"


echo
echo "What this build now does on FIRST LAUNCH (fresh install):"
echo "  - App name = 'Umbra' everywhere (launcher, header, settings, about, channels)"
echo "  - Package = one.umbra.app (side-by-side)"
echo "  - Theme = Dark Blue (default night) with accent #7A5CFF + bg #0E0E12"
echo "  - Launcher icon = Glassmorphism Eclipse (default)"
echo "  - 5 Umbra alternates in Settings -> App Icon"
echo "  - Notification icon = Umbra crescent glyph"
echo "  - Splash/windowBackground = #0E0E12"
echo "  - Login logo = Corona Eclipse"
echo "  - Download dir = .../Umbra"
echo "  - FCM = real Firebase project 'umbra-53ca2' (push works)"
echo "  - GPL attribution to NagramX/Nagram preserved"

echo
echo ">>> 34 — Accent: HSV hue-based remap (replaces fixed ARGB allowlist)"
python3 "$PATCH_DIR/34_accent_hue_remap.py" "$SRC"

echo
echo ">>> 35 — Icon selector: plain ImageView (no adaptive mask)"
python3 "$PATCH_DIR/35_icon_selector_flat.py" "$SRC"

echo
echo ">>> 36 — Text overlap fix4: isNekoCell path forced single-line"
python3 "$PATCH_DIR/36_text_overlap_fix4.py" "$SRC"

echo
echo ">>> 37 — Intro title: 'Umbra' set directly in code"
python3 "$PATCH_DIR/37_intro_title_code.py" "$SRC"

echo
echo ">>> 38 — Intro logo: feathered transparent PNG (no square border)"
python3 "$PATCH_DIR/38_intro_logo_feathered.py" "$SRC" "$BUILDKIT"


echo
echo ">>> 39 — PhotoViewer 3-dot menu: theme to Umbra violet"
python3 "$PATCH_DIR/39_photoviewer_menu.py" "$SRC"

echo
echo ">>> 40 — Notification icon: Umbra crescent (ic_stat_umbra)"
python3 "$PATCH_DIR/40_notification_icon.py" "$SRC"

echo
echo ">>> 41 — Remove ALL non-Umbra icons from selector"
python3 "$PATCH_DIR/41_remove_legacy_icons.py" "$SRC"

echo
echo ">>> 42 — Text overlap FINAL: ConfigCellTextCheck multiline=false"
python3 "$PATCH_DIR/42_text_overlap_final.py" "$SRC"


echo
echo ">>> 43 — Remove 'keep app data' checkbox (hasFragileUserData=false)"
python3 "$PATCH_DIR/43_remove_keep_data.py" "$SRC"


echo
echo ">>> 44 — PhotoViewer menu: dark violet surface (not bright accent)"
python3 "$PATCH_DIR/44_photoviewer_menu_fix.py" "$SRC"

echo
echo ">>> 45 — Notification icon fix: regex getNotificationIconResId + overwrite notification.webp"
python3 "$PATCH_DIR/45_notification_icon_fix.py" "$SRC"

echo
echo ">>> 46 — Text overlap: shorten RU title + Toast instrumentation"
python3 "$PATCH_DIR/46_text_overlap_shorten.py" "$SRC"


echo
echo ">>> 47 — Text overlap REAL fix: subtitle single-line (not title)"
python3 "$PATCH_DIR/47_text_overlap_real_fix.py" "$SRC"

echo
echo ">>> 48 — Settings row: eclipse icon + 'Настройки Umbra' label"
python3 "$PATCH_DIR/48_settings_row_icon.py" "$SRC"


echo
echo ">>> 49 — Text overlap: force TITLE setSingleLine(true) (not just setMaxLines)"
python3 "$PATCH_DIR/49_text_overlap_title_fix.py" "$SRC"

echo
echo ">>> 50 — Settings icon: ic_umbra_settings eclipse (not blue gear)"
python3 "$PATCH_DIR/50_settings_icon_eclipse.py" "$SRC"


echo
echo ">>> 51 — Text overlap FINAL: TITLE setSingleLine at method END + revert subtitle clamp"
python3 "$PATCH_DIR/51_text_overlap_final.py" "$SRC"

echo
echo ">>> 52 — Settings icon: Drawable overload (clears color filter -> full-color eclipse)"
python3 "$PATCH_DIR/52_settings_icon_drawable.py" "$SRC"

echo
echo ">>> 53 — Icon selector: uniform dark tile + rounded clip"
python3 "$PATCH_DIR/53_icon_selector_uniform.py" "$SRC"


echo
echo ">>> 54 — Settings icon: overwrite msg_settings.webp with crescent (SIMPLEST)"
python3 "$PATCH_DIR/54_settings_icon_overwrite.py" "$SRC"

echo
echo ">>> 55 — Icon selector: render foreground-only (no inner squares)"
python3 "$PATCH_DIR/55_icon_selector_foreground.py" "$SRC"


echo
echo ">>> 57 — Settings icon REAL fix: SettingsActivity:731 blue gear -> violet eclipse"
python3 "$PATCH_DIR/57_settings_icon_real.py" "$SRC"


echo
echo ">>> 58 — Cleanup: revert dead ProfileActivity edits + remove debug"
python3 "$PATCH_DIR/58_cleanup.py" "$SRC"

echo
echo ">>> 59 — Icon selector: re-assert uniform dark tile + rounded clip"
python3 "$PATCH_DIR/59_icon_selector_fg_uniform.py" "$SRC"

echo
echo "============================================"
echo "  STEP 0.8.1-fix15 rebrand hotfix applied."
echo "============================================"
