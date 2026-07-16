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
proof/ci_gate_proof.txt
proof/task-artifacts/*   (when a task produces one, e.g. drawer_recon.txt)
```

---

## v8.6 Delta (H1–H5) — ACTIVE (replaces v8.5 G1)

Appended on top of v8.1–v8.4. The v8.4 checks (1–14) and schema (§3.2) are
unchanged. v8.6 retires the v8.5 G1 (local-compile requirement) and adds five
discipline gates (H1–H5) that make the compile-gate runner-only + anti-hang,
tighten the audit, and byte-prove the compile-gate wiring.

### H1 — Local compile RETIRED (compile is RUNNER-ONLY)

v8.5 G1 (local flavored compile before push) is RETIRED. The coding-agent
sandbox has NO Android SDK (per AGENTS.md §4) — there is no local Android
compile. Compilation is verified ONLY by the CI compile-gate on the runner
(H2). A cheap static grep sanity check before a Java push is a HINT, NOT a
compile and NOT a gate.

### H2 — CI compile-gate: runner-only, anti-hang, outside §7 ceiling

The compile-gate (`id: compile-gate`) is the SOLE compilation authority. It
runs a flavored compile-only task BEFORE the full build:

```
timeout 25m ./gradlew TMessagesProj:compile<Flavor>DebugJavaWithJavac --no-daemon -Dorg.gradle.daemon=false
```

- Step `timeout-minutes: 30` (GitHub Actions step timeout).
- Shell `timeout 25m` (hard shell ceiling — anti-hang).
- `--no-daemon -Dorg.gradle.daemon=false` (no lingering daemon).
- Job-level `timeout-minutes: 60`.
- Flavor discovery: candidates `Afat` / `Debug`; fallback `compileReleaseJavaWithJavac`.

A compile failure or timeout is class **`COMPILE-FAIL`** / **`COMPILE-TIMEOUT`**:
it produces a red job + a javac-log artifact, but MUST NOT increment the §7
counter. The §7 counter counts only POST-COMPILE build/sign/deliver reds. The
§7-increment step is gated on `if: failure() && steps.compile-gate.outcome == 'success'`.
A timeout is a COMPILE-FAIL (fails fast, does NOT burn §7).

### H3 — phase + tasks[] describe THIS commit

`01_summary.json` phase + `tasks[]` MUST describe THIS commit's actual work
(never a copied task-list from a previous phase). The audit (checkH3) requires
`tasks[]` to be a non-empty list with >=1 `desc` referencing PATCH_MAX or the
v8.6 work (infra/compile/audit/gate/h1-h5). The phase must differ from the
previous report's unless a genuine continuation. Phase must be
`infra_v8.6_...` (v8.4/v8.5 are stale on a v8.6 run).

### H4 — regression-grep semantics (DANGLING vs defined+used)

Regression greps must distinguish a **DANGLING ref** (symbol used but not
defined = FAIL) from a symbol legitimately **defined AND used** (fine). The
removed App-Lock symbols (`rowAppLock`, `rowInstantLock`, `UmbraAppLock`,
`UmbraInstantLock`) must NOT reappear (word-boundary match). But a symbol like
`openUmbraLockScreenCallPerm` that IS defined AND used is FINE — word-boundary
grep ensures `\bUmbraAppLock\b` does not match it. No "MUST be EMPTY" proof
section that is routinely non-empty on green — the workflow must not label a
section "MUST be EMPTY" when a legitimate symbol legitimately appears there.

### H5 — proof/ci_gate_proof.txt (byte-provable compile-gate wiring)

The pack step generates `proof/ci_gate_proof.txt` by extracting the compile-gate
block from `.github/workflows/build.yml`. The audit (checkH5) requires it to
contain:
- `id: compile-gate`
- a `timeout-minutes:` on that step
- `--no-daemon`
- BOTH `steps.compile-gate.outcome == 'success'` guards (the Build step guard
  AND the §7-increment guard)

Missing any => AUDIT FAIL. The file is added to the §4.1 manifest allowlist.

### §7 counter reset (human only, on WSL)

```bash
# manual:
echo 0 > /home/nikit/umbra_deliverables/red_counter_rebrand_umbra_<PATCH>.txt
# guardrailed (reason + daily cap + audit log):
./umbra-reset-red.sh <PATCH> "reason"
```
`umbra-reset-red.sh` lives in `/home/nikit/umbra_deliverables/` (MAX_PER_DAY=2,
audit -> `red_counter_reset.log`). The agent must NEVER bypass, weaken, or
delete the gate. At the ceiling (2 reds) -> STOP + escalate to the human.

---

## v8.6.1 — enforcement hardening (D1 proof-layer H4, D2 real-guard H5, D3 flavored-compile H2)

No contract-semantics change. Three enforcement-fidelity fixes found in the #161 (f7b50bb) bundle:

### D1 — proof/source_grep.txt must not lie (H4 at the proof layer)
The regression-grep proof artifact no longer labels a section "MUST be EMPTY" / "should show EMPTY"
when it is routinely non-empty on green. Removed-symbols checks now list a symbol ONLY if it is a
DANGLING reference (used ≥1 time AND defined 0 times). A symbol that is both defined AND used
(e.g. `openUmbraLockScreenCallPerm`) appears in an INFORMATIONAL section, not under a MUST-be-EMPTY
header. Audit checkH4b: a line matching `/MUST be EMPTY|should show EMPTY/i` may be followed ONLY
by the `(EMPTY — correct)` sentinel or a new section header — any other content = AUDIT FAIL.

### D2 — ci_gate_proof.txt must cite REAL step conditions (H5 anti-self-reference)
The guard evidence is now captured by `awk` locating the actual YAML steps (Build, §7-increment)
and printing their `if:` lines — NOT by `grep -n` (which could match the grep command itself).
Audit checkH5: each guard line must match `^\s*if:\s` (a real YAML if: line) and must NOT contain
`grep`/`head`/`awk` (self-reference). Both guards must be present as real `if:` conditions.

### D3 — compile-gate must compile the SHIPPED build type, never silently fall back (H2)
The dead `for cand in Afat Debug` flavor-discovery loop is replaced with a build-type-based
resolution: the build runs `TMessagesProj:assembleRelease`, so the compile-only task is
`TMessagesProj:compileReleaseJavaWithJavac` (NagramX has NO product flavors — only build types).
If the buildType cannot be resolved, FAIL LOUDLY as COMPILE-GATE MISCONFIG (never silently compile
a substitute). The RESOLVED task name is recorded in ci_gate_proof.txt (`resolved_task = ...`).
Anti-hang preserved exactly: step `timeout-minutes: 30`, shell `timeout 25m`, `--no-daemon
-Dorg.gradle.daemon=false`, job `timeout-minutes: 60`.

### TODO (deferred to a later change): AUDIT-MISCONFIG reclassification
Currently, an audit-script failure (e.g. checkH5 false-firing due to a generator bug) counts
as a §7 red. A future change should reclassify audit-script failures as `AUDIT-MISCONFIG`
(outside the §7 ceiling, like `COMPILE-FAIL`), so that a proof-generator bug does not burn
the §7 ceiling. This is noted here as a TODO — do NOT implement in this commit.
