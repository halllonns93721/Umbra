#!/usr/bin/env bash
# ci/umbra_report_audit_selftest.sh — v8.2: 5 fixtures (3 known-bad + 2 D1/D2 acceptance).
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
        if [ "$expect_pass" = "true" ]; then
            echo "SELF-TEST OK: $name — audit correctly passed"
            PASS=$((PASS+1))
        else
            echo "SELF-TEST FAIL: $name — audit passed on a KNOWN-BAD fixture"
            FAIL=$((FAIL+1))
        fi
    else
        if [ "$expect_pass" = "true" ]; then
            echo "SELF-TEST FAIL: $name — audit failed on a KNOWN-GOOD fixture"
            FAIL=$((FAIL+1))
        else
            echo "SELF-TEST OK: $name — audit correctly rejected"
            PASS=$((PASS+1))
        fi
    fi
}

# Helper: create a valid base tree
make_base_tree() {
    local dir="$1"
    mkdir -p "$dir/proof" "$dir/patches"
    cat > "$dir/01_summary.json" <<'EOF'
{
  "patch_number": 94,
  "patch_name": "test_patch",
  "phase": "test_phase",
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
  "signing": {"scheme_v2": true, "cert_sha256": "49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb", "key_algo": "RSA", "key_bits": 4096}
}
EOF
    echo "test content" > "$dir/00_REPORT.txt"
    echo "test content" > "$dir/00_CHAT_REPLY.txt"
    echo "test content" > "$dir/worklog.md"
    echo "deadbeef  test.apk" > "$dir/proof/apk_sha256.txt"
    echo "Verified using v2 scheme (APK Signature Scheme v2): true" > "$dir/proof/apksigner_aapt_proof.txt"
    echo "49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb" >> "$dir/proof/apksigner_aapt_proof.txt"
    echo "test_patch" > "$dir/proof/apply_all_diff.txt"
    echo "test_patch" > "$dir/proof/source_grep.txt"
    echo "test_patch" > "$dir/proof/post_apply_code_regions.txt"
    echo "test content" > "$dir/proof/runner_pack_step_log.txt"
    echo "echo test" > "$dir/patches/apply_all.sh"
}

# --- Fixture (a): JSON with a missing comma (KNOWN-BAD) ---
make_base_tree "$TMPDIR/a"
echo '{"phase": "test" "commit": "abc"}' > "$TMPDIR/a/01_summary.json"
run_fixture "missing-comma-JSON" "$TMPDIR/a"

# --- Fixture (b): tree with an extra junk file (KNOWN-BAD) ---
make_base_tree "$TMPDIR/b"
mkdir -p "$TMPDIR/b/ci/artifacts"
echo "junk" > "$TMPDIR/b/ci/artifacts/APK_LOCATION.txt"
run_fixture "extra-junk-file" "$TMPDIR/b"

# --- Fixture (c): narrative containing <fill as BARE placeholder (KNOWN-BAD) ---
make_base_tree "$TMPDIR/c"
echo "Commit: <fill from git>" > "$TMPDIR/c/00_REPORT.txt"
run_fixture "bare-placeholder-in-narrative" "$TMPDIR/c"

# --- Fixture (d): D1 acceptance — narrative containing tokens as PROSE (KNOWN-GOOD) ---
make_base_tree "$TMPDIR/d"
cat > "$TMPDIR/d/00_REPORT.txt" <<'EOF'
# REPORT — test
This report describes how we fixed the <fill placeholder bug.
We also fixed PARSE_FAIL errors and removed infra_v7 references.
The TODO list includes FIXME items that were resolved.
EOF
run_fixture "prose-with-tokens-passes" "$TMPDIR/d" "true"

# --- Fixture (e): D1 acceptance — 01_summary.json field value is "<fill me>" (KNOWN-BAD) ---
make_base_tree "$TMPDIR/e"
python3 -c '
import json
d = json.load(open("'$TMPDIR'/e/01_summary.json"))
d["commit"] = "<fill me>"
json.dump(d, open("'$TMPDIR'/e/01_summary.json", "w"), indent=2)
'
run_fixture "value-level-placeholder-fails" "$TMPDIR/e"

echo
echo "SELF-TEST RESULTS: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ] || exit 1
