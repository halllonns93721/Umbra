# Umbra — worklog (this run)

---
Task ID: 110_warp_config_scaffold
Agent: Umbra CI (runner: umbra-wsl)
Task: Build 110_warp_config_scaffold at commit 5df672c (verCode 1266, versionName 12.9.0).

Work Log:
- compile-gate: PASSED (TMessagesProj:compileReleaseJavaWithJavac, runner-only, anti-hang).
- Build arm64-v8a release: SUCCESS. APK = umbra-v12.9.0-1266-arm64-v8a.apk (sha256 b6c9387bdca530c62160877cfad4b631c9edf899363c6ec9bcf4b8af87a88bf7).
- Signing: v2, RSA-4096, cert sha256 49394ff6...5188d7fb (Umbra alias).
- evidence-gate: PASSED (evidence_table.md generated from real build data, E1 checks green).
- Pack: bundle assembled, audit 32/32, REPORT_AUDIT_OK, §7 counter reset to 0 on green.

Stage Summary:
- 110_warp_config_scaffold HONEST GREEN. APK = umbra-v12.9.0-1266-arm64-v8a.apk. verCode 1266, versionName 12.9.0.
- Commit: 5df672c (5df672c8c1b691a320bb94d68389ccf37f996be0)
- CI run: #210 — https://github.com/halllonns93721/MyForkTelegram/actions/runs/29956426691
