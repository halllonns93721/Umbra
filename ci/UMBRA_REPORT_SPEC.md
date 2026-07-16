# UMBRA_REPORT_SPEC.md — Canonical Report Audit Contract

This document defines the 14 semantic checks that the report audit (`ci/umbra_report_audit.sh`) enforces on every packed report tree. The audit runs locally (pre-flight, §6) AND on the runner (before the zip is written). It prints `REPORT_AUDIT_OK` only if ALL 14 checks pass.

## Checks

1. **JSON PARSE**: `python3 -c "import json; json.load(open('01_summary.json'))"` must succeed. This catches the B1 bug (sed inserting a key without a comma).

2. **SCHEMA**: All §3.2 canonical keys must be present and non-empty. NO unknown keys (especially no `ci_fix*` debug keys). The `signing` sub-object must have `scheme_v2`, `cert_sha256`, `key_algo`, `key_bits`.

3. **VERSION MATCH**: `summary.version_code` must equal the number in `apk_filename` (e.g. `1255` in `umbra-v12.8.1-1255-arm64-v8a.apk`).

4. **SHA MATCH**: `summary.apk_sha256` must equal the sha256 in `proof/apk_sha256.txt`.

5. **SIGN**: `proof/apksigner_aapt_proof.txt` must show `Verified using v2 scheme (APK Signature Scheme v2): true` and cert SHA-256 `49394ff6...5188d7fb`.

6. **PHASE FRESH**: `summary.phase` must NOT match `/^infra_v7/` (the stale label).

7. **NO PLACEHOLDERS**: None of `<fill`, `TODO`, `FIXME`, `PARSE_FAIL`, `infra_v7` may appear in any packed narrative/summary file.

8. **ANTI-STALE**: Each `ci/umbra_report/incoming/` narrative file's git blob must differ from `HEAD~1`. (Runs on the runner only — needs git history.)

9. **PATCH-AWARE PROOF**: `PATCH_MAX` (highest `patches/NN_*.py`) must be referenced in `proof/source_grep.txt`, `proof/post_apply_code_regions.txt`, and `proof/apply_all_diff.txt`.

10. **MANIFEST**: The packed tree must contain EXACTLY the §4.1 allowlist — no extra files (junk), no missing files. Forbidden: `ci/artifacts/APK_LOCATION.txt`, `commands/commands.log`, `device/README.txt`, `scripts/collect_umbra_report.sh`, `proof/workflow_diff.txt` (unless the workflow changed this commit).

11. **PLAN PRESENT**: `PLAN.md` exists, non-empty, contains headers `1.1 PROBLEM RESTATEMENT` through `1.6 BLAST RADIUS`.

12. **REGRESSION TOKENS**: `rowAppLock`, `rowInstantLock`, `UmbraAppLock`, `UmbraInstantLock`, `«Настройках N»` must be ABSENT from `proof/source_grep.txt` (whole-word match to allow the known `openUmbraLockScreenCallPerm` hit).

13. **NO `|| true`**: `grep '|| true' patches/apply_all.sh` must return nothing.

14. **SELF-TEST HOOK**: `ci/umbra_report_audit_selftest.sh` feeds 3 known-bad fixtures (missing-comma JSON, extra junk file, placeholder in narrative) and asserts the audit exits non-zero on each.

## Canonical 01_summary.json Schema (§3.2)
```json
{
  "patch_number": <int>,
  "patch_name": "<string>",
  "phase": "<string>",
  "commit": "<40-hex>",
  "commit_short": "<7-hex>",
  "branch": "rebrand/umbra",
  "ci_run_id": "<string>",
  "ci_run_url": "<url>",
  "run_number": "<string>",
  "version_code": "<string>",
  "version_name": "<string>",
  "package": "one.umbra.app",
  "apk_sha256": "<64-hex>",
  "apk_filename": "<canonical name>",
  "signing": {
    "scheme_v2": true,
    "cert_sha256": "49394ff6...5188d7fb",
    "key_algo": "RSA",
    "key_bits": 4096
  }
}
```

## Packed File Allowlist (§4.1)
```
PLAN.md
00_REPORT.txt
00_CHAT_REPLY.txt
01_summary.json
worklog.md
patches/*.py
patches/apply_all.sh
proof/apk_sha256.txt
proof/apksigner_aapt_proof.txt
proof/apply_all_diff.txt
proof/source_grep.txt
proof/post_apply_code_regions.txt
proof/runner_pack_step_log.txt
proof/audit_result.txt
proof/audit_selftest.txt
proof/task-artifacts/*   (when a task produces one, e.g. drawer_recon.txt)
```

---

## v8.5 Delta (G1–G3) — ACTIVE

Appended on top of v8.1–v8.4. The v8.4 checks (1–14) and schema (§3.2) are
unchanged. v8.5 adds three discipline gates that close the "compile error ->
§7 ceiling burn" loophole exposed by patch 96 runs #158/#159.

### G1 — Flavored LOCAL compile before ANY Java push

The coding-agent sandbox lacks a full Android SDK, but it CAN run a flavored
javac compile to catch symbol/constructor errors before pushing:

```
cd extera-src && ./gradlew TMessagesProj:compile<Flavor>DebugJavaWithJavac --no-daemon
```

Candidate flavors: `Afat` / `Debug` (read from the tree). The agent MUST run
this (or the compile-gate G2 below) before every push that touches `.java`
files. Never push non-compiling Java. If the local compile is unavailable
(sandbox limitation), the agent MUST at minimum verify every import resolves
and every constructor signature matches by grep against the cloned source tree.

### G2 — CI compile-gate OUTSIDE the §7 ceiling

A compile failure (`compileReleaseJavaWithJavac` / `compile<Flavor>DebugJavaWithJavac`)
is class **`COMPILE-FAIL`**: it produces a red job + an artifact, but it MUST
NOT increment the §7 red counter. The §7 counter counts only POST-COMPILE
build/sign/deliver reds (signing, APK production, audit, delivery). This
prevents a compile typo from burning the §7 ceiling.

Implementation (workflow): the `if: failure()` counter-increment step must
skip when the failing step is the compile step. (Not yet wired in the v8.4
workflow — this is the v8.5 infra delta to implement.)

### G3 — §7 counter integrity (runner-owned, human-only reset)

The §7 red counter lives at
`/home/nikit/umbra_deliverables/red_counter_<branch>_<PATCH>.txt` on the WSL
runner. The coding agent CANNOT see, read, or reset it (the sandbox cannot
access `/home/nikit`). Reset is HUMAN-ONLY via `umbra-reset-red.sh`:

```bash
# guardrailed (reason + daily cap + audit log):
./umbra-reset-red.sh <PATCH> "reason"
# or manual:
echo 0 > /home/nikit/umbra_deliverables/red_counter_rebrand_umbra_<PATCH>.txt
```

`umbra-reset-red.sh` lives in `/home/nikit/umbra_deliverables/`
(`MAX_PER_DAY=2`, audit log -> `red_counter_reset.log`). The agent must NEVER
bypass, weaken, or delete the gate. At the ceiling (2 reds) -> STOP +
escalate to the human.

### §7 counter reset (human only, on WSL)

```bash
# manual:
echo 0 > /home/nikit/umbra_deliverables/red_counter_rebrand_umbra_<PATCH>.txt
# guardrailed (reason + daily cap + audit log):
./umbra-reset-red.sh <PATCH> "reason"
```
`umbra-reset-red.sh` lives in `/home/nikit/umbra_deliverables/` (MAX_PER_DAY=2,
audit -> `red_counter_reset.log`).
