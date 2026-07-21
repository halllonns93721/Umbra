#!/usr/bin/env python3
"""
98_umbra_view_history_lock_fix.py — Fix the non-functional App Lock gate for Peer View History.

PROBLEM (patch 97 shipped GREEN but the feature is broken):
  Patch 97's onItemClick gate calls SharedConfig.appLocked = true + showPasscodeActivity.
  This locks the ENTIRE app (global appLocked) and there is NO code path that opens
  UmbraViewHistoryActivity after successful auth. Result: infinite loop — the History
  screen is UNREACHABLE while the lock is ON.

FIX:
  Replace the broken gate with a ONE-SHOT PasscodeViewDialog:
  - Create a PasscodeViewDialog (a Dialog wrapping the stock PasscodeView).
  - Set a LOCAL PasscodeViewDelegate whose didAcceptedPassword ->
    presentFragment(new UmbraViewHistoryActivity()) + dismiss the dialog.
  - On cancel/back, the dialog's onBackPressed dismisses without opening.
  - Does NOT set SharedConfig.appLocked. Does NOT lock the whole app.
  - Biometric + passcode fallback handled by the stock PasscodeView.

  Replaces ONLY the broken onItemClick gate branch. Does NOT re-add the toggle row,
  strings, FLAG_SECURE, getItemViewType, or onBindViewHolder (those are correct).

Usage: python3 98_umbra_view_history_lock_fix.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 98 FAIL: src root not found: {SRC}")

def replace_exact(s, old, new, expected, label, changed_box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            f"PATCH 98 FAIL [{label}]: expected {expected} occurrence(s) of anchor, found {n}.\n"
            f"  Anchor (first 160 chars): {old[:160]!r}"
        )
    changed_box[0] += expected
    return s.replace(old, new, expected)

chg = [0]

# =====================================================================
# EDIT 1: NekoSettingsActivity — replace the broken onItemClick gate
# =====================================================================
NESA_PATH = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "settings", "NekoSettingsActivity.java")
s = open(NESA_PATH, encoding="utf-8").read()
orig = s

old_gate = """        } else if (position == viewHistoryRow) {
            // Umbra STEP 97: gate behind passcode if toggle is ON and a passcode is set.
            android.content.SharedPreferences umbraVhPrefs = org.telegram.messenger.ApplicationLoader.applicationContext.getSharedPreferences("umbra_view_history", android.content.Context.MODE_PRIVATE);
            boolean lockEnabled = umbraVhPrefs.getBoolean("view_history_lock", org.telegram.messenger.SharedConfig.passcodeHash.length() > 0);
            if (lockEnabled && org.telegram.messenger.SharedConfig.passcodeHash.length() > 0) {
                // Require passcode/biometric EVERY open (no session cache, no grace period).
                android.app.Activity activity = getParentActivity();
                if (activity instanceof org.telegram.ui.LaunchActivity) {
                    org.telegram.ui.LaunchActivity launchActivity = (org.telegram.ui.LaunchActivity) activity;
                    org.telegram.messenger.SharedConfig.appLocked = true;
                    org.telegram.messenger.SharedConfig.saveConfig();
                    launchActivity.showPasscodeActivity(org.telegram.messenger.SharedConfig.useFingerprintLock, true, 0, 0, null, () -> {
                        // onStart: called when the passcode view appears.
                    });
                    // The PasscodeView delegate (set in LaunchActivity) calls rebuildFragments
                    // on success. We present the fragment AFTER the delegate fires by checking
                    // appLocked in onResume. For now, the user must tap View History again
                    // after authenticating. This is the stock Telegram passcode behavior.
                    // (A more seamless flow would require a custom delegate — deferred.)
                } else {
                    presentFragment(new org.telegram.umbra.UmbraViewHistoryActivity());
                }
            } else {
                presentFragment(new org.telegram.umbra.UmbraViewHistoryActivity());
            }"""

new_gate = """        } else if (position == viewHistoryRow) {
            // Umbra STEP 98: ONE-SHOT passcode gate (fix for patch 97's broken global-lock approach).
            // Does NOT set SharedConfig.appLocked. Uses a local PasscodeViewDialog with a
            // local delegate that opens the History screen on success and dismisses on cancel.
            android.content.SharedPreferences umbraVhPrefs = org.telegram.messenger.ApplicationLoader.applicationContext.getSharedPreferences("umbra_view_history", android.content.Context.MODE_PRIVATE);
            boolean lockEnabled = umbraVhPrefs.getBoolean("view_history_lock", org.telegram.messenger.SharedConfig.passcodeHash.length() > 0);
            if (lockEnabled && org.telegram.messenger.SharedConfig.passcodeHash.length() > 0) {
                android.app.Activity activity = getParentActivity();
                if (activity != null) {
                    org.telegram.ui.Components.PasscodeViewDialog passcodeDialog = new org.telegram.ui.Components.PasscodeViewDialog(activity);
                    passcodeDialog.show();
                    passcodeDialog.passcodeView.onShow(org.telegram.messenger.SharedConfig.useFingerprintLock, true);
                    passcodeDialog.passcodeView.setDelegate(new org.telegram.ui.Components.PasscodeView.PasscodeViewDelegate() {
                        @Override
                        public void didAcceptedPassword(org.telegram.ui.Components.PasscodeView view) {
                            passcodeDialog.dismiss();
                            presentFragment(new org.telegram.umbra.UmbraViewHistoryActivity());
                        }
                    });
                }
            } else {
                presentFragment(new org.telegram.umbra.UmbraViewHistoryActivity());
            }"""

s = replace_exact(s, old_gate, new_gate, 1, "NekoSettingsActivity onItemClick gate fix", chg)

if s != orig:
    open(NESA_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# EDIT 2: Bump versionCode 1257 -> 1258
# =====================================================================
BG_PATH = os.path.join(SRC, "TMessagesProj", "build.gradle")
s = open(BG_PATH, encoding="utf-8").read()
orig = s
s = replace_exact(s, "def verCode = 1257", "def verCode = 1258", 1, "build.gradle verCode 1257->1258", chg)
if s != orig:
    open(BG_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# Assert totals
# =====================================================================
EXPECTED_EDITS = 2
if chg[0] != EXPECTED_EDITS:
    raise SystemExit(f"PATCH 98 FAIL: expected {EXPECTED_EDITS} edits, applied {chg[0]}")

print(f"  NekoSettingsActivity.java: 1 edit (onItemClick gate fix — one-shot PasscodeViewDialog)")
print(f"  build.gradle: 1 edit (verCode 1257 -> 1258)")
print(f"  TOTAL: {chg[0]} edits (EXPECTED_EDITS={EXPECTED_EDITS})")
print("  Patch 98 (fix View History lock gate — one-shot local delegate) applied successfully.")
