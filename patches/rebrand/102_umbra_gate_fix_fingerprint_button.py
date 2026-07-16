#!/usr/bin/env python3
"""
102_umbra_gate_fix_fingerprint_button.py — Fix the single fingerprint button.

Fixes patch 101 on-device issues (confirmed by RECON):
  (A) fingerprint button became INVISIBLE: hideLeftFingerprintIcon() traversed the
      entire view tree and hid any ImageView with the fingerprint drawable whose id
      != R.id.passcode_btn_fingerprint. But the fingerprint button's INNER ImageView
      (inside PasscodeButton) has NO id — the guard failed and it was set GONE.
  (B) tapping the button did nothing: findViewById(R.id.passcode_btn_fingerprint)
      returned the BACKSPACE button (ids[] array is SWAPPED: fingerprint=a=10 has
      id=ids[10]=R.id.passcode_btn_backspace; backspace=a=11 has id=ids[11]=
      R.id.passcode_btn_fingerprint). Our click listener was wired to the wrong button.
  (C) tryBiometric() has a one-shot biometricTried guard that blocks retry after
      cancel/error.

FIX:
  A: In hideLeftFingerprintIcon(), skip any ImageView whose parent is a
     PasscodeView.PasscodeButton (that's the right button's inner image).
     Only hide ImageViews with the fingerprint drawable whose parent is NOT a
     PasscodeButton (that's the left fingerprintImage in passwordFrameLayout).
  B1: Resolve the fingerprint button robustly via numbersFrameLayout.getChildAt(i)
      where getTag()==10. Fallback: findViewById(R.id.passcode_btn_backspace).
  B2: Replace biometricTried with a promptActive flag: set true before
      BiometricPrompt.authenticate(), reset in onAuthenticationError and
      onAuthenticationSucceeded. Gate: if (done || promptActive) return.

Usage: python3 102_umbra_gate_fix_fingerprint_button.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 102 FAIL: src root not found: {SRC}")

def replace_exact(s, old, new, expected, label, changed_box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            f"PATCH 102 FAIL [{label}]: expected {expected} occurrence(s), found {n}.\n"
            f"  Anchor (first 160 chars): {old[:160]!r}"
        )
    changed_box[0] += expected
    return s.replace(old, new, expected)

chg = [0]

# =====================================================================
# EDIT 1 — UmbraPasscodeGateActivity: replace onResume + hideLeftFingerprintIcon + tryBiometric
# =====================================================================
GATE_PATH = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "UmbraPasscodeGateActivity.java")
s = open(GATE_PATH, encoding="utf-8").read()
orig = s

# BEFORE assertions
if "setAddToContainer(false)" not in s:
    raise SystemExit("PATCH 102 FAIL: patch-100 marker 'setAddToContainer(false)' not found")
if "tryBiometric" not in s:
    raise SystemExit("PATCH 102 FAIL: patch-100 marker 'tryBiometric' not found")
if "biometricTried" not in s:
    raise SystemExit("PATCH 102 FAIL: patch-101 marker 'biometricTried' not found")
if "findViewById(R.id.passcode_btn_fingerprint)" not in s:
    raise SystemExit("PATCH 102 FAIL: patch-101 marker 'findViewById(R.id.passcode_btn_fingerprint)' not found")

# --- FIX A+B1: replace the onResume block (fix button resolution + hide scoping) ---
old_onresume = """    @Override
    public void onResume() {
        super.onResume();
        if (passcodeView != null && !shown) {
            shown = true;
            passcodeView.setVisibility(View.VISIBLE);
            // Pass false for fingerprint: PasscodeView's own fingerprint path is gated out
            // for our view by LaunchActivity.allowShowFingerprintDialog. We drive the
            // BiometricPrompt ourselves via the right-of-0 button (wired below).
            passcodeView.onShow(false, true);
            // Wire the single fingerprint button (right of "0") to our tryBiometric().
            // The stock click listener calls the gated checkFingerprint() — we override it.
            View fpButton = passcodeView.findViewById(R.id.passcode_btn_fingerprint);
            if (fpButton != null) {
                fpButton.setOnClickListener(v -> tryBiometric());
            }
            // Hide the left-of-input fingerprintImage (only visible in PASSWORD mode).
            // Traverse for an ImageView with the fingerprint drawable that is NOT inside
            // numbersFrameLayout (i.e., the one in passwordFrameLayout).
            hideLeftFingerprintIcon(passcodeView);
        }
        // NO auto-launch — biometric fires only on button tap.
    }

    private void hideLeftFingerprintIcon(View root) {
        if (root == null) return;
        android.graphics.drawable.Drawable fpDrawable = root.getContext().getResources().getDrawable(R.drawable.fingerprint);
        if (root instanceof android.widget.ImageView) {
            android.widget.ImageView iv = (android.widget.ImageView) root;
            // Skip the button in numbersFrameLayout (it has R.id.passcode_btn_fingerprint).
            if (iv.getId() == R.id.passcode_btn_fingerprint) return;
            android.graphics.drawable.Drawable current = iv.getDrawable();
            if (current != null && fpDrawable != null && current.getConstantState() != null
                    && current.getConstantState().equals(fpDrawable.getConstantState())) {
                iv.setVisibility(View.GONE);
            }
        }
        if (root instanceof ViewGroup) {
            ViewGroup vg = (ViewGroup) root;
            for (int i = 0; i < vg.getChildCount(); i++) {
                hideLeftFingerprintIcon(vg.getChildAt(i));
            }
        }
    }"""

new_onresume = """    @Override
    public void onResume() {
        super.onResume();
        if (passcodeView != null && !shown) {
            shown = true;
            passcodeView.setVisibility(View.VISIBLE);
            // Pass false for fingerprint: PasscodeView's own fingerprint path is gated out
            // for our view by LaunchActivity.allowShowFingerprintDialog. We drive the
            // BiometricPrompt ourselves via the right-of-0 button (wired below).
            passcodeView.onShow(false, true);
            // Wire the single fingerprint button (right of "0") to our tryBiometric().
            // RECON finding: the ids[] array in PasscodeView is SWAPPED — the fingerprint
            // button (grid index a=10, tag=10) has id=ids[10]=R.id.passcode_btn_backspace,
            // while the backspace button (a=11) has id=ids[11]=R.id.passcode_btn_fingerprint.
            // So we resolve robustly via numbersFrameLayout (public) + getTag()==10.
            View fpButton = null;
            if (passcodeView.numbersFrameLayout != null) {
                for (int i = 0; i < passcodeView.numbersFrameLayout.getChildCount(); i++) {
                    View child = passcodeView.numbersFrameLayout.getChildAt(i);
                    if (child.getTag() instanceof Integer && (Integer) child.getTag() == 10) {
                        fpButton = child;
                        break;
                    }
                }
            }
            // Fallback: the swapped id (fingerprint button has R.id.passcode_btn_backspace).
            if (fpButton == null) {
                fpButton = passcodeView.findViewById(R.id.passcode_btn_backspace);
            }
            if (fpButton != null) {
                fpButton.setOnClickListener(v -> tryBiometric());
            }
            // Hide the left-of-input fingerprintImage (only visible in PASSWORD mode).
            // Skip any ImageView whose parent is a PasscodeButton (that's the right
            // button's INNER image — must NOT be hidden).
            hideLeftFingerprintIcon(passcodeView);
        }
        // NO auto-launch — biometric fires only on button tap.
    }

    private void hideLeftFingerprintIcon(View root) {
        if (root == null) return;
        android.graphics.drawable.Drawable fpDrawable = root.getContext().getResources().getDrawable(R.drawable.fingerprint);
        if (root instanceof android.widget.ImageView) {
            android.widget.ImageView iv = (android.widget.ImageView) root;
            // FIX A: skip if parent is a PasscodeButton (the right-of-0 button's inner image).
            if (iv.getParent() instanceof org.telegram.ui.Components.PasscodeView.PasscodeButton) return;
            android.graphics.drawable.Drawable current = iv.getDrawable();
            if (current != null && fpDrawable != null && current.getConstantState() != null
                    && current.getConstantState().equals(fpDrawable.getConstantState())) {
                iv.setVisibility(View.GONE);
            }
        }
        if (root instanceof ViewGroup) {
            ViewGroup vg = (ViewGroup) root;
            for (int i = 0; i < vg.getChildCount(); i++) {
                hideLeftFingerprintIcon(vg.getChildAt(i));
            }
        }
    }"""

s = replace_exact(s, old_onresume, new_onresume, 1, "onResume + hideLeftFingerprintIcon fix", chg)

# --- FIX B2: replace tryBiometric (remove biometricTried, add promptActive) ---
old_trybiometric = """    private void tryBiometric() {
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
    }"""

new_trybiometric = """    private void tryBiometric() {
        // FIX B2: replace one-shot biometricTried with promptActive — allows retry after cancel/error.
        if (done || promptActive) {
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
        promptActive = true;
        // Post so the hosting activity is fully resumed before authenticate().
        AndroidUtilities.runOnUIThread(() -> {
            if (done || LaunchActivity.instance == null) {
                promptActive = false;
                return;
            }
            try {
                Executor executor = ContextCompat.getMainExecutor(ApplicationLoader.applicationContext);
                BiometricPrompt prompt = new BiometricPrompt(LaunchActivity.instance, executor,
                        new BiometricPrompt.AuthenticationCallback() {
                            @Override
                            public void onAuthenticationSucceeded(BiometricPrompt.AuthenticationResult result) {
                                promptActive = false;
                                onGateSuccess();
                            }
                            @Override
                            public void onAuthenticationError(int errorCode, CharSequence errString) {
                                // Cancel / "Use PIN" — reset promptActive so user can retry.
                                promptActive = false;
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
                promptActive = false;
            }
        }, 150);
    }"""

s = replace_exact(s, old_trybiometric, new_trybiometric, 1, "tryBiometric promptActive fix", chg)

# --- FIX B2: replace the biometricTried field declaration with promptActive ---
old_field = "    private boolean biometricTried;"
new_field = "    private boolean promptActive;"
s = replace_exact(s, old_field, new_field, 1, "field biometricTried → promptActive", chg)

# AFTER assertions
if "biometricTried" in s:
    raise SystemExit("PATCH 102 FAIL: 'biometricTried' still present after edit")
if "findViewById(R.id.passcode_btn_fingerprint)" in s:
    raise SystemExit("PATCH 102 FAIL: 'findViewById(R.id.passcode_btn_fingerprint)' still present (wrong id)")
if "findViewById(R.id.passcode_btn_backspace)" not in s:
    raise SystemExit("PATCH 102 FAIL: 'findViewById(R.id.passcode_btn_backspace)' not found (correct id missing)")
if "getTag() instanceof Integer" not in s:
    raise SystemExit("PATCH 102 FAIL: getTag()==10 robust lookup not found")
if "PasscodeView.PasscodeButton" not in s:
    raise SystemExit("PATCH 102 FAIL: PasscodeButton parent check not found")
if "promptActive" not in s:
    raise SystemExit("PATCH 102 FAIL: promptActive not found")

if s != orig:
    open(GATE_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# EDIT 2 — build.gradle: verCode 1261 -> 1262
# =====================================================================
BG_PATH = os.path.join(SRC, "TMessagesProj", "build.gradle")
s = open(BG_PATH, encoding="utf-8").read()
orig = s
s = replace_exact(s, "def verCode = 1261", "def verCode = 1262", 1, "build.gradle verCode 1261->1262", chg)
if s != orig:
    open(BG_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# Assert totals
# =====================================================================
EXPECTED_EDITS = 4  # 3 UmbraPasscodeGateActivity + 1 build.gradle
if chg[0] != EXPECTED_EDITS:
    raise SystemExit(f"PATCH 102 FAIL: expected {EXPECTED_EDITS} edits, applied {chg[0]}")

print(f"  UmbraPasscodeGateActivity.java: 3 edits (onResume+hide fix, tryBiometric promptActive, field rename)")
print(f"  build.gradle: 1 edit (verCode 1261 -> 1262)")
print(f"  TOTAL: {chg[0]} edits (EXPECTED_EDITS={EXPECTED_EDITS})")
print("  Patch 102 (fix fingerprint button: visible + correct id + retryable) applied successfully.")
