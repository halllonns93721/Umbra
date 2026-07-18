#!/usr/bin/env bash
# ci/umbra_report_audit_selftest.sh — v8.4 fixtures.
#   3 original known-bad (a,b,c) + D1 prose/value (d,e) + E2/E3/E4 (f,g,h)
#   + 5 new v8.4 fixtures: F1 meta-check, F3 forbidden name, F4 _work path,
#     F6 padded-empty diff, F7 orphan patch.
set -euo pipefail
export LC_ALL=C.UTF-8

AUDIT="$(cd "$(dirname "$0")" && pwd)/umbra_report_audit.sh"
REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMPDIR="$(mktemp -d)"
trap 'rm -rf "$TMPDIR"' EXIT
PASS=0; FAIL=0

run_fixture() {
    local name="$1" dir="$2" expect_pass="${3:-false}"
    if bash "$AUDIT" "$dir" "$REPO_ROOT" >/dev/null 2>&1; then
        if [ "$expect_pass" = "true" ]; then echo "SELF-TEST OK: $name"; PASS=$((PASS+1))
        else echo "SELF-TEST FAIL: $name — passed on KNOWN-BAD"; FAIL=$((FAIL+1)); fi
    else
        if [ "$expect_pass" = "true" ]; then echo "SELF-TEST FAIL: $name — failed on KNOWN-GOOD"; FAIL=$((FAIL+1))
        else echo "SELF-TEST OK: $name"; PASS=$((PASS+1)); fi
    fi
}

# F1 meta-check: runs the --verify mode (the SEPARATE verifier) against a pre-built
# audit_result.txt. expect_pass=false => verifier MUST reject (exit 1).
run_fixture_verify() {
    local name="$1" dir="$2" expect_pass="${3:-false}"
    if bash "$AUDIT" --verify "$dir" >/dev/null 2>&1; then
        if [ "$expect_pass" = "true" ]; then echo "SELF-TEST OK: $name"; PASS=$((PASS+1))
        else echo "SELF-TEST FAIL: $name — verifier passed on KNOWN-BAD"; FAIL=$((FAIL+1)); fi
    else
        if [ "$expect_pass" = "true" ]; then echo "SELF-TEST FAIL: $name — verifier failed on KNOWN-GOOD"; FAIL=$((FAIL+1))
        else echo "SELF-TEST OK: $name"; PASS=$((PASS+1)); fi
    fi
}

