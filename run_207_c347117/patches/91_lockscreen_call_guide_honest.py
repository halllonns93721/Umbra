#!/usr/bin/env python3
"""
91_lockscreen_call_guide_honest.py — Retire the impossible HiOS deep-link; honest guide UX.

DEVICE INVESTIGATION (ground truth, do NOT re-litigate):
  adb dump on the Tecno Pova 5 (HiOS/Transsion, Android 14) showed:
  - The HiOS lock-screen popup is a ContentProvider (com.hoffnung / com.transsion.lockscreen.pop.
    LockPopProvider), NOT a launchable Activity.
  - There is NO Activity for a lock-screen-call popup permission screen anywhere in com.hoffnung,
    com.transsion.phonemaster, com.transsion.phonemanager, or com.scorpio.securitycom.
  - The 14 Transsion ComponentName candidates added in patch 90 are DEAD CODE (nothing resolves).
  - The real consent is the runtime mini-menu HiOS shows when a call arrives (driven by
    LockPopProvider); it resets on every app reinstall/update.
  - The AOSP "Manage full-screen intent" screen is the closest real settings destination.

TASK 1: Simplify openUmbraLockScreenCallPerm() — guide-first, AOSP-only fallback.
  - Remove the entire 14-candidate String[][] loop (dead code).
  - Always show the guide dialog first (NOT gated behind !launched).
  - Guide dialog positive button opens (in order, resolve-guarded + try/catch):
    1. API 34+: Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT (package Uri).
    2. fallback: Settings.ACTION_APPLICATION_DETAILS_SETTINGS (package Uri).
  - Negative button stays "Close". FLAG_ACTIVITY_NEW_TASK.

TASK 2: Honest guide text (EN + RU) — explain the one-time "Да" + reset-on-update + AOSP FSI as
  secondary. replace_exact on the exact existing <string> line (expected count 1 per file). If the
  found value differs from what patch 88 wrote, print it and abort.

TASK 3: Keep UmbraBgFullScreenConfigure ("Configure"/"Настроить") as-is. Do NOT delete
  Granted/Needed strings.

HARD RULE: every replace_exact counts occurrences; SystemExit on mismatch. Assert total edits = 3
  (1 method + 2 strings).

Usage: python3 91_lockscreen_call_guide_honest.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]

def replace_exact(s, old, new, expected, label, changed_box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            f"PATCH 91 FAIL [{label}]: expected {expected} occurrence(s) of anchor, found {n}.\n"
            f"  Anchor (first 120 chars): {old[:120]!r}"
        )
    changed_box[0] += expected
    return s.replace(old, new, expected)

# ================================================================
# 1) UmbraBackgroundActivity.java — rework openUmbraLockScreenCallPerm()
# ================================================================
activity = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "UmbraBackgroundActivity.java")
if not os.path.exists(activity):
    raise SystemExit("PATCH 91 FAIL: UmbraBackgroundActivity.java not found")
s = open(activity, encoding="utf-8").read()
orig = s
chg = [0]

# --- TASK 1: Replace the ENTIRE openUmbraLockScreenCallPerm() method (patch 90 version) ---
# Anchor: the EXACT current method body (post patch 90). This is the full text from
# `private void openUmbraLockScreenCallPerm() {` to its closing `}`.
old_method = '''    private void openUmbraLockScreenCallPerm() {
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

new_method = '''    /** Umbra STEP 91: guide-first, AOSP-only fallback. The 14 HiOS/Transsion ComponentName
     *  candidates from patch 90 are DEAD CODE (device investigation: HiOS lock-screen popup is a
     *  ContentProvider, NOT a launchable Activity). Removed. Now: always show the guide dialog
     *  first (explains the one-time "Да" + reset-on-update). The "Open settings" button opens
     *  AOSP ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT (API 34+) with app-details fallback. */
    private void openUmbraLockScreenCallPerm() {
        Context ctx = ApplicationLoader.applicationContext;
        String pkg = ctx.getPackageName();

        // Always show the guide dialog first (the real flow is the runtime mini-menu HiOS shows
        // when a call arrives; the button opens the AOSP FSI screen as a secondary control).
        try {
            new org.telegram.ui.ActionBar.AlertDialog.Builder(getContext(), 0)
                .setTitle(LocaleController.getString(R.string.UmbraBgFullScreenCalls))
                .setMessage(LocaleController.getString(R.string.UmbraBgFullScreenGuide))
                .setPositiveButton(LocaleController.getString(R.string.UmbraBgFullScreenOpenSettings), (d, w) -> {
                    // Open AOSP ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT (API 34+), resolve-guarded;
                    // cascade to app-details if it doesn't resolve.
                    boolean opened = false;
                    try {
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
                            Intent fsi = new Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT);
                            fsi.setData(Uri.parse("package:" + pkg));
                            fsi.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                            if (fsi.resolveActivity(ctx.getPackageManager()) != null) {
                                ctx.startActivity(fsi);
                                opened = true;
                            }
                        }
                    } catch (Throwable ignored) {}
                    if (!opened) {
                        try {
                            Intent details = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
                            details.setData(Uri.parse("package:" + pkg));
                            details.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                            ctx.startActivity(details);
                        } catch (Throwable ignored) {}
                    }
                })
                .setNegativeButton(LocaleController.getString(R.string.UmbraBgFullScreenClose), null)
                .create()
                .show();
        } catch (Throwable ignored) {}
    }'''

s = replace_exact(s, old_method, new_method, 1, "Task 1: rework openUmbraLockScreenCallPerm (remove dead candidates, guide-first)", chg)

if s != orig:
    open(activity, "w", encoding="utf-8").write(s)

# ================================================================
# 2) Strings — update UmbraBgFullScreenGuide (EN + RU)
# ================================================================
res = os.path.join(SRC, "TMessagesProj", "src", "main", "res")

# EN
en_file = os.path.join(res, "values", "strings_nax.xml")
if not os.path.exists(en_file):
    raise SystemExit("PATCH 91 FAIL: values/strings_nax.xml not found")
en_s = open(en_file, encoding="utf-8").read()
en_orig = en_s
en_old = '    <string name="UmbraBgFullScreenGuide">Enable "show on lock screen / display pop-up windows" for Umbra.\\n\\nHiOS: Phone Master → Permission → Lock-screen popup, or Settings → Apps → Special access → Display pop-up windows on lock screen.</string>'
# Verify the found value matches what patch 88 wrote (per task: if it differs, print + abort).
if en_old not in en_s:
    # Print what we actually found so the user can see the drift.
    found = [l for l in en_s.splitlines() if 'UmbraBgFullScreenGuide' in l]
    raise SystemExit(
        f"PATCH 91 FAIL [EN UmbraBgFullScreenGuide]: the existing string does NOT match what patch 88 wrote.\n"
        f"  Found:\n    {found}\n"
        f"  Aborting rather than guessing."
    )
en_new = '    <string name="UmbraBgFullScreenGuide">On this phone, permission to show calls over the lock screen is granted by the pop-up that appears the first time a call arrives — tap Allow once there. It may reset after an app update, so allow it again if needed. The button below opens Android\\\'s full-screen-notifications setting as a secondary control.</string>'
en_s = replace_exact(en_s, en_old, en_new, 1, "EN UmbraBgFullScreenGuide", chg)
if en_s != en_orig:
    open(en_file, "w", encoding="utf-8").write(en_s)

# RU
ru_file = os.path.join(res, "values-ru-rRU", "strings_nax.xml")
if not os.path.exists(ru_file):
    raise SystemExit("PATCH 91 FAIL: values-ru-rRU/strings_nax.xml not found")
ru_s = open(ru_file, encoding="utf-8").read()
ru_orig = ru_s
ru_old = '    <string name="UmbraBgFullScreenGuide">Включите «показ на экране блокировки / всплывающие окна» для Umbra.\\n\\nHiOS: Phone Master → Разрешения → Всплывающие окна на экране блокировки, либо Настройки → Приложения → Специальный доступ → Отображение всплывающих окон на экране блокировки.</string>'
if ru_old not in ru_s:
    found = [l for l in ru_s.splitlines() if 'UmbraBgFullScreenGuide' in l]
    raise SystemExit(
        f"PATCH 91 FAIL [RU UmbraBgFullScreenGuide]: the existing string does NOT match what patch 88 wrote.\n"
        f"  Found:\n    {found}\n"
        f"  Aborting rather than guessing."
    )
ru_new = '    <string name="UmbraBgFullScreenGuide">На этом телефоне разрешение показывать звонки поверх экрана блокировки выдаётся во всплывающем окне при первом входящем звонке — нажмите там «Да» один раз. После обновления приложения оно может сброситься — тогда разрешите снова. Кнопка ниже открывает системную настройку полноэкранных уведомлений как дополнительный переключатель.</string>'
ru_s = replace_exact(ru_s, ru_old, ru_new, 1, "RU UmbraBgFullScreenGuide", chg)
if ru_s != ru_orig:
    open(ru_file, "w", encoding="utf-8").write(ru_s)

# Assert total edits = 3 (1 method + 2 strings)
EXPECTED_TOTAL = 3
if chg[0] != EXPECTED_TOTAL:
    raise SystemExit(f"PATCH 91 FAIL: expected {EXPECTED_TOTAL} total edits, applied {chg[0]}")
print(f"  UmbraBackgroundActivity: 1/1 edit applied (Task 1: remove dead candidates, guide-first)")
print(f"  Strings: 2/2 edits applied (Task 2: honest guide text EN+RU)")
print(f"\n91_lockscreen_call_guide_honest: TOTAL {chg[0]}/{EXPECTED_TOTAL} edits applied (all asserted)")
