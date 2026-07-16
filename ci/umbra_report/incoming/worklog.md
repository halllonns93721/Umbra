# Umbra — worklog

---
Task ID: patch102-fix-fingerprint-button
Agent: Z.ai Code (main session)
Task: Fix fingerprint button — visible + correct id + retryable (fix patch 101 device-FAIL).

Work Log:
- RECON: confirmed ids[] swap (fingerprint=a=10 has id=R.id.passcode_btn_backspace), PasscodeButton inner ImageView has no id, biometricTried one-shot guard.
- Patch 102: 4 edits (3 UmbraPasscodeGateActivity + 1 build.gradle verCode 1262).
  - FIX A: hideLeftFingerprintIcon skips ImageView if parent instanceof PasscodeView.PasscodeButton.
  - FIX B1: resolve button via numbersFrameLayout.getChildAt(i) where getTag()==10; fallback findViewById(R.id.passcode_btn_backspace).
  - FIX B2: replace biometricTried with promptActive (set before authenticate, reset on error+success, NOT on failed).
- Updated enrich tasks[] + incoming 01_summary.json for patch 102.

Stage Summary:
- Forward commit on top of 85e797c. Awaiting push + CI. Device-test-ready.