make_base_tree() {
    local dir="$1"
    mkdir -p "$dir/proof" "$dir/patches"
    cat > "$dir/01_summary.json" <<'EOF'
{
  "patch_number": 94,
  "patch_name": "test_patch",
  "phase": "infra_v8.6_test",
  "commit": "abcdef1234567890abcdef1234567890abcdef12",
  "commit_short": "abcdef1",
  "branch": "rebrand/umbra",
  "ci_run_id": "123",
  "ci_run_url": "https://github.com/test/test/actions/runs/123",
  "run_number": "1",
  "version_code": "1255",
  "version_name": "12.8.1",
  "package": "one.umbra.app",
  "apk_sha256": "deadbeef",
  "apk_filename": "umbra-v12.8.1-1255-arm64-v8a.apk",
  "signing": {"scheme_v2": true, "cert_sha256": "49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb", "key_algo": "RSA", "key_bits": 4096},
  "tasks": [{"id": 1, "desc": "test_patch infra compile-gate audit work", "expected_edits": 1, "applied_edits": 1}]
}
EOF
    # Narrative carries a real "CI run:" line with run_number (#1) — F7b.
    printf 'Report for commit abcdef1 run 1.\nCI run: #1 — https://github.com/test/test/actions/runs/123\nCommit: abcdef1 (abcdef1234567890abcdef1234567890abcdef12)\n' > "$dir/00_REPORT.txt"
    printf 'Reply for commit abcdef1 run 1.\nCI run: #1 — https://github.com/test/test/actions/runs/123\nCommit: abcdef1 (abcdef1234567890abcdef1234567890abcdef12)\n' > "$dir/00_CHAT_REPLY.txt"
    echo "Worklog for run 1." > "$dir/worklog.md"
    # apk_sha256.txt uses the CANONICAL filename (F3).
    echo "deadbeef  umbra-v12.8.1-1255-arm64-v8a.apk" > "$dir/proof/apk_sha256.txt"
    echo "Verified using v2 scheme (APK Signature Scheme v2): true" > "$dir/proof/apksigner_aapt_proof.txt"
    echo "49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb" >> "$dir/proof/apksigner_aapt_proof.txt"
    # apply_all_diff.txt has a REAL PATCH_MAX introduction diff section (F6).
    cat > "$dir/proof/apply_all_diff.txt" <<'EOF'
=== PATCH_MAX introduction diff: test_patch ===
--- git log --oneline for patches/rebrand/test_patch.py ---
abc1234 add test_patch
--- git show abc1234 -- patches/rebrand/test_patch.py ---
diff --git a/patches/rebrand/test_patch.py b/patches/rebrand/test_patch.py
new file mode 100644
index 0000000..abc1234
--- /dev/null
+++ b/patches/rebrand/test_patch.py
@@ -0,0 +1,5 @@
+line1
+line2
+line3
+line4
+line5
=== END PATCH_MAX introduction diff ===
=== apply_all.sh patch order ===
echo test
EOF
    # source_grep.txt: D1 format — MUST-be-EMPTY sections use the (EMPTY — correct) sentinel.
    cat > "$dir/proof/source_grep.txt" <<'SGEOF'
=== PATCH_MAX: test_patch ===
=== regression grep — DANGLING-ref detection (H4/D1) ===
--- removed-symbols check (MUST be EMPTY: these symbols were removed by patch 93) ---
(EMPTY — correct)
--- brand leftover check (MUST be EMPTY: rebranded by patch 94) ---
(EMPTY — correct)
=== INFORMATIONAL: legitimately-defined-and-used Umbra symbols (NOT a regression) ===
test_patch
SGEOF
    echo "test_patch" > "$dir/proof/post_apply_code_regions.txt"
    # runner_pack_step_log.txt "Resolved APK" is under umbra_deliverables/<NNN>/ (F4).
    printf '=== Pack step runner log (v8.6) ===\nResolved APK (THIS run): /home/nikit/umbra_deliverables/001/umbra-v12.8.1-1255-arm64-v8a.apk\nAPK sha256: deadbeef\n' > "$dir/proof/runner_pack_step_log.txt"
    # H5/D2: ci_gate_proof.txt — REAL YAML if: lines (not grep commands), RESOLVED_TASK.
    cat > "$dir/proof/ci_gate_proof.txt" <<'CGEOF'
=== ci_gate_proof.txt (H5: compile-gate wiring) ===
      - name: Umbra compile-gate (runner-only, outside §7 ceiling, anti-hang)
        id: compile-gate
        timeout-minutes: 30
        run: |
          timeout 25m ./gradlew TMessagesProj:compileReleaseJavaWithJavac --no-daemon -Dorg.gradle.daemon=false
=== compile-gate outcome (this run) ===
steps.compile-gate.outcome = success
=== RESOLVED compile task (D3) ===
resolved_task = TMessagesProj:compileReleaseJavaWithJavac
=== Build step guard (real YAML if: line on the Build arm64-v8a release step) ===
        if: steps.compile-gate.outcome == 'success'
=== §7 increment guard (real YAML if: line on the §7 increment step) ===
        if: failure() && steps.compile-gate.outcome == 'success'
CGEOF
    # audit_result.txt is NOT created here — the audit no longer reads it (F2).
    echo "echo test" > "$dir/patches/apply_all.sh"
    # v8.7 E1: a valid evidence table at proof/evidence_table.md (so base tree passes E1).
    cat > "$dir/proof/evidence_table.md" <<'ETEOF'
# Evidence table (v8.7 E1)

| Claim | Status | Evidence (path + verbatim quote / cmd+output) | Artifact identity |
|---|---|---|---|
| compile-gate wired | CONFIRMED | `grep -n 'id: compile-gate' .github/workflows/build.yml` returns L509 | repo@56766f3 |
| APK signed v2 | CONFIRMED | proof/apksigner_aapt_proof.txt: "Verified using v2 scheme (APK Signature Scheme v2): true" | sha256 deadbeef |
| patch ceiling | INFERRED | ls patches/rebrand/ shows 103 as highest | — |
ETEOF
    # v8.7 patch 108: evidence_gate_proof.txt MUST be present + non-empty (E3b check).
    echo "=== evidence_gate_proof.txt (fixture) ===" > "$dir/proof/evidence_gate_proof.txt"
    echo "EVIDENCE-GATE: PASS (fixture)" >> "$dir/proof/evidence_gate_proof.txt"
    # v8.7 patch 108: H3-memo — narratives MUST match 01_summary.json verCode/patch.
    # Base summary has patch_number=94, version_code=1255. Narratives must mention 1255 + patch 94.
    printf 'Report for commit abcdef1 run 1.\nCI run: #1 — https://github.com/test/test/actions/runs/123\nPatch 94 test_patch. verCode 1255.\nCommit: abcdef1 (abcdef1234567890abcdef1234567890abcdef12)\n' > "$dir/00_REPORT.txt"
    printf 'Reply for commit abcdef1 run 1.\nCI run: #1 — https://github.com/test/test/actions/runs/123\nPatch 94 test_patch. verCode 1255.\nCommit: abcdef1 (abcdef1234567890abcdef1234567890abcdef12)\n' > "$dir/00_CHAT_REPLY.txt"
    printf 'Worklog for run 1. Patch 94 test_patch. verCode 1255.\n' > "$dir/worklog.md"
}

