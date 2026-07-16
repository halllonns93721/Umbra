# Umbra — worklog

---
Task ID: patch97-view-history-lock
Agent: Z.ai Code (main session)
Task: PATCH 97 — App Lock privacy gate for Peer View History.

Work Log:
- RECON: verified all anchors against apply-time tree (base 749ca56 + patches 1..96).
  - NekoSettingsActivity: viewHistoryRow at 79/108/364/444/462 (patch 96). onItemClick at 364. onBindViewHolder TYPE_TEXT at 415. getItemViewType at 456.
  - UmbraViewHistoryActivity: createView at 67, onResume at 162.
  - SharedConfig.passcodeHash (242), appLocked (247), useFingerprintLock (254).
  - LaunchActivity.showPasscodeActivity (1470) — stock passcode/biometric entry.
  - TextCheckCell.setTextAndCheck (167).
  - BaseNekoSettingsActivity: TYPE_CHECK=3, onCreateViewHolder creates TextCheckCell (355).
- Patch 97: 10 edits (5 NekoSettingsActivity + 2 UmbraViewHistoryActivity + 2 strings + 1 verCode).
  - viewHistoryLockRow (TYPE_CHECK toggle) in NekoSettingsActivity.
  - onItemClick: gates viewHistoryRow behind showPasscodeActivity when toggle ON + passcode set.
  - onBindViewHolder: TYPE_CHECK case for viewHistoryLockRow (disabled when no passcode).
  - UmbraViewHistoryActivity: FLAG_SECURE in createView, cleared in onFragmentDestroy.
  - Strings (EN+RU): UmbraViewHistoryLock, UmbraViewHistoryLockHint.
  - verCode 1256 -> 1257.
- Pre-flight: 25/25 self-test, all imports resolve, AGENTS.md untouched, no orphans.

Stage Summary:
- Forward commit on top of 31f43b9. Awaiting push + CI.
