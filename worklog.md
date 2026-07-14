# Umbra — worklog

---
Task ID: bg-hardening-v2 (patch 84)
Agent: Z.ai Code (main session)
Task: Finalize "Background operation" — harden keep-alive for real device survival on HiOS (Tecno Pova 5 / Android 14 / FCM present). Implement blocks A-I per user spec.

Work Log:
- INVESTIGATED against REAL NagramX source @749ca56 (fetched NotificationsService.java, ApplicationLoader.java, AppStartReceiver.java, AndroidManifest.xml, TextSettingsCell.java, AlertDialog.java via raw.githubusercontent — extera-src is NOT local, build runs on remote CI runner).
- Root cause found: `ApplicationLoader.startPushServiceInternal()` returns early when `PushListenerController.getProvider().hasServices()` (FCM/GMS present). On Tecno Pova 5 (GMS present) the "Работать в фоне" toggle calls startPushService() = no-op → NotificationsService never starts → toggle ON==OFF (items 4/5), no persistent notification (item 6). Secondary: NotificationsService.onCreate posts FGS notification only if NaConfig.pushServiceTypeInAppDialog (separate NagramX setting).
- Confirmed existing infra (do NOT duplicate): NotificationsService (FGS dataSync, START_STICKY), AppStartReceiver (BOOT_COMPLETED + org.telegram.start → calls startPushService = no-op on FCM), POST_NOTIFICATIONS/RECEIVE_BOOT_COMPLETED/FOREGROUND_SERVICE_DATA_SYNC perms, <queries> (maps+ton only).
- Wrote patch 84 (`patches/rebrand/84_background_hardening_v2.py`) — layers on patch 83:
  B) toggle starts/stops NotificationsService DIRECTLY (bypasses hasServices early-return); discreet toggle uses direct restart.
  C) NotificationsService.onCreate ALWAYS posts persistent "Umbra работает в фоне" FGS notification (ic_stat_umbra) on IMPORTANCE_LOW channel (discreet: IMPORTANCE_MIN) when umbraKeepAlive on.
  A-1) onTaskRemoved GUARDED (battery-exempt + try/catch, no ForegroundServiceStartNotAllowedException).
  F) runtime POST_NOTIFICATIONS request on Android 13+ via ActivityCompat.requestPermissions.
  G) <queries> + 9 OEM autostart packages (resolveActivity visibility on Android 11+).
  H) UmbraBootReceiver (NEW) — restarts FGS on BOOT_COMPLETED/MY_PACKAGE_REPLACED/org.telegram.start, gated on umbraKeepAlive pref + battery-exempt.
  I) onTimeout reschedules restart via AlarmManager (Android 14 dataSync ~6h cap).
  + strings: UmbraBgRunningNotif (EN+RU).
- Added CI step "Gather binary proof" to .github/workflows/build.yml (aapt permissions/xmltree + apksigner --print-certs + source grep) + umbra-proof-<sha> artifact.
- Registered patch 84 in apply_all.sh as LAST entry.
- LOCAL VERIFY (the key step): cloned NagramX @749ca56 shallow to /tmp/nx-apply, ran FULL apply_all.sh (01-84). First run caught a critical miss — the rowKeepAlive anchor omitted 2 notifyItemChanged lines (block B root didn't apply). Fixed the anchor, reset /tmp/nx-apply clean, re-ran full apply: ALL 84 patches applied cleanly, rowKeepAlive block B landed, brace balances = 0 (NotificationsService 33/33, UmbraBackgroundActivity 88/88, UmbraBootReceiver 10/10), AndroidManifest.xml + both strings_nax.xml well-formed.
- Committed: 849f225 (patch 84 + workflow + apply_all), a290bf6 (anchor fix).
- BLOCKER: NO GitHub credentials in this session (no GITHUB_TOKEN/GH_TOKEN env, no ~/.git-credentials, no credential-helper, no SSH key, ssh not installed, gh not installed). `git push origin rebrand/umbra` fails with "could not read Username". Previous CI runs (e.g. 29233343794 for 1f23683) used a session-scoped token no longer present. CI NOT triggered → no signed APK → no aapt/apksigner binary proof.
- Produced LOCAL source-level proof package: build_reports/umbra_bg_hardening_v2_a290bf6_*/ with proof/ (source_proof.txt, manifest_parsed.txt, brace_balance.txt, apply_log.txt, patch84_diff.txt, patched source copies, nagramx_base_sha.txt), 00_REPORT.txt (RU), scripts/, patches/.

Stage Summary:
- patch 84 written + LOCALLY VERIFIED against real NagramX @749ca56 (all 84 patches apply clean, braces balanced, XML well-formed). Ready to compile.
- Commit a290bf6 on rebrand/umbra (local only — NOT pushed).
- CI BLOCKED on missing GitHub credentials. User must: provide a PAT (repo+workflow) OR push a290bf6 themselves. On push, CI auto-runs; "Gather binary proof" step produces umbra-proof-<sha> artifact (aapt + apksigner cert SHA-256).
- All source-level proofs delivered in the report .zip. Binary proofs (aapt/apksigner) pending CI.
- DEFAULT = OFF; FCM push/call delivery untouched (umbra-53ca2).
- Unresolved: device test (only user can do), CI binary proof (blocked on creds).