# (a) missing-comma JSON
make_base_tree "$TMPDIR/a"; echo '{"phase": "test" "commit": "abc"}' > "$TMPDIR/a/01_summary.json"
run_fixture "missing-comma-JSON" "$TMPDIR/a"

# (b) extra junk file
make_base_tree "$TMPDIR/b"; mkdir -p "$TMPDIR/b/ci/artifacts"; echo "junk" > "$TMPDIR/b/ci/artifacts/APK_LOCATION.txt"
run_fixture "extra-junk-file" "$TMPDIR/b"

# (c) bare placeholder in narrative
make_base_tree "$TMPDIR/c"; echo "Commit: <fill from git>" > "$TMPDIR/c/00_REPORT.txt"
run_fixture "bare-placeholder" "$TMPDIR/c"

# (d) prose with tokens passes (D1)
make_base_tree "$TMPDIR/d"
cat > "$TMPDIR/d/00_REPORT.txt" <<'EOF'
Report for commit abcdef1 run 1.
CI run: #1 — https://github.com/test/test/actions/runs/123
This describes the <fill placeholder bug and PARSE_FAIL and infra_v7 and TODO/FIXME.
EOF
run_fixture "prose-with-tokens" "$TMPDIR/d" "true"

# (e) value-level placeholder fails (D1)
make_base_tree "$TMPDIR/e"
python3 -c 'import json; d=json.load(open("'$TMPDIR'/e/01_summary.json")); d["commit"]="<fill me>"; json.dump(d,open("'$TMPDIR'/e/01_summary.json","w"),indent=2)'
run_fixture "value-placeholder" "$TMPDIR/e"

# (f) E2: non-canonical apk_filename
make_base_tree "$TMPDIR/f"
python3 -c 'import json; d=json.load(open("'$TMPDIR'/f/01_summary.json")); d["apk_filename"]="NagramX-v12.8.1(1255)-arm64-v8a.apk"; json.dump(d,open("'$TMPDIR'/f/01_summary.json","w"),indent=2)'
run_fixture "E2-non-canonical-apk-name" "$TMPDIR/f"

# (g) E3: narrative containing "filled at enrich time"
make_base_tree "$TMPDIR/g"
printf 'Commit: filled at enrich time.\nCI run: #1 — https://github.com/test/test/actions/runs/123\n' > "$TMPDIR/g/00_REPORT.txt"
run_fixture "E3-unfilled-narrative" "$TMPDIR/g"

