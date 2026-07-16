#!/usr/bin/env python3
"""
103_umbra_gate_remove_checkmark.py — Remove the redundant confirm/check button.

ROOT CAUSE (confirmed by RECON):
  UmbraPasscodeGateActivity.onResume calls passcodeView.setVisibility(View.VISIBLE)
  BEFORE passcodeView.onShow(false, true). PasscodeView.onShow has an early return:
    if (getVisibility() == View.VISIBLE) return;
  so the entire passcode-type branch is skipped, including checkImage.setVisibility(GONE)
  for PIN mode. checkImage (R.drawable.passcode_check, onClick -> processDone(false))
  stays at its default VISIBLE.

FIX (Option A — remove the pre-set VISIBLE line):
  Remove the single statement `passcodeView.setVisibility(View.VISIBLE);` that
  immediately precedes the passcodeView.onShow(false, true) call. onShow will
  see GONE (the constructor default), will NOT early-return, will run the full
  type branch (setting checkImage GONE for PIN mode), and will set
  setVisibility(VISIBLE) at line 1372 of PasscodeView.

PRE-VERIFY: confirmed no early return between the guard and setVisibility(VISIBLE)
  in PasscodeView.onShow (the only return is the guard itself, which is NOT taken
  when visibility is GONE).

Usage: python3 103_umbra_gate_remove_checkmark.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 103 FAIL: src root not found: {SRC}")

def replace_exact(s, old, new, expected, label, changed_box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            f"PATCH 103 FAIL [{label}]: expected {expected} occurrence(s), found {n}.\n"
            f"  Anchor (first 160 chars): {old[:160]!r}"
        )
    changed_box[0] += expected
    return s.replace(old, new, expected)

chg = [0]

# =====================================================================
# EDIT 1 — UmbraPasscodeGateActivity: remove setVisibility(View.VISIBLE) before onShow
# =====================================================================
GATE_PATH = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "UmbraPasscodeGateActivity.java")
s = open(GATE_PATH, encoding="utf-8").read()
orig = s

# PRE assertions
if "setAddToContainer(false)" not in s:
    raise SystemExit("PATCH 103 FAIL: patch-100 marker 'setAddToContainer(false)' not found")
if "passcodeView.onShow(false, true)" not in s:
    raise SystemExit("PATCH 103 FAIL: 'passcodeView.onShow(false, true)' not found")
if "passcodeView.setVisibility(View.VISIBLE);" not in s:
    raise SystemExit("PATCH 103 FAIL: 'passcodeView.setVisibility(View.VISIBLE);' not found (already removed?)")

# The anchor: the setVisibility line + the comment + the onShow line.
# We remove ONLY the setVisibility line (and its trailing newline).
old_block = """            shown = true;
            passcodeView.setVisibility(View.VISIBLE);
            // Pass false for fingerprint: PasscodeView's own fingerprint path is gated out
            // for our view by LaunchActivity.allowShowFingerprintDialog. We drive the
            // BiometricPrompt ourselves via the right-of-0 button (wired below).
            passcodeView.onShow(false, true);"""

new_block = """            shown = true;
            // Do NOT set passcodeView.setVisibility(View.VISIBLE) before onShow —
            // onShow has an early return if visibility == VISIBLE, which would skip
            // the passcode-type branch (leaving checkImage visible in PIN mode).
            // onShow will set VISIBLE itself at the end of the type branch.
            // Pass false for fingerprint: PasscodeView's own fingerprint path is gated out
            // for our view by LaunchActivity.allowShowFingerprintDialog. We drive the
            // BiometricPrompt ourselves via the right-of-0 button (wired below).
            passcodeView.onShow(false, true);"""

s = replace_exact(s, old_block, new_block, 1, "remove setVisibility(View.VISIBLE) before onShow", chg)

# POST assertions
if "passcodeView.setVisibility(View.VISIBLE);" in s:
    raise SystemExit("PATCH 103 FAIL: 'passcodeView.setVisibility(View.VISIBLE);' still present after edit")
if "passcodeView.onShow(false, true)" not in s:
    raise SystemExit("PATCH 103 FAIL: 'passcodeView.onShow(false, true)' was removed (must be preserved)")

if s != orig:
    open(GATE_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# EDIT 2 — build.gradle: verCode 1262 -> 1263
# =====================================================================
BG_PATH = os.path.join(SRC, "TMessagesProj", "build.gradle")
s = open(BG_PATH, encoding="utf-8").read()
orig = s
s = replace_exact(s, "def verCode = 1262", "def verCode = 1263", 1, "build.gradle verCode 1262->1263", chg)
if s != orig:
    open(BG_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# Assert totals
# =====================================================================
EXPECTED_EDITS = 2
if chg[0] != EXPECTED_EDITS:
    raise SystemExit(f"PATCH 103 FAIL: expected {EXPECTED_EDITS} edits, applied {chg[0]}")

print(f"  UmbraPasscodeGateActivity.java: 1 edit (remove setVisibility(View.VISIBLE) before onShow)")
print(f"  build.gradle: 1 edit (verCode 1262 -> 1263)")
print(f"  TOTAL: {chg[0]} edits (EXPECTED_EDITS={EXPECTED_EDITS})")
print("  Patch 103 (remove redundant checkmark — root-cause fix) applied successfully.")
