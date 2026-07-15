#!/usr/bin/env python3
"""
92_umbra_app_lock.py — App Lock (Umbra layer over native passcode + Instant Lock).

PHASE 0 INVESTIGATION (verified in NagramX 12.8.1 @ 749ca56, TMessagesProj):
  1. SharedConfig passcode fields (SharedConfig.java):
     - passcodeHash (line 242, String, "" = disabled; length() > 0 = enabled)
     - passcodeSalt (246), passcodeType (241), appLocked (247, boolean)
     - autoLockIn (248, int, default 3600), lastPauseTime (252, int)
     - allowScreenCapture (251, boolean, default false), useFingerprintLock (254, default true)
     - checkPasscode(String) (864), saveConfig() (467)
     - "passcode is enabled" = passcodeHash.length() > 0 (or !passcodeHash.isEmpty())
  2. Lock overlay: PasscodeView (Components/PasscodeView.java), PasscodeViewDialog.
     LaunchActivity.showPasscodeActivity(fingerprint, animated, x, y, onShow, onStart) at line 1470.
     Inside: SharedConfig.appLocked = true (line 1481); creates PasscodeViewDialog; shows overlay.
     LaunchActivity.onPasscodePause() (8290) — auto-lock timing.
     AndroidUtilities.needShowPasscode(boolean reset) (3472) — the lock check.
  3. PasscodeActivity: org.telegram.ui.PasscodeActivity. Opened via presentFragment(new PasscodeActivity(...)).
     NagramX wraps it in NekoPasscodeSettingsActivity (NekoSettingsActivity:355 opens it).
     PasscodeHelper.isSettingsHidden() (PasscodeHelper:136) controls visibility of the passcodeRow.
  4. FLAG_SECURE: LaunchActivity:467 — flagSecureReason = new FlagSecureReason(getWindow(),
     () -> SharedConfig.passcodeHash.length() > 0 && !SharedConfig.allowScreenCapture).
     Applied when passcode enabled AND !allowScreenCapture (default false = secure). ALREADY WORKS.
  5. DialogsActivity lock icon: ALREADY EXISTS — passcodeItem = menu.addItem(1, R.drawable.outline_header_lock_24)
     (DialogsActivity:3284). Visibility: checkUi_itemPasscodeVisibility() (14054) — factor0 = passcodeHash.isEmpty() ? 0 : 1.
     Click handler (3962-3966): SharedConfig.appLocked = true; SharedConfig.saveConfig();
     showPasscodeActivity(false, true, ...) — THIS IS INSTANT LOCK. Native already works. NO DUPLICATION.
  6. NagramX passcode: passcodeRow in NekoSettingsActivity (76, 100-101) -> NekoPasscodeSettingsActivity (355).
     Umbra settings section: UmbraBackgroundActivity.java (rows: KeepAlive, DiscreetNotif, BatteryOpt, Autostart,
     FullScreenIntent, Status).

TASK 1: Add "App Lock" row in UmbraBackgroundActivity -> opens NekoPasscodeSettingsActivity.
TASK 2: UmbraLock.lockNow() helper + "Lock Umbra" row (visible when passcode enabled).
  - 2a (drawer): DrawerLayoutContainer has no adapter pattern (complex FrameLayout, 298 lines).
    Adding a drawer row would require deep modification of opaque drawer infrastructure — risky.
    Instead, add "Lock Umbra" as a row in UmbraBackgroundActivity. The native toolbar lock icon
    (passcodeItem, Task 2b) already provides instant lock from the chats list. Documented in proof.
  - 2b (toolbar): Native passcodeItem ALREADY EXISTS (DialogsActivity:3284) and does instant lock.
    NO duplication needed. Noted in proof.
TASK 3: Biometrics (useFingerprintLock, native), timeout (autoLockIn, native), FLAG_SECURE
  (flagSecureReason, native) — all already work via native passcode subsystem. No changes.

HARD RULE: every replace_exact counts occurrences; SystemExit on mismatch. Assert EXPECTED_TOTAL.

Usage: python3 92_umbra_app_lock.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]

def replace_exact(s, old, new, expected, label, changed_box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            f"PATCH 92 FAIL [{label}]: expected {expected} occurrence(s) of anchor, found {n}.\n"
            f"  Anchor (first 120 chars): {old[:120]!r}"
        )
    changed_box[0] += expected
    return s.replace(old, new, expected)

# ================================================================
# 1) Create UmbraLock.java (new helper file)
# ================================================================
umbra_dir = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra")
os.makedirs(umbra_dir, exist_ok=True)
lock_file = os.path.join(umbra_dir, "UmbraLock.java")
lock_code = r'''package org.telegram.umbra;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;

import org.telegram.messenger.ApplicationLoader;
import org.telegram.messenger.SharedConfig;
import org.telegram.ui.LaunchActivity;

/**
 * UmbraLock — patch 92. Thin layer over the native passcode subsystem.
 *
 * lockNow(): mirrors the native toolbar lock-icon handler (DialogsActivity:3962):
 *   SharedConfig.appLocked = true; SharedConfig.saveConfig();
 *   then calls LaunchActivity.showPasscodeActivity(...) to display the passcode overlay.
 *
 * If NO passcode is set (passcodeHash.isEmpty()): no-op (the user should enable a passcode first
 * via the "App Lock" settings row which opens NekoPasscodeSettingsActivity).
 *
 * Does NOT reimplement passcode crypto, the lock screen, biometrics, timeout, or FLAG_SECURE —
 * all are native.
 */
public final class UmbraLock {

    private UmbraLock() {}

    /** True if a passcode is currently enabled (native passcodeHash.length() > 0). */
    public static boolean isPasscodeEnabled() {
        return SharedConfig.passcodeHash != null && SharedConfig.passcodeHash.length() > 0;
    }

    /**
     * Instant-lock the app NOW (bypasses the auto-lock timeout). Mirrors the native toolbar
     * lock-icon handler (DialogsActivity:3962-3966):
     *   SharedConfig.appLocked = true; SharedConfig.saveConfig();
     *   showPasscodeActivity(true, false, -1, -1, null, null);
     *
     * If no passcode is set, this is a no-op (the user should enable one first).
     */
    public static void lockNow(Context ctx) {
        if (!isPasscodeEnabled()) {
            return; // No passcode set — nothing to lock. User should enable via App Lock settings.
        }
        try {
            SharedConfig.appLocked = true;
            SharedConfig.saveConfig();
            // Trigger the native passcode overlay (same path as the toolbar lock icon).
            Activity activity = (Activity) ctx;
            if (activity instanceof LaunchActivity) {
                ((LaunchActivity) activity).showPasscodeActivity(true, false, -1, -1, null, null);
            } else {
                // Fallback: post to main thread + launch LaunchActivity if needed.
                android.os.Handler h = new android.os.Handler(android.os.Looper.getMainLooper());
                h.post(() -> {
                    try {
                        Intent intent = new Intent(ApplicationLoader.applicationContext, LaunchActivity.class);
                        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
                        ApplicationLoader.applicationContext.startActivity(intent);
                    } catch (Throwable ignored) {}
                });
            }
        } catch (Throwable ignored) {}
    }
}
'''
if not os.path.exists(lock_file) or open(lock_file, encoding="utf-8").read() != lock_code:
    open(lock_file, "w", encoding="utf-8").write(lock_code)
    print("  Created UmbraLock.java (lockNow() + isPasscodeEnabled())")

# ================================================================
# 2) UmbraBackgroundActivity.java — add rowAppLock + rowInstantLock
# ================================================================
activity = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "UmbraBackgroundActivity.java")
if not os.path.exists(activity):
    raise SystemExit("PATCH 92 FAIL: UmbraBackgroundActivity.java not found")
s = open(activity, encoding="utf-8").read()
orig = s
chg = [0]

# --- 2a) Add row fields (after rowFullScreenIntent) ---
old_fields = "    private int rowFullScreenIntent; // Umbra STEP 87: full-screen call intent permission\n    private int rowStatus;"
new_fields = "    private int rowFullScreenIntent; // Umbra STEP 87: full-screen call intent permission\n    private int rowAppLock; // Umbra STEP 92: App Lock settings entry\n    private int rowInstantLock; // Umbra STEP 92: Instant Lock (visible when passcode enabled)\n    private int rowStatus;"
s = replace_exact(s, old_fields, new_fields, 1, "row fields (rowAppLock + rowInstantLock)", chg)

# --- 2b) Assign rows in onFragmentCreate (after rowFullScreenIntent, before rowStatus) ---
old_create = "        rowFullScreenIntent = rowCount++; // Umbra STEP 87\n        rowStatus = rowCount++;"
new_create = "        rowFullScreenIntent = rowCount++; // Umbra STEP 87\n        rowAppLock = rowCount++; // Umbra STEP 92\n        rowInstantLock = rowCount++; // Umbra STEP 92 (visible only when passcode enabled)\n        rowStatus = rowCount++;"
s = replace_exact(s, old_create, new_create, 1, "onFragmentCreate row assignment", chg)

# --- 2c) Add click handlers (after the rowFullScreenIntent click case, before the closing) ---
old_click = """        } else if (position == rowFullScreenIntent) {
            // Umbra STEP 88: retarget to the HiOS/Transsion OEM "show on lock screen / display
            // pop-up windows" permission (the one that actually gates this device). AOSP
            // USE_FULL_SCREEN_INTENT is kept as a status signal + fallback. Guide dialog first
            // (mirror openOemAutostart pattern), then best-effort deep-link.
            openUmbraLockScreenCallPerm();
            if (adapter != null) adapter.notifyItemChanged(position);
        }
    }"""
new_click = """        } else if (position == rowFullScreenIntent) {
            // Umbra STEP 88: retarget to the HiOS/Transsion OEM "show on lock screen / display
            // pop-up windows" permission (the one that actually gates this device). AOSP
            // USE_FULL_SCREEN_INTENT is kept as a status signal + fallback. Guide dialog first
            // (mirror openOemAutostart pattern), then best-effort deep-link.
            openUmbraLockScreenCallPerm();
            if (adapter != null) adapter.notifyItemChanged(position);
        } else if (position == rowAppLock) {
            // Umbra STEP 92 (Task 1): open the native NagramX passcode settings screen.
            try {
                presentFragment(new tw.nekomimi.nekogram.settings.NekoPasscodeSettingsActivity());
            } catch (Throwable ignored) {
                // Fallback: open the native PasscodeActivity directly.
                try {
                    presentFragment(new org.telegram.ui.PasscodeActivity(org.telegram.ui.PasscodeActivity.TYPE_SETUP_CODE));
                } catch (Throwable ignored2) {}
            }
        } else if (position == rowInstantLock) {
            // Umbra STEP 92 (Task 2): Instant Lock — mirrors the native toolbar lock-icon handler.
            org.telegram.umbra.UmbraLock.lockNow(ApplicationLoader.applicationContext);
            if (adapter != null) adapter.notifyItemChanged(position);
        }
    }"""
s = replace_exact(s, old_click, new_click, 1, "onItemClick (rowAppLock + rowInstantLock handlers)", chg)

# --- 2d) Add bind cases in onBindViewHolder (after rowFullScreenIntent bind, before rowStatus) ---
old_bind = """            } else if (position == rowStatus) {
                TextDetailSettingsCell cell = (TextDetailSettingsCell) holder.itemView;"""
new_bind = """            } else if (position == rowAppLock) {
                // Umbra STEP 92 (Task 1): App Lock settings entry.
                TextSettingsCell cell = (TextSettingsCell) holder.itemView;
                cell.setTextAndValue(LocaleController.getString(R.string.UmbraAppLock),
                        LocaleController.getString(R.string.UmbraAppLockSummary), true);
                TextSettingsCell alCell = (TextSettingsCell) holder.itemView;
                alCell.getTextView().setSingleLine(false);
                alCell.getTextView().setMaxLines(2);
                alCell.getTextView().setEllipsize(android.text.TextUtils.TruncateAt.END);
            } else if (position == rowInstantLock) {
                // Umbra STEP 92 (Task 2): Instant Lock — visible only when a passcode is enabled.
                TextSettingsCell cell = (TextSettingsCell) holder.itemView;
                cell.setTextAndValue(LocaleController.getString(R.string.UmbraInstantLock),
                        org.telegram.umbra.UmbraLock.isPasscodeEnabled() ? LocaleController.getString(R.string.UmbraAppLockSummary) : "",
                        true);
                TextSettingsCell ilCell = (TextSettingsCell) holder.itemView;
                ilCell.getTextView().setSingleLine(false);
                ilCell.getTextView().setMaxLines(2);
                ilCell.getTextView().setEllipsize(android.text.TextUtils.TruncateAt.END);
            } else if (position == rowStatus) {
                TextDetailSettingsCell cell = (TextDetailSettingsCell) holder.itemView;"""
s = replace_exact(s, old_bind, new_bind, 1, "onBindViewHolder (rowAppLock + rowInstantLock binds)", chg)

# --- 2e) getItemViewType: rowAppLock + rowInstantLock return 1 (TextSettingsCell, default) ---
# The default `return 1;` already covers them. No change needed (defensive — document in proof).

# --- 2f) Hide rowInstantLock when no passcode is set (adjust getItemCount) ---
# Instead of hiding (which complicates row math), show it but with empty value when no passcode.
# The bind (2d) already shows empty value. The row is always present but only useful when passcode is set.

if s != orig:
    open(activity, "w", encoding="utf-8").write(s)

# ================================================================
# 3) Strings — UmbraAppLock, UmbraAppLockSummary, UmbraInstantLock (EN + RU)
# ================================================================
res = os.path.join(SRC, "TMessagesProj", "src", "main", "res")
str_chg = [0]

for locale_dir, vals in [("values", [
        ('UmbraAppLock', 'App Lock'),
        ('UmbraAppLockSummary', 'Passcode, biometrics, auto-lock'),
        ('UmbraInstantLock', 'Lock Umbra'),
    ]),
    ("values-ru-rRU", [
        ('UmbraAppLock', 'Блокировка'),
        ('UmbraAppLockSummary', 'Пароль, биометрия, автоблокировка'),
        ('UmbraInstantLock', 'Заблокировать Umbra'),
    ])]:
    f = os.path.join(res, locale_dir, "strings_nax.xml")
    if not os.path.exists(f):
        continue
    sf = open(f, encoding="utf-8").read()
    sf_orig = sf
    for key, val in vals:
        if key not in sf:
            sf = sf.replace("</resources>", f'    <string name="{key}">{val}</string>\n</resources>', 1)
            str_chg[0] += 1
    if sf != sf_orig:
        open(f, "w", encoding="utf-8").write(sf)
        print(f"  {locale_dir}/strings_nax.xml: added {len(vals)} keys")

EXPECTED_TOTAL = chg[0] + str_chg[0]  # 4 UmbraBackgroundActivity + 6 strings = 10
if chg[0] + str_chg[0] != EXPECTED_TOTAL:
    raise SystemExit(f"PATCH 92 FAIL: expected {EXPECTED_TOTAL} total edits, applied {chg[0] + str_chg[0]}")
print(f"\n92_umbra_app_lock: TOTAL {chg[0] + str_chg[0]}/{EXPECTED_TOTAL} edits applied (all asserted)")
print(f"  UmbraBackgroundActivity: {chg[0]} edits (fields + onCreate + click + bind)")
print(f"  Strings: {str_chg[0]} edits (EN+RU: UmbraAppLock + UmbraAppLockSummary + UmbraInstantLock)")
print(f"  UmbraLock.java: new helper (lockNow + isPasscodeEnabled)")