# (h) E4: accreted footnote
make_base_tree "$TMPDIR/h"
printf 'Report for commit abcdef1 run 1.\nCI run: #1 — https://github.com/test/test/actions/runs/123\nFix: removed junk file.\n' >> "$TMPDIR/h/00_REPORT.txt"
run_fixture "E4-accreted-footnote" "$TMPDIR/h"

# (i) F1 meta-check: a GOOD bundle (passes audit) BUT audit_result.txt contains
# "AUDIT FAIL" — the --verify verifier MUST reject it (dishonest green forbidden).
make_base_tree "$TMPDIR/i"
mkdir -p "$TMPDIR/i/proof"
echo "AUDIT FAIL: checkE5: stale leftover from a prior red run" > "$TMPDIR/i/proof/audit_result.txt"
run_fixture_verify "F1-meta-AUDIT-FAIL-in-result" "$TMPDIR/i"

# (j) F1 meta-check GOOD: audit_result.txt = REPORT_AUDIT_OK — verifier passes.
make_base_tree "$TMPDIR/j"
mkdir -p "$TMPDIR/j/proof"
echo "REPORT_AUDIT_OK" > "$TMPDIR/j/proof/audit_result.txt"
run_fixture_verify "F1-meta-good" "$TMPDIR/j" "true"

# (k) F3: forbidden brand name in a proof/*.txt (not only JSON)
make_base_tree "$TMPDIR/k"
printf 'test_patch\nNagramX-v12.8.1(1255)-arm64-v8a.apk found in build output\n' > "$TMPDIR/k/proof/source_grep.txt"
run_fixture "F3-forbidden-name-in-proof" "$TMPDIR/k"

# (l) F4: Resolved APK path under _work/
make_base_tree "$TMPDIR/l"
printf '=== Pack step runner log (v8.4) ===\nResolved APK (THIS run): /home/nikit/actions-runner/_work/MyForkTelegram/MyForkTelegram/extera-src/TMessagesProj/build/outputs/apk/release/NagramX-v12.8.1(1255)-arm64-v8a.apk\nAPK sha256: deadbeef\n' > "$TMPDIR/l/proof/runner_pack_step_log.txt"
run_fixture "F4-resolved-apk-under-work" "$TMPDIR/l"

# (m) F6: apply_all_diff padded with apply_all.sh but PATCH_MAX diff section EMPTY
make_base_tree "$TMPDIR/m"
cat > "$TMPDIR/m/proof/apply_all_diff.txt" <<'EOF'
=== PATCH_MAX introduction diff: test_patch ===
--- git log --oneline for patches/rebrand/test_patch.py ---
abc1234 add test_patch
--- git show abc1234 -- patches/rebrand/test_patch.py ---
=== END PATCH_MAX introduction diff ===
=== apply_all.sh patch order ===
echo test
for step in 01_app_name 02_package_id 04_manifest; do
  script="$PATCH_DIR/${step}.py"
  if [ -f "$script" ]; then
    python3 "$script" "$SRC"
  fi
done
# padding padding padding padding padding padding
EOF
run_fixture "F6-padded-empty-diff" "$TMPDIR/m"

# (n) F7: orphan patch file not referenced by apply_all.sh
make_base_tree "$TMPDIR/n"
echo "# orphan patch" > "$TMPDIR/n/patches/23_text_overlap_fix.py"
run_fixture "F7-orphan-patch" "$TMPDIR/n"

