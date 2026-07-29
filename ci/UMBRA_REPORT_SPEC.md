# UMBRA_REPORT_SPEC.md — Canonical Report Audit Contract

This document defines the 14 semantic checks that the report audit (`ci/umbra_report_audit.sh`) enforces on every packed report tree, PLUS the v8.6 (H1–H5), v8.6.1 (D1–D3), and v8.7 (E1–E2) delta checks. The audit runs locally (pre-flight, §6) AND on the runner (before the zip is written). It prints `REPORT_AUDIT_OK` only if ALL checks pass.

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
proof/evidence_gate_proof.txt
proof/evidence_table.md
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
**RESOLVED by v8.7** (patch 104-108). Audit-script failures in the evidence-gate are now
class `AUDIT-MISCONFIG` (outside the §7 ceiling, like `COMPILE-FAIL`), implemented via the
`&& steps.evidence-gate.outcome != 'failure'` clause on the §7-increment guard. The
evidence-gate has NO `continue-on-error` (a real AUDIT-MISCONFIG FAILS the job = teeth),
but the §7-exclusion clause prevents it from burning a §7 red.

---

## v8.7 Delta (E1–E2 + SANDBOX DRIFT GUARD) — **BLESSED** (extends v8.6.1)

**Blessed state:** byte-verified + device-verified on patch 108, run #193, commit `5975b31`.
dir 024: APK `umbra-v12.9.0-1264-arm64-v8a.apk` (sha256 `e0163de5…d949e`), cert
`49394ff6…5188d7fb` (v2 RSA-4096), verCode 1264, versionName 12.9.0, package
`one.umbra.app`. Bundle contains non-empty `evidence_table.md` (1729B) +
`evidence_gate_proof.txt` (2901B) in `proof/`. Audit REPORT_AUDIT_OK + selftest 36/36.
§7 counter = 0. Device: Tecno Pova 5 (Android 14/HiOS) — App Lock / View History / VoIP
notification all working, no regressions.

Appended on top of v8.1–v8.6.1. The v8.4 checks (1–14), v8.6 (H1–H5), and v8.6.1
(D1–D3) are unchanged. v8.7 adds the Evidence-First evidence-table gate (E1), the
sha256-pin helper (E2), and mirrors the SANDBOX DRIFT GUARD canon into AGENTS.md.

### E1 — Evidence-First evidence-table gate (class AUDIT-MISCONFIG, outside §7)

Every recon/verification report MUST include an evidence table with EXACTLY these
columns:

```
| Claim | Status | Evidence (path + verbatim quote / cmd+output) | Artifact identity |
```

Validation rules the audit (`ci/umbra_report_audit.sh` checkE1/checkE2) enforces:

- **E1a — Status enum.** Every row's `Status` ∈ {`CONFIRMED`, `INFERRED`, `UNVERIFIED`}.
- **E1b — CONFIRMED requires inline evidence.** Any row with `Status=CONFIRMED` but
  empty/placeholder `Evidence` (no verbatim quote AND no `cmd+output`) =>
  `AUDIT-MISCONFIG`.
- **E1c — Artifact identity mandatory.** Any row that names a binary artifact but has
  no `Artifact identity` (a `repo@commit` ref OR a sha256 pin) => `AUDIT-MISCONFIG`.
- **E1d — Prose CONFIRMED requires a table.** A report that declares any `CONFIRMED`
  result in prose (00_REPORT.txt / 00_CHAT_REPLY.txt) but has NO evidence table =>
  `AUDIT-MISCONFIG`.

An `AUDIT-MISCONFIG` is OUTSIDE the §7 ceiling (same exclusion class as `COMPILE-FAIL`):
it MUST NOT increment the §7 red counter. The §7-increment guard is:
`if: failure() && steps.compile-gate.outcome == 'success' && steps.evidence-gate.outcome != 'failure'`
— the `!= 'failure'` clause excludes AUDIT-MISCONFIG from §7. The evidence-gate step has
**NO `continue-on-error`** — a real AUDIT-MISCONFIG FAILS the job (teeth), but the
§7-exclusion clause prevents it from burning a §7 red.

