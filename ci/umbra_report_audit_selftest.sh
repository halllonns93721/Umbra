#!/usr/bin/env bash
# ci/umbra_report_audit_selftest.sh — Feeds 3 KNOWN-BAD fixtures to the audit.
# The audit MUST exit non-zero on each. A checker that never fails is not a checker.
set -euo pipefail
export LC_ALL=C.UTF-8

AUDIT="$(cd "$(dirname "$0")" && pwd)/umbra_report_audit.sh"
TMPDIR="$(mktemp -d)"
trap 'rm -rf "$TMPDIR"' EXIT
PASS=0; FAIL=0

run_fixture() {
    local name="$1" dir="$2"
    if bash "$AUDIT" "$dir" >/dev/null 2>&1; then
        echo "SELF-TEST FAIL: $name — audit passed on a KNOWN-BAD fixture"
        FAIL=$((FAIL+1))
    else
        echo "SELF-TEST OK: $name — audit correctly rejected"
        PASS=$((PASS+1))
    fi
}

# --- Fixture (a): JSON with a missing comma ---
mkdir -p "$TMPDIR/a/proof" "$TMPDIR/a/patches"
echo '{"phase": "test" "commit": "abc"}' > "$TMPDIR/a/01_summary.json"
echo "test content" > "$TMPDIR/a/00_REPORT.txt"
echo "test content" > "$TMPDIR/a/00_CHAT_REPLY.txt"
echo "test content" > "$TMPDIR/a/worklog.md"
cat > "$TMPDIR/a/PLAN.md" <<'EOF'
## 1.1 PROBLEM RESTATEMENT
test
## 1.2 HYPOTHESES
test
## 1.3 KNOWN-FAILURE REGISTER
test
## 1.4 ALTERNATIVES CONSIDERED
test
## 1.5 DEFINITION OF DONE
test
## 1.6 BLAST RADIUS
test
EOF
echo "deadbeef  test.apk" > "$TMPDIR/a/proof/apk_sha256.txt"
echo "Verified using v2 scheme (APK Signature Scheme v2): true" > "$TMPDIR/a/proof/apksigner_aapt_proof.txt"
echo "49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb" >> "$TMPDIR/a/proof/apksigner_aapt_proof.txt"
echo "test" > "$TMPDIR/a/proof/apply_all_diff.txt"
echo "test" > "$TMPDIR/a/proof/source_grep.txt"
echo "test" > "$TMPDIR/a/proof/post_apply_code_regions.txt"
echo "test" > "$TMPDIR/a/proof/runner_pack_step_log.txt"
echo "echo test" > "$TMPDIR/a/patches/apply_all.sh"
run_fixture "missing-comma-JSON" "$TMPDIR/a"

# --- Fixture (b): tree with an extra junk file ---
cp -r "$TMPDIR/a" "$TMPDIR/b"
# Fix the JSON to be valid for this fixture
cat > "$TMPDIR/b/01_summary.json" <<'EOF'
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
# Fix proof files to reference the patch name
echo "test_patch" > "$TMPDIR/b/proof/source_grep.txt"
echo "test_patch" > "$TMPDIR/b/proof/post_apply_code_regions.txt"
echo "test_patch" > "$TMPDIR/b/proof/apply_all_diff.txt"
# Add junk file
mkdir -p "$TMPDIR/b/ci/artifacts"
echo "junk" > "$TMPDIR/b/ci/artifacts/APK_LOCATION.txt"
run_fixture "extra-junk-file" "$TMPDIR/b"

# --- Fixture (c): narrative containing <fill ---
cp -r "$TMPDIR/b" "$TMPDIR/c"
rm -rf "$TMPDIR/c/ci"
echo "Commit: <fill from git after commit>" > "$TMPDIR/c/00_REPORT.txt"
run_fixture "placeholder-in-narrative" "$TMPDIR/c"

echo
echo "SELF-TEST RESULTS: $PASS passed, $FAIL failed"
[ "$FAIL" -eq 0 ] || exit 1