# (o) 1a collision: GREEN audit_result.txt (contains REPORT_AUDIT_OK) + raw
# self-test output with "AUDIT FAIL: checkX" lines in the SEPARATE
# audit_selftest.txt. --verify reads ONLY audit_result.txt → must return OK.
# This proves the self-test's known-bad "AUDIT FAIL" lines cannot false-fail
# an honest green (they live in audit_selftest.txt, which --verify never reads).
make_base_tree "$TMPDIR/o"
mkdir -p "$TMPDIR/o/proof"
cat > "$TMPDIR/o/proof/audit_result.txt" <<'EOF'
=== SEMANTIC AUDIT (v8.4) ===
REPORT_AUDIT_OK
SELFTEST: 15/15 PASS
EOF
# Simulate the raw self-test output (known-bad fixtures print "AUDIT FAIL" in
# the audit they invoke — but the self-test suppresses it; here we simulate a
# future change that leaks it, to PROVE the separation holds).
cat > "$TMPDIR/o/proof/audit_selftest.txt" <<'EOF'
SELF-TEST OK: missing-comma-JSON
SELF-TEST OK: extra-junk-file
AUDIT FAIL: check1: 01_summary.json is not valid JSON
SELF-TEST OK: F3-forbidden-name-in-proof
SELF-TEST RESULTS: 15 passed, 0 failed
EOF
run_fixture_verify "1a-collision-green-audit-selftest-has-AUDIT-FAIL" "$TMPDIR/o" "true"

# (p) H3: tasks[] is a copied/stale list with NO desc referencing PATCH_MAX or v8.6 work.
#     The audit must FAIL (tasks[] does not describe THIS commit).
make_base_tree "$TMPDIR/p"
python3 -c 'import json; d=json.load(open("'$TMPDIR'/p/01_summary.json")); d["tasks"]=[{"id":1,"desc":"unrelated stale task from a prior phase","expected_edits":1,"applied_edits":1}]; json.dump(d,open("'$TMPDIR'/p/01_summary.json","w"),indent=2)'
run_fixture "H3-stale-tasks-no-patchmax" "$TMPDIR/p"

# (q) H4: source_grep.txt contains a "MUST be EMPTY" section that is non-empty
#     because a LEGITIMATE symbol (openUmbraLockScreenCallPerm) is present.
#     This is a doc/proof mismatch — the audit must NOT false-fail on the symbol
#     (it's defined+used), but the workflow should not label it "MUST be EMPTY".
#     Here we test that a legitimately-present symbol does NOT trigger check12
#     (the symbol is NOT one of the removed App-Lock tokens). The base tree
#     already has a clean source_grep; this fixture PASSES (known-good).
make_base_tree "$TMPDIR/q"
printf 'test_patch\nopenUmbraLockScreenCallPerm (defined+used, legitimate)\n' > "$TMPDIR/q/proof/source_grep.txt"
run_fixture "H4-legitimate-symbol-not-regression" "$TMPDIR/q" "true"

# (r) H5: ci_gate_proof.txt MISSING — audit must FAIL.
make_base_tree "$TMPDIR/r"; rm "$TMPDIR/r/proof/ci_gate_proof.txt"
run_fixture "H5-missing-ci-gate-proof" "$TMPDIR/r"

# (s) H5: ci_gate_proof.txt present but MISSING --no-daemon — audit must FAIL.
make_base_tree "$TMPDIR/s"
cat > "$TMPDIR/s/proof/ci_gate_proof.txt" <<'EOF'
id: compile-gate
timeout-minutes: 30
steps.compile-gate.outcome == 'success'
steps.compile-gate.outcome == 'success'
EOF
run_fixture "H5-missing-no-daemon" "$TMPDIR/s"

# (t) H5: ci_gate_proof.txt present but only ONE guard (needs BOTH) — audit must FAIL.
make_base_tree "$TMPDIR/t"
cat > "$TMPDIR/t/proof/ci_gate_proof.txt" <<'EOF'
id: compile-gate
timeout-minutes: 30
--no-daemon
if: steps.compile-gate.outcome == 'success'
EOF
run_fixture "H5-only-one-guard" "$TMPDIR/t"

# (u) D1: source_grep.txt with a non-empty "should show EMPTY" section on green => AUDIT FAIL.
make_base_tree "$TMPDIR/u"
cat > "$TMPDIR/u/proof/source_grep.txt" <<'EOF'
=== regression grep — DANGLING-ref detection (H4/D1) ===
--- removed-symbols check (MUST be EMPTY: these symbols were removed by patch 93) ---
openUmbraLockScreenCallPerm (this line makes the section non-empty = misleading)
EOF
run_fixture "D1-nonempty-must-be-empty" "$TMPDIR/u"