**Final implementation (patches 104-108, blessed):**
- **Order:** generate `evidence_table.md` → evidence-gate (no continue-on-error) → Pack.
  The Pack step runs AFTER the gate so proof files land in the bundle.
- **Generator:** `ci/umbra_generate_evidence_table.sh` produces `proof/evidence_table.md`
  from REAL build/audit data (commit, verCode from build.gradle, versionName from
  gradle.properties, apk sha256, cert, compile-gate outcome). The gate calls
  `ci/umbra_report_audit.sh --evidence-gate` (single source of truth).
- **Evidence-in-bundle (patch 108, checkE3a/E3b):** `proof/evidence_table.md` +
  `proof/evidence_gate_proof.txt` MUST be physically present + non-empty in the DELIVERED
  bundle. The Pack step (`ci/umbra_pack_report.sh`) hard-FAILs if either is missing/empty
  (no `|| true` masking).
- **Memo freshness (patch 108, checkH3memo):** `00_REPORT.txt` / `00_CHAT_REPLY.txt` /
  `worklog.md` verCode + patch number MUST match `01_summary.json`. The enrich step
  (`ci/umbra_report/enrich_summary.py`) FULLY OVERWRITES the narratives with THIS commit's
  data (no stale body from a prior patch).
- **Base pin:** `fork.meta` `FORK_SHA=80c60404` (frozen APP_VERSION_NAME=12.9.0, NOT live
  tip of dev). verCode 1264 (patch 106 bumped 1263→1264 to kill the collision).
- **Pack extract (patch 107):** Pack step logic extracted to `ci/umbra_pack_report.sh` to
  stay under GitHub's 21000-char expression limit. `ci/umbra_check_expr_length.sh` measures
  `run:` block scalars RAW (with YAML indentation — the value GitHub counts).
- **Self-test:** 36 fixtures (32 original + 4 new: E3a missing evidence_table, E3b empty
  evidence_gate_proof, H3memo verCode mismatch, H3memo patch mismatch).

### E2 — sha256 pinning for binary artifacts (helper)

`ci/umbra_pin_sha256.sh` computes the sha256 of a file or URL and prints
`sha256  <identity>` (the `sha256sum`-compatible format). Used to pin external binary
artifacts referenced by a report (coordinate+URL is NOT enough — a sha256 is required
to call an artifact `CONFIRMED`, per AGENTS.md rule 13). First real consumer: the
`com.zaneschepke:amneziawg-android:2.3.7` AAR in Auto-Bypass Phase B.

### SANDBOX DRIFT GUARD (mirrored in AGENTS.md §10)

The per-session preflight (restore auth → fetch → verify tree → backup branch) is
mirrored into AGENTS.md §10 so a fresh sandbox session reads it without needing origin
access first. See AGENTS.md §10 for the full text. The authoritative copy lives in
AGENTS.md on origin; updates go to origin first, then re-sync here.

---

## v9.6 Delta — HR-19 CI cost-gating: device-test diff-path gate (ACTIVE)

Mirrors Notion Constitution **HR-19** (and AGENTS.md §3 rule 15). First unit of the CI
cost-optimization track. NO report-audit contract change — this is a workflow-runtime cost
gate on the `Umbra device test` step; the 14 checks (1–14), v8.6 (H1–H5), v8.6.1 (D1–D3),
and v8.7 (E1–E2) are all unchanged.

**Rule.** On a `push` event, the device-test step decides RUN vs SKIP from the pushed diff
`${{ github.event.before }}..${{ github.sha }}`:
- **SKIP** (`exit 0`, non-fatal) when the diff touches NEITHER `patches/rebrand/**` NOR
  `fork.meta`. Rationale: the applied APP tree is byte-identical, so device-test coverage
  is unchanged — a skipped run == the same zero coverage delta as an unchanged tree.
