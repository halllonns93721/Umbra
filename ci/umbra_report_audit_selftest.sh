#!/usr/bin/env bash
# ci/umbra_report_audit_selftest.sh — v8.3: 9 fixtures (3 original known-bad + 2 D1/D2 + 4 E1-E8).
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

make_base_tree() {
    local dir="$1"
    mkdir -p "$dir/proof" "$dir/patches"
    cat > "$dir/01_summary.json" <<'EOF'
{
  "patch_number": 94,
  "patch_name": "test_patch",
  "phase": "infra_v8.3_test",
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
  "tasks": [{"id": 1, "desc": "test", "expected_edits": 1, "applied_edits": 1}]
}
EOF
    echo "Report for commit abcdef1 run 1." > "$dir/00_REPORT.txt"
    echo "Reply for commit abcdef1 run 1." > "$dir/00_CHAT_REPLY.txt"
    echo "Worklog for run 1." > "$dir/worklog.md"
    echo "deadbeef  test.apk" > "$dir/proof/apk_sha256.txt"
    echo "Verified using v2 scheme (APK Signature Scheme v2): true" > "$dir/proof/apksigner_aapt_proof.txt"
    echo "49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb" >> "$dir/proof/apksigner_aapt_proof.txt"
    printf 'diff --git a/test b/test\nindex abc..def\ntest_patch\n+line1\n+line2\n+line3\n+line4\n+line5\n+line6\n' > "$dir/proof/apply_all_diff.txt"
    echo "test_patch" > "$dir/proof/source_grep.txt"
    echo "test_patch" > "$dir/proof/post_apply_code_regions.txt"
    echo "test content" > "$dir/proof/runner_pack_step_log.txt"
    echo "REPORT_AUDIT_OK" > "$dir/proof/audit_result.txt"
    echo "echo test" > "$dir/patches/apply_all.sh"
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
echo "Commit: filled at enrich time." > "$TMPDIR/g/00_REPORT.txt"
run_fixture "E3-unfilled-narrative" "$TMPDIR/g"

# (h) E4: accreted footnote
make_base_tree "$TMPDIR/h"
echo "Fix: removed junk file." >> "$TMPDIR/h/00_REPORT.txt"
run_fixture "E4-accreted-footnote" "$TMPDIR/h"

# (i) E5: missing audit_result.txt
make_base_tree "$TMPDIR/i"; rm "$TMPDIR/i/proof/audit_result.txt"
run_fixture "E5-missing-audit-result" "$TMPDIR/i"

echo; echo "SELF-TEST RESULTS: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ] || exit 1
