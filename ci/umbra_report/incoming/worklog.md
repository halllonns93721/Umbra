# Umbra — worklog

---
Task ID: patch99-view-history-gate-fragment
Agent: Z.ai Code (main session)
Task: Fix View History passcode gate — fragment-based (patch 98 Dialog ANR fix-forward).

Work Log:
- RECON R1-R6: confirmed PasscodeView can be a BaseFragment content view; biometric uses LaunchActivity.instance (available from fragment); delegate set BEFORE onShow; presentFragment(fragment, removeLast=true) exists; onBackPressed default returns false; patch 98 + 97 anchors confirmed; UmbraViewHistoryActivity FLAG_SECURE confirmed (not touched).
- Patch 99: 3 edits + 1 new file.
  - NEW UmbraPasscodeGateActivity.java: BaseFragment hosting PasscodeView. setDelegate BEFORE onShow. onResume triggers onShow (LaunchActivity attached). onBackPressed → finishFragment (cancel). FLAG_SECURE set/clear.
  - EDIT NekoSettingsActivity viewHistoryRow: replace Dialog gate with presentFragment(new UmbraPasscodeGateActivity()).
  - EDIT NekoSettingsActivity viewHistoryLockRow: gate turning OFF behind passcode (onAuthenticated callback sets pref=false). Turning ON is free.
  - EDIT build.gradle: verCode 1258→1259.
- Updated enrich tasks[] + incoming 01_summary.json for patch 99.

Stage Summary:
- Forward commit on top of b650a22. Awaiting push + CI.
- This is a BEHAVIORAL fix; compile-green CANNOT prove it works. Device test required.
