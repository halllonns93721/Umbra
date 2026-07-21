#!/usr/bin/env python3
"""
100_umbra_gate_biometric_fullscreen.py — Fullscreen gate + self-driven biometric.

Fixes patch 99 on-device failures:
  BUG 1 (layout low + not fullscreen): ActionBar added to container offsets PasscodeView.
    Fix: actionBar.setAddToContainer(false) — PasscodeView fills the entire screen.
  BUG 2 (biometric never launches → ANR): PasscodeView.checkFingerprint() is gated by
    LaunchActivity.allowShowFingerprintDialog(this), which returns FALSE for our view.
    Fix: drive an androidx BiometricPrompt ourselves (host = LaunchActivity.instance).

Usage: python3 100_umbra_gate_biometric_fullscreen.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 100 FAIL: src root not found: {SRC}")

def replace_exact(s, old, new, expected, label, changed_box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            f"PATCH 100 FAIL [{label}]: expected {expected} occurrence(s), found {n}.\n"
            f"  Anchor (first 160 chars): {old[:160]!r}"
        )
    changed_box[0] += expected
    return s.replace(old, new, expected)

chg = [0]
crt = [0]

# =====================================================================
# EDIT 1 — OVERWRITE UmbraPasscodeGateActivity.java
# =====================================================================
GATE_PATH = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "UmbraPasscodeGateActivity.java")

GATE_CONTENT = r'''package org.telegram.umbra;

import android.app.Activity;
import android.os.Build;
import android.content.Context;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.widget.FrameLayout;

import androidx.biometric.BiometricManager;
import androidx.biometric.BiometricPrompt;
import androidx.core.content.ContextCompat;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.ApplicationLoader;
import org.telegram.messenger.FingerprintController;
import org.telegram.messenger.LocaleController;
import org.telegram.messenger.R;
import org.telegram.messenger.SharedConfig;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Components.PasscodeView;
import org.telegram.ui.LaunchActivity;

import java.util.concurrent.Executor;

/**
 * UmbraPasscodeGateActivity — fullscreen one-shot passcode/biometric gate (patch 100).
 *
 * Fixes patch 99 on-device failures:
 *  - Fullscreen: actionBar.setAddToContainer(false) — no top offset, PasscodeView fills.
 *  - Biometric: PasscodeView.checkFingerprint() is blocked by LaunchActivity
 *    .allowShowFingerprintDialog for a non-registered view, so we drive an
 *    androidx BiometricPrompt ourselves (host = LaunchActivity.instance, a FragmentActivity).
 *  - Success (PIN or biometric) → onGateSuccess(). Back → finishFragment (cancel).
 *  - Never sets SharedConfig.appLocked. FLAG_SECURE for recents-blanking.
 */
public class UmbraPasscodeGateActivity extends BaseFragment {

    private PasscodeView passcodeView;
    private Runnable onAuthenticated;
    private boolean shown;
    private boolean biometricTried;
    private boolean done;

    public void setOnAuthenticated(Runnable callback) {
        onAuthenticated = callback;
    }

    @Override
    public boolean onFragmentCreate() {
        return super.onFragmentCreate();
    }

    @Override
    public View createView(Context context) {
        // Fullscreen: keep the ActionBar OUT of the container so PasscodeView fills the screen.
        actionBar.setAddToContainer(false);

        passcodeView = new PasscodeView(context);
        FrameLayout container = new FrameLayout(context);
        container.setBackgroundColor(Theme.getColor(Theme.key_windowBackgroundWhite));
        container.addView(passcodeView, new ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        fragmentView = container;

        Activity activity = getParentActivity();
        if (activity != null && activity.getWindow() != null) {
            activity.getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        }

        passcodeView.setDelegate(new PasscodeView.PasscodeViewDelegate() {
            @Override
            public void didAcceptedPassword(PasscodeView view) {
                onGateSuccess();
            }
        });

        return fragmentView;
    }

    @Override
    public void onResume() {
        super.onResume();
        if (passcodeView != null && !shown) {
            shown = true;
            passcodeView.setVisibility(View.VISIBLE);
            // Pass false for fingerprint: PasscodeView's own fingerprint path is gated out
            // for our view by LaunchActivity.allowShowFingerprintDialog. We drive the
            // BiometricPrompt ourselves in tryBiometric().
            passcodeView.onShow(false, true);
        }
        tryBiometric();
    }

    private void tryBiometric() {
        if (biometricTried || done) {
            return;
        }
        if (Build.VERSION.SDK_INT < 23 || !SharedConfig.useFingerprintLock) {
            return;
        }
        if (ApplicationLoader.mainInterfacePaused || LaunchActivity.instance == null) {
            return;
        }
        try {
            if (BiometricManager.from(ApplicationLoader.applicationContext)
                    .canAuthenticate(BiometricManager.Authenticators.BIOMETRIC_STRONG)
                    != BiometricManager.BIOMETRIC_SUCCESS) {
                return;
            }
            if (!FingerprintController.isKeyReady()
                    || FingerprintController.checkDeviceFingerprintsChanged()) {
                return;
            }
        } catch (Throwable ignore) {
            return;
        }
        biometricTried = true;
        // Post so the hosting activity is fully resumed before authenticate().
        AndroidUtilities.runOnUIThread(() -> {
            if (done || LaunchActivity.instance == null) {
                return;
            }
            try {
                Executor executor = ContextCompat.getMainExecutor(ApplicationLoader.applicationContext);
                BiometricPrompt prompt = new BiometricPrompt(LaunchActivity.instance, executor,
                        new BiometricPrompt.AuthenticationCallback() {
                            @Override
                            public void onAuthenticationSucceeded(BiometricPrompt.AuthenticationResult result) {
                                onGateSuccess();
                            }
                            @Override
                            public void onAuthenticationError(int errorCode, CharSequence errString) {
                                // Cancel / "Use PIN" — stay on the PIN screen (already visible). No crash.
                            }
                        });
                // Use the SAME title string PasscodeView uses: R.string.UnlockToUse with the
                // Telegram→NagramX brand replace. Negative button = R.string.UsePIN (same as stock).
                BiometricPrompt.PromptInfo info = new BiometricPrompt.PromptInfo.Builder()
                        .setTitle(LocaleController.getString(R.string.UnlockToUse).replace("Telegram", LocaleController.getString(R.string.NagramX)))
                        .setNegativeButtonText(LocaleController.getString(R.string.UsePIN))
                        .setAllowedAuthenticators(BiometricManager.Authenticators.BIOMETRIC_STRONG)
                        .build();
                prompt.authenticate(info);
            } catch (Throwable e) {
                // Never crash the gate on biometric failure — PIN remains available.
            }
        }, 150);
    }

    private void onGateSuccess() {
        if (done) {
            return;
        }
        done = true;
        if (onAuthenticated != null) {
            onAuthenticated.run();
            finishFragment();
        } else {
            presentFragment(new UmbraViewHistoryActivity(), true);
        }
    }

    @Override
    public boolean onBackPressed(boolean invoked) {
        finishFragment();
        return true;
    }

    @Override
    public void onFragmentDestroy() {
        Activity activity = getParentActivity();
        if (activity != null && activity.getWindow() != null) {
            activity.getWindow().clearFlags(WindowManager.LayoutParams.FLAG_SECURE);
        }
        super.onFragmentDestroy();
    }
}
'''
# Read the existing file (verify patch-99 markers before overwriting)
old_content = open(GATE_PATH, encoding="utf-8").read()
if "setBackButtonImage" not in old_content:
    raise SystemExit("PATCH 100 FAIL: patch-99 marker 'setBackButtonImage' not found in existing UmbraPasscodeGateActivity.java")
if "getVisibility() != View.VISIBLE" not in old_content:
    raise SystemExit("PATCH 100 FAIL: patch-99 marker 'getVisibility() != View.VISIBLE' not found in existing UmbraPasscodeGateActivity.java")

with open(GATE_PATH, "w", encoding="utf-8") as f:
    f.write(GATE_CONTENT)
if not os.path.exists(GATE_PATH) or os.path.getsize(GATE_PATH) < 100:
    raise SystemExit("PATCH 100 FAIL: UmbraPasscodeGateActivity.java overwrite failed")
crt[0] += 1

# Assert the overwritten file no longer contains setBackButtonImage and DOES contain the new markers
new_content = open(GATE_PATH, encoding="utf-8").read()
if "setBackButtonImage" in new_content:
    raise SystemExit("PATCH 100 FAIL: overwritten file still contains 'setBackButtonImage'")
if "setAddToContainer(false)" not in new_content:
    raise SystemExit("PATCH 100 FAIL: overwritten file missing 'setAddToContainer(false)'")
if "BiometricPrompt" not in new_content:
    raise SystemExit("PATCH 100 FAIL: overwritten file missing 'BiometricPrompt'")

# =====================================================================
# EDIT 2 — build.gradle: verCode 1259 -> 1260
# =====================================================================
BG_PATH = os.path.join(SRC, "TMessagesProj", "build.gradle")
s = open(BG_PATH, encoding="utf-8").read()
orig = s
s = replace_exact(s, "def verCode = 1259", "def verCode = 1260", 1, "build.gradle verCode 1259->1260", chg)
if s != orig:
    open(BG_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# Assert totals
# =====================================================================
EXPECTED_EDITS = 1  # 1 build.gradle edit
EXPECTED_NEW_FILES = 1  # 1 file overwrite (counted as a creation)
if chg[0] != EXPECTED_EDITS:
    raise SystemExit(f"PATCH 100 FAIL: expected {EXPECTED_EDITS} edits, applied {chg[0]}")
if crt[0] != EXPECTED_NEW_FILES:
    raise SystemExit(f"PATCH 100 FAIL: expected {EXPECTED_NEW_FILES} new files, created {crt[0]}")

print(f"  UmbraPasscodeGateActivity.java: overwritten ({os.path.getsize(GATE_PATH)} bytes)")
print(f"  build.gradle: 1 edit (verCode 1259 -> 1260)")
print(f"  TOTAL: {chg[0]} edits + {crt[0]} file overwrite (EXPECTED_EDITS={EXPECTED_EDITS}, EXPECTED_NEW_FILES={EXPECTED_NEW_FILES})")
print("  Patch 100 (fullscreen gate + self-driven biometric) applied successfully.")
