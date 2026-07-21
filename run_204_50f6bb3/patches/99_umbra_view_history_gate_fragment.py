#!/usr/bin/env python3
"""
99_umbra_view_history_gate_fragment.py — Fix the View History passcode gate (fragment-based).

Patch 98's PasscodeViewDialog approach is BROKEN on-device:
  1. Biometric: fingerprint button shows but NEVER launches the OS prompt → ANR.
  2. Cancel: Back does nothing — app stuck.
  3. Success: correct passcode makes the app FULLY CLOSE.
  4. Recents: white screen snapshot.

Root cause: a standalone Dialog cannot host the biometric prompt, is not cancelable
via Back, and calling presentFragment from the dialog delegate tears down the activity.

FIX: Replace the Dialog with a BaseFragment (UmbraPasscodeGateActivity) that hosts
the stock PasscodeView as its content view. The fragment lives in the normal
fragment stack, so:
  - Back cancels the gate (finishFragment) → returns to the previous screen.
  - Biometric works (LaunchActivity.instance is available).
  - Success uses presentFragment(UmbraViewHistoryActivity, true) — removeLast=true
    pops the gate, so Back from History doesn't return to the gate.
  - FLAG_SECURE on the gate too (recents blanked).

Also gates turning the toggle OFF behind the same passcode.

Usage: python3 99_umbra_view_history_gate_fragment.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 99 FAIL: src root not found: {SRC}")

def replace_exact(s, old, new, expected, label, changed_box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            f"PATCH 99 FAIL [{label}]: expected {expected} occurrence(s) of anchor, found {n}.\n"
            f"  Anchor (first 160 chars): {old[:160]!r}"
        )
    changed_box[0] += expected
    return s.replace(old, new, expected)

chg = [0]
crt = [0]  # new-file counter

# =====================================================================
# EDIT 1 — NEW FILE: UmbraPasscodeGateActivity.java (BaseFragment)
# =====================================================================
UMBRA_DIR = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra")
os.makedirs(UMBRA_DIR, exist_ok=True)
GATE_PATH = os.path.join(UMBRA_DIR, "UmbraPasscodeGateActivity.java")

GATE_CONTENT = r'''package org.telegram.umbra;

import android.content.Context;
import android.view.View;
import android.view.WindowManager;
import android.view.ViewGroup;
import android.widget.FrameLayout;

import org.telegram.messenger.R;
import org.telegram.messenger.SharedConfig;
import org.telegram.ui.ActionBar.ActionBar;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.PasscodeView;

/**
 * UmbraPasscodeGateActivity — a BaseFragment that hosts the stock PasscodeView as a
 * one-shot passcode/biometric confirmation gate.
 *
 * Lives in the normal fragment stack, so:
 *  - Back cancels the gate (finishFragment) → returns to the previous screen.
 *  - Biometric works (LaunchActivity.instance is available from within the fragment).
 *  - Success: presentFragment(UmbraViewHistoryActivity, true) — removeLast=true pops
 *    this gate so Back from History doesn't return to the gate.
 *  - FLAG_SECURE for recents-blanking.
 *
 * Does NOT set SharedConfig.appLocked. Does NOT lock the whole app.
 */
public class UmbraPasscodeGateActivity extends BaseFragment {

    private PasscodeView passcodeView;
    private Runnable onAuthenticated;

    /**
     * Set a callback to run on successful auth INSTEAD of opening the History screen.
     * Used by the toggle-off flow. If null (default), success opens UmbraViewHistoryActivity.
     */
    public void setOnAuthenticated(Runnable callback) {
        onAuthenticated = callback;
    }

    @Override
    public boolean onFragmentCreate() {
        return super.onFragmentCreate();
    }

    @Override
    public View createView(Context context) {
        actionBar.setBackButtonImage(R.drawable.ic_ab_back);
        actionBar.setActionBarMenuOnItemClick(new ActionBar.ActionBarMenuOnItemClick() {
            @Override
            public void onItemClick(int id) {
                if (id == -1) {
                    finishFragment();
                }
            }
        });

        // FLAG_SECURE — blank recents while the gate is visible.
        android.app.Activity activity = getParentActivity();
        if (activity != null && activity.getWindow() != null) {
            activity.getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        }

        // Create the stock PasscodeView as the fragment content.
        passcodeView = new PasscodeView(context);
        FrameLayout container = new FrameLayout(context);
        container.setBackgroundColor(Theme.getColor(Theme.key_windowBackgroundWhite));
        container.addView(passcodeView, new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        fragmentView = container;

        // Set delegate BEFORE onShow (so processDone can find the delegate).
        passcodeView.setDelegate(new PasscodeView.PasscodeViewDelegate() {
            @Override
            public void didAcceptedPassword(PasscodeView view) {
                if (onAuthenticated != null) {
                    onAuthenticated.run();
                    finishFragment();
                } else {
                    // Open History, removing this gate from the stack (removeLast=true).
                    presentFragment(new UmbraViewHistoryActivity(), true);
                }
            }
        });

        return fragmentView;
    }

    @Override
    public void onResume() {
        super.onResume();
        // Trigger onShow in onResume — at this point the hosting LaunchActivity is
        // attached, so the BiometricPrompt (which uses LaunchActivity.instance) works.
        if (passcodeView != null && passcodeView.getVisibility() != View.VISIBLE) {
            passcodeView.setVisibility(View.VISIBLE);
            passcodeView.onShow(SharedConfig.useFingerprintLock, true);
        }
    }

    @Override
    public boolean onBackPressed(boolean invoked) {
        // Back cancels the gate — finishFragment returns to the previous screen.
        // No lock, no ANR, no stuck state.
        finishFragment();
        return true;
    }

    @Override
    public void onFragmentDestroy() {
        // Clear FLAG_SECURE when leaving the gate.
        android.app.Activity activity = getParentActivity();
        if (activity != null && activity.getWindow() != null) {
            activity.getWindow().clearFlags(WindowManager.LayoutParams.FLAG_SECURE);
        }
        super.onFragmentDestroy();
    }
}
'''
with open(GATE_PATH, "w", encoding="utf-8") as f:
    f.write(GATE_CONTENT)
if not os.path.exists(GATE_PATH) or os.path.getsize(GATE_PATH) < 100:
    raise SystemExit(f"PATCH 99 FAIL: UmbraPasscodeGateActivity.java not created or too small")
crt[0] += 1

# =====================================================================
# EDIT 2 — NekoSettingsActivity: replace the viewHistoryRow gate (patch 98 anchor)
# =====================================================================
NESA_PATH = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "settings", "NekoSettingsActivity.java")
s = open(NESA_PATH, encoding="utf-8").read()
orig = s

old_gate = """        } else if (position == viewHistoryRow) {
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

new_gate = """        } else if (position == viewHistoryRow) {
            // Umbra STEP 99: fragment-based passcode gate (fix for patch 98's broken Dialog approach).
            android.content.SharedPreferences umbraVhPrefs = org.telegram.messenger.ApplicationLoader.applicationContext.getSharedPreferences("umbra_view_history", android.content.Context.MODE_PRIVATE);
            boolean lockEnabled = umbraVhPrefs.getBoolean("view_history_lock", org.telegram.messenger.SharedConfig.passcodeHash.length() > 0);
            if (lockEnabled && org.telegram.messenger.SharedConfig.passcodeHash.length() > 0) {
                presentFragment(new org.telegram.umbra.UmbraPasscodeGateActivity());
            } else {
                presentFragment(new org.telegram.umbra.UmbraViewHistoryActivity());
            }"""

s = replace_exact(s, old_gate, new_gate, 1, "NekoSettingsActivity viewHistoryRow gate fix", chg)

# =====================================================================
# EDIT 3 — NekoSettingsActivity: gate turning the toggle OFF behind passcode
# =====================================================================
old_toggle = """        } else if (position == viewHistoryLockRow) {
            // Umbra STEP 97: toggle the View History passcode gate.
            android.content.SharedPreferences umbraVhPrefs = org.telegram.messenger.ApplicationLoader.applicationContext.getSharedPreferences("umbra_view_history", android.content.Context.MODE_PRIVATE);
            boolean newValue = !umbraVhPrefs.getBoolean("view_history_lock", org.telegram.messenger.SharedConfig.passcodeHash.length() > 0);
            umbraVhPrefs.edit().putBoolean("view_history_lock", newValue).apply();
            if (view != null && view instanceof org.telegram.ui.Cells.TextCheckCell) {
                ((org.telegram.ui.Cells.TextCheckCell) view).setChecked(newValue);
            }"""

new_toggle = """        } else if (position == viewHistoryLockRow) {
            // Umbra STEP 99: toggle the View History passcode gate.
            // Turning ON is free. Turning OFF requires passcode (if a passcode is set).
            android.content.SharedPreferences umbraVhPrefs = org.telegram.messenger.ApplicationLoader.applicationContext.getSharedPreferences("umbra_view_history", android.content.Context.MODE_PRIVATE);
            boolean currentlyOn = umbraVhPrefs.getBoolean("view_history_lock", org.telegram.messenger.SharedConfig.passcodeHash.length() > 0);
            if (currentlyOn && org.telegram.messenger.SharedConfig.passcodeHash.length() > 0) {
                // Turning OFF — require passcode.
                org.telegram.umbra.UmbraPasscodeGateActivity gate = new org.telegram.umbra.UmbraPasscodeGateActivity();
                gate.setOnAuthenticated(() -> {
                    umbraVhPrefs.edit().putBoolean("view_history_lock", false).apply();
                    if (view != null && view instanceof org.telegram.ui.Cells.TextCheckCell) {
                        ((org.telegram.ui.Cells.TextCheckCell) view).setChecked(false);
                    }
                });
                presentFragment(gate);
                // If the user cancels (Back), the pref stays ON and the row is unchanged.
            } else {
                // Turning ON (or no passcode set) — free.
                umbraVhPrefs.edit().putBoolean("view_history_lock", !currentlyOn).apply();
                if (view != null && view instanceof org.telegram.ui.Cells.TextCheckCell) {
                    ((org.telegram.ui.Cells.TextCheckCell) view).setChecked(!currentlyOn);
                }
            }"""

s = replace_exact(s, old_toggle, new_toggle, 1, "NekoSettingsActivity viewHistoryLockRow toggle-off gate", chg)

if s != orig:
    open(NESA_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# EDIT 4 — build.gradle: verCode 1258 -> 1259
# =====================================================================
BG_PATH = os.path.join(SRC, "TMessagesProj", "build.gradle")
s = open(BG_PATH, encoding="utf-8").read()
orig = s
s = replace_exact(s, "def verCode = 1258", "def verCode = 1259", 1, "build.gradle verCode 1258->1259", chg)
if s != orig:
    open(BG_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# Assert totals
# =====================================================================
EXPECTED_EDITS = 3  # 2 NekoSettingsActivity + 1 build.gradle
EXPECTED_NEW_FILES = 1  # UmbraPasscodeGateActivity.java
if chg[0] != EXPECTED_EDITS:
    raise SystemExit(f"PATCH 99 FAIL: expected {EXPECTED_EDITS} edits, applied {chg[0]}")
if crt[0] != EXPECTED_NEW_FILES:
    raise SystemExit(f"PATCH 99 FAIL: expected {EXPECTED_NEW_FILES} new files, created {crt[0]}")

print(f"  UmbraPasscodeGateActivity.java: created ({os.path.getsize(GATE_PATH)} bytes)")
print(f"  NekoSettingsActivity.java: 2 edits (viewHistoryRow gate fix + viewHistoryLockRow toggle-off gate)")
print(f"  build.gradle: 1 edit (verCode 1258 -> 1259)")
print(f"  TOTAL: {chg[0]} edits + {crt[0]} new files (EXPECTED_EDITS={EXPECTED_EDITS}, EXPECTED_NEW_FILES={EXPECTED_NEW_FILES})")
print("  Patch 99 (fragment-based passcode gate + toggle-off gate) applied successfully.")