- **RUN** when `patches/rebrand/**` OR `fork.meta` changed (app-affecting).
- **RUN CONSERVATIVELY** on any unknown/degenerate diff: new branch or force-push
  (`before` all-zero / unavailable), empty diff, or a non-`push` event.

**Never weakens a gate (§3.10 / AGENTS.md rule 10).** Compile-gate, evidence-gate, build,
sign, deliver, and the runner-owned §7 red-counter are untouched. Only the device-test step
(already `continue-on-error: true`, timeout 25m) is skipped, and only for CI/workflow/docs/
script-only pushes. Savings ≈ 3–4 min/run (device-test is the single largest CI step).

**Landed + self-validated.** `.github/workflows/build.yml`, commit `cd03d49` (only file
changed). Build #259 (run 30471651225) green; the device-test job logged
`##[notice]Device test SKIPPED (HR-19 diff-path gate) — this push touches no app-affecting
paths (CI/workflow/docs/scripts only)` over diff `f0b5769..cd03d49`.

**Sibling (landed).** Constitution HR-20 (conditional publish/artifact cost-gating) is
implemented and mirrored below as the v9.7 delta.

---

## v9.7 Delta — HR-20 CI cost-gating: publish/artifact delivery gate (ACTIVE)

Mirrors Notion Constitution **HR-20** (and AGENTS.md §3 rule 16). Second unit of the CI
cost-optimization track. NO report-audit contract change — this is a workflow-runtime cost
gate on delivery-artifact uploads; the 14 checks (1–14), v8.6 (H1–H5), v8.6.1 (D1–D3), v8.7
(E1–E2), and v9.6 (HR-19) are all unchanged.

**Rule.** A `delivery-gate` step (`id: delivery-gate`, `if: always()`, placed between
`Gather binary proof` and `Publish APK to DRAFT release`) computes `deliver ∈ {0,1}`:
- **deliver=1** when the ref is a tag (`startsWith(github.ref, 'refs/tags/')`) OR a manual
  `workflow_dispatch` run with the declared boolean input `publish=true`.
- **deliver=0** otherwise (ordinary branch push / CI / docs / tweak).

The two delivery-upload steps each carry `&& steps.delivery-gate.outputs.deliver == '1'`:
- `Publish APK to DRAFT release` (`softprops/action-gh-release@v2`).
- `Upload proof artifact` (`actions/upload-artifact@v4`, `proof/`, retention 30).
Each SKIP records its reason to `::notice` + `$GITHUB_STEP_SUMMARY`.

**Never weakens a gate (§3.10 / AGENTS.md rule 10).** `Pack Umbra report to runner
deliverables` stays UNCONDITIONAL — the runner/WSL deliverables copy is the delivery source,
so the built APK is always retrievable even when both uploads skip. Compile-gate,
evidence-gate, `Upload report bundle on AUDIT FAIL` (`if: failure()`), the compile-gate
javac-log upload, and `Create GitHub Release (on tags)` are untouched. Build correctness is
proven by compile-gate + evidence-gate independently of any delivery upload. The
`workflow_dispatch` input `publish` (boolean, default false) is declared so the manual
delivery path is reachable (an undeclared `github.event.inputs.publish` is empty on push).

**Landed + self-validated.** `.github/workflows/build.yml`, commit `7e4e47e` (only file
changed, +52/−3). Build #261 (run 30475215938) green on the docs/CI-only push
`c059aae..7e4e47e` (`deliver=0`): `Publish APK to DRAFT release` and `Upload proof artifact`
both `[skipped]` (step-level `if:` → GitHub reports a real `[skipped]`, unlike HR-19's
in-step `exit 0` which always shows `success`), `Pack Umbra report to runner deliverables`
`[success]` (unconditional). Job-log runtime line:
`##[notice]HR-20 delivery gate: SKIP DRAFT-release publish + proof-artifact upload - ordinary
iteration push (…); APK still retrievable from the runner/WSL deliverables copy (Pack step,
unconditional); … no gate weakened (HR-10).` Savings ≈ DRAFT release ~17s + proof-artifact
upload (+ Actions storage quota) per non-delivery run.
