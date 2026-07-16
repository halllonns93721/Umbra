# Umbra — worklog

---
Task ID: infra-v8.6.1-enforcement-fidelity
Agent: Z.ai Code (main session)
Task: INFRA v8.6.1 — D1 (proof-layer H4), D2 (real-guard H5), D3 (flavored-compile H2). No contract-semantics change.

Work Log:
- RECON: confirmed #161 (f7b50bb) bundle defects D1/D2/D3 from job log. All three verified.
- D1: reworked source_grep.txt generation — DANGLING-ref detection (used && defined==0). Legitimate symbols (openUmbraLockScreenCallPerm) moved to INFORMATIONAL section. Relabeled "MUST be EMPTY" sections to not include the brand string in the header (Настройках N in header was self-matching check12). Added checkH4b: a MUST-be-EMPTY line may be followed ONLY by (EMPTY — correct) or a new section header.
- D2: replaced grep-based ci_gate_proof guard capture with awk-based real-YAML-if extraction. The Build step guard and §7-increment guard are now captured by awk finding the actual step names and printing their `if:` lines. Hardened checkH5: each guard must match ^\s*if:\s and must NOT contain grep/head/awk.
- D3: RECON found NagramX has NO productFlavors (only buildTypes debug/staging/release). The "shipped flavor is Afat" premise was wrong. Replaced the dead Afat/Debug discovery loop with build-type resolution: assembleRelease -> compileReleaseJavaWithJavac. FAIL LOUDLY as COMPILE-GATE MISCONFIG if buildType can't be resolved. RESOLVED_TASK exported to GITHUB_ENV and recorded in ci_gate_proof.txt.
- Cheap wins: runner_pack_step_log header v8.4 -> v8.6.1; COMPILE-FAIL diagnostic now tails the real javac text log.
- Self-test: 4 new fixtures (D1-nonempty, D1-dangling, D2-grep-command, D2-real-if). Fixed base_tree source_grep + ci_gate_proof to match new format. 24/24 pass.
- AGENTS.md: UNTOUCHED (verified sha256 2d274f81... == v8.6 canon).
- ci/UMBRA_REPORT_SPEC.md: added v8.6.1 note (D1/D2/D3).

Stage Summary:
- Forward commit on top of f7b50bb. INFRA only — no app source/patches/signing/build.gradle/AGENTS.md touched.
- Pre-flight: 24/24 self-test, YAML valid (29 steps), AGENTS.md byte-identical.
- Awaiting push + CI.
