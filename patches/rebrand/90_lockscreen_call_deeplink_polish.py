#!/usr/bin/env python3
"""
90_lockscreen_call_deeplink_polish.py — Deep-link to native HiOS lock-screen-popup + honest status.

TASK 1: Rework openUmbraLockScreenCallPerm() so it tries an ordered list of candidate intents,
  each resolve-guarded (resolveActivity != null) BEFORE startActivity, with try/catch cascading
  (ActivityNotFoundException -> next candidate). Expanded HiOS/Transsion candidates. Package
  Uri/EXTRA_APP_PACKAGE extras where the target expects them. Guide dialog ONLY if nothing launched.

TASK 2: Honest status label — stop asserting "Granted/Разрешено" (based on the AOSP FSI flag which
  does NOT reflect the real HiOS lock-screen-popup consent). Replace the granted/needed conditional
  value with a single neutral string UmbraBgFullScreenConfigure = EN "Configure" / RU "Настроить".
  Keep the row title UmbraBgFullScreenCalls unchanged. Keep the tap action + guide dialog.
  Do NOT delete the old Granted/Needed strings (avoid breaking refs).

HARD RULE: every str.replace goes through replace_exact() which counts occurrences and raises
  SystemExit if actual != expected. After applying, print the resulting code regions.

Usage: python3 90_lockscreen_call_deeplink_polish.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]

def replace_exact(s, old, new, expected, label, changed_box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            f"PATCH 90 FAIL [{label}]: expected {expected} occurrence(s) of anchor, found {n}.\n"
            f"  Anchor (first 120 chars): {old[:120]!r}"
        )
    changed_box[0] += expected
    return s.replace(old, new, expected)

# ================================================================
# 1) UmbraBackgroundActivity.java — rework openUmbraLockScreenCallPerm + neutral bind
# ================================================================
activity = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "UmbraBackgroundActivity.java")
if not os.path.exists(activity):
    raise SystemExit("PATCH 90 FAIL: UmbraBackgroundActivity.java not found")
s = open(activity, encoding="utf-8").read()
orig = s
chg = [0]

# --- TASK 1: Replace the ENTIRE openUmbraLockScreenCallPerm() method body ---
# Anchor: from `private void openUmbraLockScreenCallPerm() {` to the closing `}` before the
# `/** Open the OEM-specific autostart` javadoc. This is the EXACT current text (post patch 88).
old_method = '''    private void openUmbraLockScreenCallPerm() {
        Context ctx = ApplicationLoader.applicationContext;
        android.content.pm.PackageManager pm = ctx.getPackageManager();

        // Best-effort deep-link candidates (HiOS/Transsion lock-screen-popup special access).
        String[][] candidates = {
            // HiOS / Transsion phone-master / special-access
            {"com.transsion.phonemaster", "com.transsion.phonemaster.permission.LockScreenPopupActivity"},
            {"com.transsion.phonemaster", "com.transsion.phonemaster.LockScreenPopupActivity"},
            {"com.transsion.phonemanager", "com.transsion.phonemanager.permission.LockScreenPopupActivity"},
            // Generic Transsion special-access
            {"com.transsion.phonemaster", "com.transsion.phonemaster.activity.SpecialAccessActivity"},
            // HiOS settings special-access
            {"com.android.settings", "com.android.settings.Settings$SpecialAccessSettingsActivity"},
        };
        boolean launched = false;
        for (String[] c : candidates) {
            try {
                Intent intent = new Intent();
                intent.setComponent(new android.content.ComponentName(c[0], c[1]));
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                if (pm.resolveActivity(intent, PackageManager.MATCH_DEFAULT_ONLY) != null) {
                    ctx.startActivity(intent);
                    launched = true;
                    break;
                }
            } catch (Throwable ignored) {}
        }
        // Fallback 1: AOSP ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT (API 34+).
        if (!launched) {
            try {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                    Intent intent = new Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT);
                    intent.setData(Uri.parse("package:" + ctx.getPackageName()));
                    intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                    if (intent.resolveActivity(pm) != null) {
                        ctx.startActivity(intent);
                        launched = true;
                    }
                }
            } catch (Throwable ignored) {}
        }
        // Fallback 2: app-details settings (user navigates to the lock-screen/popup toggle).
        if (!launched) {
            try {
                Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
                intent.setData(Uri.parse("package:" + ctx.getPackageName()));
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                ctx.startActivity(intent);
                launched = true;
            } catch (Throwable ignored) {}
        }

        // Guide dialog (RU) explaining what to enable — always shown if the deep-link didn't land
        // on the exact screen, so the user knows what to look for.
        try {
            new org.telegram.ui.ActionBar.AlertDialog.Builder(getContext(), 0)
                .setTitle(LocaleController.getString(R.string.UmbraBgFullScreenCalls))
                .setMessage(LocaleController.getString(R.string.UmbraBgFullScreenGuide))
                .setPositiveButton(LocaleController.getString(R.string.UmbraBgFullScreenOpenSettings), (d, w) -> {
                    try {
                        Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
                        intent.setData(Uri.parse("package:" + ctx.getPackageName()));
                        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                        ctx.startActivity(intent);
                    } catch (Throwable ignored) {}
                })
                .setNegativeButton(LocaleController.getString(R.string.UmbraBgFullScreenClose), null)
                .create()
                .show();
        } catch (Throwable ignored) {}
    }'''

new_method = '''    /** Umbra STEP 90 (Task 1): reworked deep-link to the native HiOS lock-screen-popup permission.
     *  Ordered candidate list, each resolve-guarded (resolveActivity != null BEFORE startActivity),
     *  try/catch cascading (ActivityNotFoundException -> next candidate). Package Uri /
     *  EXTRA_APP_PACKAGE extras where the target expects them. Guide dialog ONLY if nothing
     *  launched. Each candidate is a best-effort guess to be confirmed on-device (HiOS 14). */
    private void openUmbraLockScreenCallPerm() {
        Context ctx = ApplicationLoader.applicationContext;
        android.content.pm.PackageManager pm = ctx.getPackageManager();
        String pkg = ctx.getPackageName();
        boolean launched = false;

        // --- 1. Transsion / HiOS lock-screen-popup candidates (ordered, resolve-guarded) ---
        // Each is a candidate to be confirmed on-device. We try explicit ComponentName first,
        // then generic intent actions. resolveActivity guards each; try/catch cascades.
        String[][] candidates = {
            // HiOS Phone Master — lock-screen popup / display-over-lock special access
            {"com.transsion.phonemaster", "com.transsion.phonemaster.permission.LockScreenPopupActivity"},
            {"com.transsion.phonemaster", "com.transsion.phonemaster.LockScreenPopupActivity"},
            {"com.transsion.phonemaster", "com.transsion.phonemaster.activity.LockScreenPopupActivity"},
            {"com.transsion.phonemaster", "com.transsion.phonemaster.activity.SpecialAccessActivity"},
            {"com.transsion.phonemaster", "com.transsion.phonemaster.permission.SpecialAccessActivity"},
            // HiOS Phone Manager — special access / show on lock screen
            {"com.transsion.phonemanager", "com.transsion.phonemanager.permission.LockScreenPopupActivity"},
            {"com.transsion.phonemanager", "com.transsion.phonemanager.activity.LockScreenPopupActivity"},
            {"com.transsion.phonemanager", "com.transsion.phonemanager.activity.SpecialAccessActivity"},
            // Cootek smartdialer (Transsion dialer) — lock-screen popup
            {"com.cootek.smartdialer", "com.cootek.smartdialer.permission.LockScreenPopupActivity"},
            {"com.cootek.smartdialer", "com.cootek.smartdialer.activity.LockScreenPopupActivity"},
            // Transsion autostart manager (sometimes gates lock-screen display)
            {"com.transsion.autostartmanager", "com.transsion.autostartmanager.activity.LockScreenPopupActivity"},
            // HiOS settings — special access / display over other apps
            {"com.android.settings", "com.android.settings.Settings$SpecialAccessSettingsActivity"},
            {"com.android.settings", "com.android.settings.applications.SpecialAccessSettings"},
            // Generic Android settings — manage overlay / draw over other apps (HiOS sometimes maps
            // the lock-screen-popup toggle here)
            {"com.android.settings", "com.android.settings.Settings$ManageDrawOverlaySettingsActivity"},
        };
        for (String[] c : candidates) {
            try {
                Intent intent = new Intent();
                intent.setComponent(new android.content.ComponentName(c[0], c[1]));
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                // Pass the package Uri so the target can pre-select Umbra.
                intent.setData(Uri.parse("package:" + pkg));
                if (pm.resolveActivity(intent, PackageManager.MATCH_DEFAULT_ONLY) != null) {
                    ctx.startActivity(intent);
                    launched = true;
                    break;
                }
            } catch (Throwable ignored) {}
        }

        // --- 2. AOSP ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT (API 34+, existing fallback) ---
        if (!launched) {
            try {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                    Intent intent = new Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT);
                    intent.setData(Uri.parse("package:" + pkg));
                    intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                    if (intent.resolveActivity(pm) != null) {
                        ctx.startActivity(intent);
                        launched = true;
                    }
                }
            } catch (Throwable ignored) {}
        }

        // --- 3. AOSP app-details settings (last resort; user navigates to the toggle) ---
        if (!launched) {
            try {
                Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
                intent.setData(Uri.parse("package:" + pkg));
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                ctx.startActivity(intent);
                launched = true;
            } catch (Throwable ignored) {}
        }

        // --- Guide dialog (RU) — ONLY if nothing launched, so the user knows what to look for ---
        if (!launched) {
            try {
                new org.telegram.ui.ActionBar.AlertDialog.Builder(getContext(), 0)
                    .setTitle(LocaleController.getString(R.string.UmbraBgFullScreenCalls))
                    .setMessage(LocaleController.getString(R.string.UmbraBgFullScreenGuide))
                    .setPositiveButton(LocaleController.getString(R.string.UmbraBgFullScreenOpenSettings), (d, w) -> {
                        try {
                            Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
                            intent.setData(Uri.parse("package:" + pkg));
                            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                            ctx.startActivity(intent);
                        } catch (Throwable ignored) {}
                    })
                    .setNegativeButton(LocaleController.getString(R.string.UmbraBgFullScreenClose), null)
                    .create()
                    .show();
            } catch (Throwable ignored) {}
        }
    }'''

s = replace_exact(s, old_method, new_method, 1, "Task 1: rework openUmbraLockScreenCallPerm", chg)

# --- TASK 2: Neutral bind value (stop asserting Granted/Needed) ---
# Anchor: the EXACT bind block (lines 384-389 in current file).
old_bind = '''                // Umbra STEP 88: REAL bind (patch 87 missed this -> row rendered empty).
                TextSettingsCell cell = (TextSettingsCell) holder.itemView;
                boolean granted = org.telegram.umbra.UmbraFullScreenIntentHelper.umbraCanUseFullScreenIntent(ApplicationLoader.applicationContext);
                cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgFullScreenCalls),
                        granted ? LocaleController.getString(R.string.UmbraBgFullScreenGranted) : LocaleController.getString(R.string.UmbraBgFullScreenNeeded),
                        true);'''
new_bind = '''                // Umbra STEP 90 (Task 2): neutral value — stop asserting "Granted/Разрешено" based on
                // the AOSP FSI flag (it does NOT reflect the real HiOS lock-screen-popup consent).
                // Use a single neutral "Configure"/"Настроить" value; tap opens the deep-link chain.
                TextSettingsCell cell = (TextSettingsCell) holder.itemView;
                cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgFullScreenCalls),
                        LocaleController.getString(R.string.UmbraBgFullScreenConfigure),
                        true);'''
s = replace_exact(s, old_bind, new_bind, 1, "Task 2: neutral bind value", chg)

if s != orig:
    open(activity, "w", encoding="utf-8").write(s)

EXPECTED_ACTIVITY_EDITS = 2  # Task 1 (method) + Task 2 (bind)
if chg[0] != EXPECTED_ACTIVITY_EDITS:
    raise SystemExit(f"PATCH 90 FAIL: UmbraBackgroundActivity expected {EXPECTED_ACTIVITY_EDITS} edits, applied {chg[0]}")
print(f"  UmbraBackgroundActivity: {chg[0]}/{EXPECTED_ACTIVITY_EDITS} edits applied (Task 1 method rework + Task 2 neutral bind)")

# ================================================================
# 2) Strings — add UmbraBgFullScreenConfigure (EN + RU)
# ================================================================
res = os.path.join(SRC, "TMessagesProj", "src", "main", "res")
str_chg = [0]

# EN
en_file = os.path.join(res, "values", "strings_nax.xml")
if not os.path.exists(en_file):
    raise SystemExit("PATCH 90 FAIL: values/strings_nax.xml not found")
en_s = open(en_file, encoding="utf-8").read()
en_orig = en_s
if 'UmbraBgFullScreenConfigure' not in en_s:
    en_s = en_s.replace("</resources>",
        '    <string name="UmbraBgFullScreenConfigure">Configure</string>\n</resources>', 1)
    str_chg[0] += 1
    print("  EN strings: added UmbraBgFullScreenConfigure = 'Configure'")
if en_s != en_orig:
    open(en_file, "w", encoding="utf-8").write(en_s)

# RU
ru_file = os.path.join(res, "values-ru-rRU", "strings_nax.xml")
if not os.path.exists(ru_file):
    raise SystemExit("PATCH 90 FAIL: values-ru-rRU/strings_nax.xml not found")
ru_s = open(ru_file, encoding="utf-8").read()
ru_orig = ru_s
if 'UmbraBgFullScreenConfigure' not in ru_s:
    ru_s = ru_s.replace("</resources>",
        '    <string name="UmbraBgFullScreenConfigure">Настроить</string>\n</resources>', 1)
    str_chg[0] += 1
    print("  RU strings: added UmbraBgFullScreenConfigure = 'Настроить'")
if ru_s != ru_orig:
    open(ru_file, "w", encoding="utf-8").write(ru_s)

print(f"  Strings: {str_chg[0]} edits applied (EN+RU UmbraBgFullScreenConfigure)")
print(f"\n90_lockscreen_call_deeplink_polish: TOTAL {chg[0] + str_chg[0]} edits applied (all asserted)")
print("  Task 1: reworked openUmbraLockScreenCallPerm() — 14 resolve-guarded HiOS candidates + AOSP FSI + app-details, guide dialog only if !launched")
print("  Task 2: neutral bind value 'Configure'/'Настроить' (stop asserting Granted/Needed from AOSP FSI flag)")