# (v) D1: a truly-dangling symbol (used, never defined) is listed informational and PASSES.
#     (The DANGLING line is in the INFORMATIONAL section, not under a MUST-be-EMPTY header.)
make_base_tree "$TMPDIR/v"
cat > "$TMPDIR/v/proof/source_grep.txt" <<'EOF'
=== regression grep — DANGLING-ref detection (H4/D1) ===
--- removed-symbols check (MUST be EMPTY: these symbols were removed by patch 93) ---
(EMPTY — correct)
=== INFORMATIONAL: legitimately-defined-and-used Umbra symbols (NOT a regression) ===
test_patch
EOF
run_fixture "D1-dangling-informational-pass" "$TMPDIR/v" "true"

# (w) D2: ci_gate_proof.txt whose §7-guard evidence is a grep-command line (not if:) => AUDIT FAIL.
make_base_tree "$TMPDIR/w"
cat > "$TMPDIR/w/proof/ci_gate_proof.txt" <<'EOF'
id: compile-gate
timeout-minutes: 30
--no-daemon
=== Build step guard ===
        if: steps.compile-gate.outcome == 'success'
=== §7 increment guard ===
grep -n "if: failure() && steps.compile-gate.outcome == 'success'" build.yml | head -1
EOF
run_fixture "D2-guard-is-grep-command" "$TMPDIR/w"

# (x) D2: guard evidence that is a real if: line => PASS (already covered by base_tree, but
#        add an explicit fixture where BOTH guards are real if: lines).
make_base_tree "$TMPDIR/x"
cat > "$TMPDIR/x/proof/ci_gate_proof.txt" <<'EOF'
id: compile-gate
timeout-minutes: 30
--no-daemon
=== Build step guard ===
        if: steps.compile-gate.outcome == 'success'
=== §7 increment guard ===
        if: failure() && steps.compile-gate.outcome == 'success'
EOF
run_fixture "D2-both-guards-real-if" "$TMPDIR/x" "true"

# (y) D2: ci_gate_proof.txt whose guard evidence is a COMMENT line (starts with #)
# containing the outcome string => checkH5 must FAIL (the guard is not a real if: line).
make_base_tree "$TMPDIR/y"
cat > "$TMPDIR/y/proof/ci_gate_proof.txt" <<'EOF'
id: compile-gate
timeout-minutes: 30
--no-daemon
=== Build step guard ===
        if: steps.compile-gate.outcome == 'success'
=== increment guard ===
# steps.compile-gate.outcome == 'success'). §7 counts only post-compile
EOF
run_fixture "D2-guard-is-comment-line" "$TMPDIR/y"

# (z) F7a 3-digit regression: a 3-digit patch (100) that IS referenced in apply_all.sh
#     must NOT be flagged orphan. Base tree apply_all.sh has no 3-digit refs, so add one.
make_base_tree "$TMPDIR/z"
echo "# 3-digit referenced patch" > "$TMPDIR/z/patches/100_test_patch.py"
# Add 100 to apply_all.sh so it IS referenced.
echo '  100_test_patch \' >> "$TMPDIR/z/patches/apply_all.sh"
run_fixture "F7a-3digit-referenced-not-orphan" "$TMPDIR/z" "true"

# (aa) F7a 3-digit orphan: a 3-digit patch (101) that is NOT referenced → AUDIT FAIL.
make_base_tree "$TMPDIR/aa"
echo "# 3-digit orphan patch" > "$TMPDIR/aa/patches/101_orphan_patch.py"
run_fixture "F7a-3digit-orphan-flagged" "$TMPDIR/aa"

# (bb) v8.7 E1 good: a fresh base tree with a valid evidence_table.md → PASS.
make_base_tree "$TMPDIR/bb"
run_fixture "E1-good-evidence-table" "$TMPDIR/bb" "true"

