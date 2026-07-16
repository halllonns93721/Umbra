# Umbra — worklog

---
Task ID: infra-v8.6-runner-only-compile
Agent: Z.ai Code (main session)
Task: INFRA v8.6 — runner-only compile (H1 retire G1) + anti-hang timeout (H2) + audit tightening (H3-H5).

Work Log:
- Read AGENTS.md (v8.6 canon) + ci/UMBRA_REPORT_SPEC.md. Confirmed state at 6c78a4b (patch 96 green).
- H1: retired G1 (local-compile requirement). Updated spec: compile is RUNNER-ONLY, grep is HINT not gate.
- H2: rewrote compile-gate step in .github/workflows/build.yml:
  - step timeout-minutes:30 + shell `timeout 25m` + `--no-daemon -Dorg.gradle.daemon=false`
  - job timeout-minutes: 90 -> 60
  - flavor discovery (Afat/Debug, fallback compileReleaseJavaWithJavac)
  - on failure: print "COMPILE-GATE FAILED (patch <N>)" + upload javac-log artifact
  - Build step gated on steps.compile-gate.outcome == 'success'
  - §7 increment gated on failure() && steps.compile-gate.outcome == 'success'
- H3: added checkH3 to audit — tasks[] must have >=1 desc referencing PATCH_MAX or v8.6 work. Phase must be infra_v8.6_... (v8.4/v8.5 now stale).
- H4: fixed check12 — word-boundary grep (\browAppLock\b etc.) so openUmbraLockScreenCallPerm (defined+used) does NOT false-match \bUmbraAppLock\b. Documented the DANGLING-vs-defined+used distinction.
- H5: added checkH5 — proof/ci_gate_proof.txt required (id:compile-gate + timeout-minutes + --no-daemon + both outcome guards). Added ci_gate_proof.txt to manifest allowlist. Pack step generates it by extracting the compile-gate block from the workflow via awk.
- Self-test: 5 new fixtures (H3-stale-tasks, H4-legitimate-symbol, H5-missing, H5-no-no-daemon, H5-one-guard). 20/20 pass.
- enrich_summary.py: updated tasks[] to v8.6 (H1-H5 descs) + phase v8.6.
- AGENTS.md: replaced VERBATIM from uploaded canon (sha256 2d274f81...). All 7 required markers present.
- ci/UMBRA_REPORT_SPEC.md: replaced v8.5 block with v8.6 (H1-H5). Added ci_gate_proof.txt to allowlist.

Stage Summary:
- Forward commit on top of 6c78a4b. INFRA only — no app source/patches/signing touched.
- Pre-flight: 20/20 self-test, YAML valid (29 steps, job timeout 60), all guards correct, ci_gate_proof simulation passes checkH5.
- Awaiting push + CI.
