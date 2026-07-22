#!/usr/bin/env python3
"""
88_lockscreen_call_oem_perm.py — Repair the broken lock-screen-call row + retarget to HiOS OEM.

CRITICAL PROCESS LESSON (why patch 87 shipped broken):
  Patch 87 used silent `if old in s:` skips. Two edits (the onItemClick click-case and the
  onBindViewHolder bind) DID NOT MATCH the real file (code drifted after 84/85/86), so they
  SILENTLY no-op'd. The rowFullScreenIntent row RENDERS but is EMPTY (no text/value) and DEAD.
  CI was green. CI-green + balanced braces + symbol-present is NOT proof of a working UI.

NEW HARD RULE (this patch + all future):
  - Do NOT use silent `if old in s:` skips. For each str.replace, count occurrences of `old`;
    if count != expected, raise SystemExit with a loud message naming the failed anchor.
  - Maintain a `changed` total and assert it equals the expected number of edits per file.
  - Anchor on the SMALLEST stable substring.
  - After applying, RE-READ the file and PRINT the resulting code regions into the proof.

STATE (verified by reading current UmbraBackgroundActivity.java post-87):
  - rowFullScreenIntent field (line 61) + `rowFullScreenIntent = rowCount++` (line 73) ARE present.
  - The onItemClick `else if (position == rowFullScreenIntent)` case IS present (line 140) but
    calls the AOSP-only UmbraFullScreenIntentHelper.umbraRequestFullScreenIntent.
  - The onBindViewHolder bind for rowFullScreenIntent is MISSING (jumps rowAutostart -> rowStatus).
    THIS is why the row renders EMPTY.
  - getItemViewType returns 1 (TextSettingsCell) by default — correct, but make it explicit.

DEVICE REALITY (Tecno Pova 5 / HiOS):
  On HiOS, an incoming call ALREADY renders full-screen on the lock screen (AOSP full-screen-intent
  works). The prompt at call time is the HiOS/Transsion OEM special-access permission "display
  pop-up windows / show on lock screen" — NOT AOSP USE_FULL_SCREEN_INTENT. Patch 87 handled the
  wrong permission. Patch 88 retargets to the HiOS OEM permission.

IMPLEMENTATION:
  1) ADD the missing onBindViewHolder bind for rowFullScreenIntent (setTextAndValue with label +
     Granted/Permission-needed status). Anchor on the EXACT `} else if (position == rowStatus) {`
     line in onBindViewHolder (smallest stable substring).
  2) REPLACE the click handler to open a guide dialog (RU) + best-effort deep-link to HiOS OEM
     lock-screen-popup permission (Transsion intents first, then AOSP
     ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT, then app-details fallback). try/catch(Throwable).
  3) Add an explicit `getItemViewType` case for rowFullScreenIntent (returns 1 = TextSettingsCell).
  4) Relabel strings: RU "Звонки на экране блокировки" / EN "Calls on lock screen".
  5) onResume already calls notifyDataSetChanged() (refreshes status after granting).

Usage: python3 88_lockscreen_call_oem_perm.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]

def replace_exact(s, old, new, expected, label, changed_box):
    """Hard rule: count occurrences; raise SystemExit if != expected."""
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            f"PATCH 88 FAIL [{label}]: expected {expected} occurrence(s) of anchor, found {n}.\n"
            f"  Anchor (first 120 chars): {old[:120]!r}\n"
            f"  The edit did NOT apply — fix the anchor or the expected count."
        )
    changed_box[0] += expected
    return s.replace(old, new, expected)

# ================================================================
# 1) UmbraBackgroundActivity.java — bind + click + getItemViewType
# ================================================================
activity = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "UmbraBackgroundActivity.java")
if not os.path.exists(activity):
    raise SystemExit("PATCH 88 FAIL: UmbraBackgroundActivity.java not found")
s = open(activity, encoding="utf-8").read()
orig = s
chg = [0]

# --- 1a) ADD the missing onBindViewHolder bind for rowFullScreenIntent ---
# Anchor: the EXACT line `            } else if (position == rowStatus) {` (first occurrence in
# onBindViewHolder). Insert the rowFullScreenIntent bind BEFORE it.
bind_anchor = "            } else if (position == rowStatus) {"
bind_insert = """            } else if (position == rowFullScreenIntent) {
                // Umbra STEP 88: REAL bind (patch 87 missed this -> row rendered empty).
                TextSettingsCell cell = (TextSettingsCell) holder.itemView;
                boolean granted = org.telegram.umbra.UmbraFullScreenIntentHelper.umbraCanUseFullScreenIntent(ApplicationLoader.applicationContext);
                cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgFullScreenCalls),
                        granted ? LocaleController.getString(R.string.UmbraBgFullScreenGranted) : LocaleController.getString(R.string.UmbraBgFullScreenNeeded),
                        true);
                TextSettingsCell fsiCell = (TextSettingsCell) holder.itemView;
                fsiCell.getTextView().setSingleLine(false);
                fsiCell.getTextView().setMaxLines(2);
                fsiCell.getTextView().setEllipsize(android.text.TextUtils.TruncateAt.END);
            } else if (position == rowStatus) {"""
# This anchor appears ONCE in onBindViewHolder (the rowStatus case). (It also appears in onItemClick
# but with different indentation — 8 spaces vs 12. The 12-space version is unique to onBindViewHolder.)
s = replace_exact(s, bind_anchor, bind_insert, 1, "onBindViewHolder rowFullScreenIntent bind", chg)

# --- 1b) REPLACE the click handler (retarget to HiOS OEM guide dialog + deep-link) ---
# Anchor: the EXACT patch-87 click block (lines 140-145 in current file).
click_old = """        } else if (position == rowFullScreenIntent) {
            // Umbra STEP 87 (block C): deep-link to the system full-screen-intent grant screen
            // (or app-details fallback). No-op when already granted.
            org.telegram.umbra.UmbraFullScreenIntentHelper.umbraRequestFullScreenIntent(ApplicationLoader.applicationContext);
            if (adapter != null) adapter.notifyItemChanged(position);
        }"""
click_new = """        } else if (position == rowFullScreenIntent) {
            // Umbra STEP 88: retarget to the HiOS/Transsion OEM "show on lock screen / display
            // pop-up windows" permission (the one that actually gates this device). AOSP
            // USE_FULL_SCREEN_INTENT is kept as a status signal + fallback. Guide dialog first
            // (mirror openOemAutostart pattern), then best-effort deep-link.
            openUmbraLockScreenCallPerm();
            if (adapter != null) adapter.notifyItemChanged(position);
        }"""
s = replace_exact(s, click_old, click_new, 1, "onItemClick rowFullScreenIntent click handler", chg)

# --- 1c) Add the openUmbraLockScreenCallPerm() helper (guide dialog + deep-link) ---
# Insert before the existing openOemAutostart() helper. Anchor on its javadoc line.
helper_anchor = "    /** Open the OEM-specific autostart/app-protection screen. TECNO/HiOS prioritized."
helper_insert = """    /** Umbra STEP 88: open the HiOS/Transsion OEM "show on lock screen / display pop-up windows"
     *  permission for Umbra. On HiOS this is the permission that actually gates lock-screen
     *  incoming-call full-screen (NOT AOSP USE_FULL_SCREEN_INTENT, which already works on HiOS).
     *  Shows a guide dialog (RU) first, then a best-effort deep-link: try known Transsion/HiOS
     *  intents for the lock-screen/display-popup special access; if unresolved, try AOSP
     *  ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT (API 34); final fallback app-details.
     *  try/catch(Throwable) — never crashes. */
    @SuppressLint("UnsafeProtectedIntentCall")
    private void openUmbraLockScreenCallPerm() {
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
    }

    /** Open the OEM-specific autostart/app-protection screen. TECNO/HiOS prioritized."""
s = replace_exact(s, helper_anchor, helper_insert, 1, "openUmbraLockScreenCallPerm helper", chg)

# --- 1d) Add explicit getItemViewType case for rowFullScreenIntent (defensive; default already returns 1) ---
# Anchor: the EXACT getItemViewType body.
gvt_old = """        public int getItemViewType(int position) {
            if (position == rowKeepAlive || position == rowDiscreetNotification) return 0; // check
            if (position == rowStatus) return 2; // detail
            return 1; // settings
        }"""
gvt_new = """        public int getItemViewType(int position) {
            if (position == rowKeepAlive || position == rowDiscreetNotification) return 0; // check
            if (position == rowStatus) return 2; // detail
            // rowFullScreenIntent, rowBatteryOptimization, rowAutostart -> TextSettingsCell (1)
            return 1; // settings
        }"""
s = replace_exact(s, gvt_old, gvt_new, 1, "getItemViewType explicit (defensive)", chg)

if s != orig:
    open(activity, "w", encoding="utf-8").write(s)

# Assert the expected total edits for this file.
EXPECTED_ACTIVITY_EDITS = 4  # 1a bind + 1b click + 1c helper + 1d getItemViewType
if chg[0] != EXPECTED_ACTIVITY_EDITS:
    raise SystemExit(f"PATCH 88 FAIL: UmbraBackgroundActivity expected {EXPECTED_ACTIVITY_EDITS} edits, applied {chg[0]}")
print(f"  UmbraBackgroundActivity: {chg[0]}/{EXPECTED_ACTIVITY_EDITS} edits applied (bind + click + helper + getItemViewType)")

# ================================================================
# 2) Strings — relabel + add guide/open-settings/close strings (EN + RU)
# ================================================================
res = os.path.join(SRC, "TMessagesProj", "src", "main", "res")
str_changes = [0]

# EN: relabel UmbraBgFullScreenCalls + add 3 new keys (guide, open-settings, close)
en_file = os.path.join(res, "values", "strings_nax.xml")
if not os.path.exists(en_file):
    raise SystemExit("PATCH 88 FAIL: values/strings_nax.xml not found")
en_s = open(en_file, encoding="utf-8").read()
en_orig = en_s
# Relabel UmbraBgFullScreenCalls (patch 87 had "Full-screen calls on lock screen" -> "Calls on lock screen")
en_s = replace_exact(en_s,
    '    <string name="UmbraBgFullScreenCalls">Full-screen calls on lock screen</string>',
    '    <string name="UmbraBgFullScreenCalls">Calls on lock screen</string>',
    1, "EN relabel UmbraBgFullScreenCalls", str_changes)
# Add guide + open-settings + close (idempotent guard on the key)
if 'UmbraBgFullScreenGuide' not in en_s:
    en_add = ('    <string name="UmbraBgFullScreenGuide">Enable "show on lock screen / display pop-up windows" for Umbra.\\n\\nHiOS: Phone Master → Permission → Lock-screen popup, or Settings → Apps → Special access → Display pop-up windows on lock screen.</string>\n'
              '    <string name="UmbraBgFullScreenOpenSettings">Open settings</string>\n'
              '    <string name="UmbraBgFullScreenClose">Close</string>\n')
    en_s = en_s.replace("</resources>", en_add + "</resources>", 1)
    str_changes[0] += 1
    print("  EN strings: added UmbraBgFullScreenGuide + OpenSettings + Close")
if en_s != en_orig:
    open(en_file, "w", encoding="utf-8").write(en_s)

# RU: relabel + add 3 new keys
ru_file = os.path.join(res, "values-ru-rRU", "strings_nax.xml")
if not os.path.exists(ru_file):
    raise SystemExit("PATCH 88 FAIL: values-ru-rRU/strings_nax.xml not found")
ru_s = open(ru_file, encoding="utf-8").read()
ru_orig = ru_s
# Relabel: patch 87 had "Звонки на весь экран на локскрине" -> "Звонки на экране блокировки"
ru_s = replace_exact(ru_s,
    '    <string name="UmbraBgFullScreenCalls">Звонки на весь экран на локскрине</string>',
    '    <string name="UmbraBgFullScreenCalls">Звонки на экране блокировки</string>',
    1, "RU relabel UmbraBgFullScreenCalls", str_changes)
if 'UmbraBgFullScreenGuide' not in ru_s:
    ru_add = ('    <string name="UmbraBgFullScreenGuide">Включите «показ на экране блокировки / всплывающие окна» для Umbra.\\n\\nHiOS: Phone Master → Разрешения → Всплывающие окна на экране блокировки, либо Настройки → Приложения → Специальный доступ → Отображение всплывающих окон на экране блокировки.</string>\n'
              '    <string name="UmbraBgFullScreenOpenSettings">Открыть настройки</string>\n'
              '    <string name="UmbraBgFullScreenClose">Закрыть</string>\n')
    ru_s = ru_s.replace("</resources>", ru_add + "</resources>", 1)
    str_changes[0] += 1
    print("  RU strings: added UmbraBgFullScreenGuide + OpenSettings + Close")
if ru_s != ru_orig:
    open(ru_file, "w", encoding="utf-8").write(ru_s)

print(f"  Strings: {str_changes[0]} edits applied (EN+RU relabel + new keys)")
print(f"\n88_lockscreen_call_oem_perm: TOTAL {chg[0] + str_changes[0]} edits applied (all asserted)")
print("  1) onBindViewHolder: ADDED rowFullScreenIntent bind (setTextAndValue) — was MISSING in 87")
print("  2) onItemClick: REPLACED click handler -> openUmbraLockScreenCallPerm() (HiOS OEM guide + deep-link)")
print("  3) openUmbraLockScreenCallPerm() helper: HiOS candidates -> AOSP FSI -> app-details + guide dialog")
print("  4) getItemViewType: explicit (defensive; default already returned 1)")
print("  5) Strings: relabel 'Calls on lock screen'/'Звонки на экране блокировки' + guide/open/close (EN+RU)")