# (cc) v8.7 E1b: a CONFIRMED row with empty/placeholder Evidence → AUDIT-MISCONFIG.
make_base_tree "$TMPDIR/cc"
cat > "$TMPDIR/cc/proof/evidence_table.md" <<'EOF'
| Claim | Status | Evidence (path + verbatim quote / cmd+output) | Artifact identity |
|---|---|---|---|
| compile-gate wired | CONFIRMED | — | repo@56766f3 |
EOF
run_fixture "E1b-confirmed-no-evidence" "$TMPDIR/cc"

# (dd) v8.7 E1c: an artifact claim with no identity → AUDIT-MISCONFIG.
make_base_tree "$TMPDIR/dd"
cat > "$TMPDIR/dd/proof/evidence_table.md" <<'EOF'
| Claim | Status | Evidence (path + verbatim quote / cmd+output) | Artifact identity |
|---|---|---|---|
| the AAR is 16KB-aligned | CONFIRMED | readelf -l libam-go.so shows LOAD align 0x4000 | — |
EOF
run_fixture "E1c-artifact-no-identity" "$TMPDIR/dd"

# (ee) v8.7 E1d: prose declares CONFIRMED but NO evidence table → AUDIT-MISCONFIG.
make_base_tree "$TMPDIR/ee"
rm -f "$TMPDIR/ee/proof/evidence_table.md"
# 00_REPORT.txt already contains "CONFIRMED" in its evidence-table-less prose? The base
# tree's 00_REPORT.txt does NOT say CONFIRMED, so add it to trigger E1d.
printf 'Report for commit abcdef1 run 1.\nCI run: #1 — https://github.com/test/test/actions/runs/123\nThe compile-gate is CONFIRMED present.\n' > "$TMPDIR/ee/00_REPORT.txt"
run_fixture "E1d-prose-confirmed-no-table" "$TMPDIR/ee"

# (ff) v8.7 E1a: invalid Status enum → AUDIT-MISCONFIG.
make_base_tree "$TMPDIR/ff"
cat > "$TMPDIR/ff/proof/evidence_table.md" <<'EOF'
| Claim | Status | Evidence (path + verbatim quote / cmd+output) | Artifact identity |
|---|---|---|---|
| compile-gate wired | PROVEN | grep -n 'id: compile-gate' build.yml returns L509 | repo@56766f3 |
EOF
run_fixture "E1a-invalid-status" "$TMPDIR/ff"

# (gg) v8.7 patch 108: missing proof/evidence_table.md in bundle → AUDIT FAIL (E3a).
make_base_tree "$TMPDIR/gg"; rm -f "$TMPDIR/gg/proof/evidence_table.md"
run_fixture "E3a-missing-evidence-table" "$TMPDIR/gg"

# (hh) v8.7 patch 108: empty proof/evidence_gate_proof.txt → AUDIT FAIL (E3b).
make_base_tree "$TMPDIR/hh"; : > "$TMPDIR/hh/proof/evidence_gate_proof.txt"
run_fixture "E3b-empty-evidence-gate-proof" "$TMPDIR/hh"

# (ii) v8.7 patch 108: memo verCode mismatch (1263 in memo vs 1255 in summary) → AUDIT FAIL.
make_base_tree "$TMPDIR/ii"
printf 'Report for commit abcdef1 run 1.\nCI run: #1 — https://github.com/test/test/actions/runs/123\nPatch 94 test_patch. verCode 1263 (WRONG).\nCommit: abcdef1 (abcdef1234567890abcdef1234567890abcdef12)\n' > "$TMPDIR/ii/00_REPORT.txt"
run_fixture "H3memo-verCode-mismatch" "$TMPDIR/ii"

# (jj) v8.7 patch 108: memo patch mismatch (patch 103 in memo vs 94 in summary) → AUDIT FAIL.
make_base_tree "$TMPDIR/jj"
printf 'Report for commit abcdef1 run 1.\nCI run: #1 — https://github.com/test/test/actions/runs/123\nPatch 103 wrong_patch. verCode 1255.\nCommit: abcdef1 (abcdef1234567890abcdef1234567890abcdef12)\n' > "$TMPDIR/jj/00_REPORT.txt"
run_fixture "H3memo-patch-mismatch" "$TMPDIR/jj"

echo; echo "SELF-TEST RESULTS: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ] || exit 1
