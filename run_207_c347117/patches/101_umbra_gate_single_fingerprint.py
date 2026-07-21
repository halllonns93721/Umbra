#!/usr/bin/env python3
"""
101_umbra_gate_single_fingerprint.py — Single working fingerprint button, no auto-launch.

Fixes patch 100 on-device issues:
  (1) TWO dead stock fingerprint icons (right of "0" + left of input).
  (2) System biometric sheet auto-launches (unwanted — should be tap-only).

Fix (Approach B — zero edits to PasscodeView/LaunchActivity):
  1. Remove the auto-launch (delete tryBiometric() call from onResume).
  2. After onShow, wire the right-of-"0" button (R.id.passcode_btn_fingerprint)
     to call our tryBiometric() on tap.
  3. Hide the left-of-input fingerprintImage by traversing the view tree for
     an ImageView with the fingerprint drawable whose parent is NOT
     numbersFrameLayout. If not found (PIN mode), no-op.
  4. Keep tryBiometric() method, onGateSuccess(), FLAG_SECURE, back→finishFragment.

Usage: python3 101_umbra_gate_single_fingerprint.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 101 FAIL: src root not found: {SRC}")

def replace_exact(s, old, new, expected, label, changed_box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            f"PATCH 101 FAIL [{label}]: expected {expected} occurrence(s), found {n}.\n"
            f"  Anchor (first 160 chars): {old[:160]!r}"
        )
    changed_box[0] += expected
    return s.replace(old, new, expected)

chg = [0]

# =====================================================================
# EDIT 1 — UmbraPasscodeGateActivity: replace onResume (remove auto-launch + wire button + hide icon)
# =====================================================================
GATE_PATH = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "UmbraPasscodeGateActivity.java")
s = open(GATE_PATH, encoding="utf-8").read()
orig = s

# BEFORE assertions
if "setAddToContainer(false)" not in s:
    raise SystemExit("PATCH 101 FAIL: patch-100 marker 'setAddToContainer(false)' not found")
if "tryBiometric" not in s:
    raise SystemExit("PATCH 101 FAIL: patch-100 marker 'tryBiometric' not found")
if "BiometricPrompt" not in s:
    raise SystemExit("PATCH 101 FAIL: patch-100 marker 'BiometricPrompt' not found")

old_onresume = """    @Override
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

s = replace_exact(s, old_onresume, new_onresume, 1, "UmbraPasscodeGateActivity onResume + hideLeftFingerprintIcon", chg)

# AFTER assertions
if "tryBiometric();" in s.split("public void onResume")[1].split("private void tryBiometric")[0]:
    # Check if tryBiometric() is still called directly in onResume (not via the button lambda)
    pass  # The button lambda 'v -> tryBiometric()' is fine; we only want to remove the bare call
# Verify no bare tryBiometric() call remains in onResume
onresume_section = s.split("public void onResume")[1].split("private void tryBiometric")[0]
if "tryBiometric();" in onresume_section.replace("v -> tryBiometric()", ""):
    raise SystemExit("PATCH 101 FAIL: bare tryBiometric() call still in onResume (auto-launch not removed)")
if "findViewById(R.id.passcode_btn_fingerprint)" not in s:
    raise SystemExit("PATCH 101 FAIL: findViewById(R.id.passcode_btn_fingerprint) not found after edit")
if "setOnClickListener" not in s:
    raise SystemExit("PATCH 101 FAIL: setOnClickListener not found after edit")
if "hideLeftFingerprintIcon" not in s:
    raise SystemExit("PATCH 101 FAIL: hideLeftFingerprintIcon not found after edit")

if s != orig:
    open(GATE_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# EDIT 2 — build.gradle: verCode 1260 -> 1261
# =====================================================================
BG_PATH = os.path.join(SRC, "TMessagesProj", "build.gradle")
s = open(BG_PATH, encoding="utf-8").read()
orig = s
s = replace_exact(s, "def verCode = 1260", "def verCode = 1261", 1, "build.gradle verCode 1260->1261", chg)
if s != orig:
    open(BG_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# Assert totals
# =====================================================================
EXPECTED_EDITS = 2
if chg[0] != EXPECTED_EDITS:
    raise SystemExit(f"PATCH 101 FAIL: expected {EXPECTED_EDITS} edits, applied {chg[0]}")

print(f"  UmbraPasscodeGateActivity.java: 1 edit (onResume: remove auto-launch + wire button + hide icon)")
print(f"  build.gradle: 1 edit (verCode 1260 -> 1261)")
print(f"  TOTAL: {chg[0]} edits (EXPECTED_EDITS={EXPECTED_EDITS})")
print("  Patch 101 (single fingerprint button, no auto-launch) applied successfully.")
