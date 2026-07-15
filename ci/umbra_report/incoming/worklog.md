# Umbra — worklog

---
Task ID: infra-v8.2-surgical-delta
Agent: Z.ai Code (main session)
Task: D1-D5 surgical delta to v8.1. Fix check7 scope, remove PLAN.md from bundle, forward commits only, kill report/APK divergence, hard stop after 2 red runs.

Work Log:
- D1: Rewrote check7 to scan only machine-generated VALUES (json fields + bare-placeholder lines). EXCLUDED PLAN.md/SPEC/audit scripts. Prose mentioning tokens no longer false-positives.
- D2: Removed PLAN.md from packed bundle. check11 verifies PLAN.md from repo HEAD.
- D3: Forward commits only (no amend). Anti-stale compares against report_manifest.sha256 (written by D4).
- D4: APK published to delivery dir ONLY on REPORT_AUDIT_OK. Canonical name: umbra-v12.8.1-1255-arm64-v8a.apk.
- D5: §7 HARD STOP after 2 red runs. PLAN.md updated with (i)(j)(k) in §1.3.
- Self-test: 5 fixtures (3 known-bad + 2 D1/D2 acceptance) all pass.

Stage Summary:
- INFRA v8.2 committed (forward commit, no amend). CI runs the rewritten audit + D4 APK delivery.

Fix: clean junk dirs before audit (check10 caught ci/artifacts/APK_LOCATION.txt).

Fix: remove workflow_diff.txt from bundle (check10).

Fix: GITHUB_WORKSPACE as REPO_ROOT (check11).

Fix: check12 self-match (echo named the tokens).

Fix: check12 self-match on brand-leftover echo header.
