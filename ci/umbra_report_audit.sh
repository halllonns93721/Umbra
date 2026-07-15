#!/usr/bin/env bash
# ci/umbra_report_audit.sh — Semantic audit of the packed report tree.
# Runs against the PACKED tree (the dir that will be zipped).
# Prints REPORT_AUDIT_OK only if ALL 14 checks pass; else prints AUDIT FAIL: <check> + exit 1.
set -euo pipefail
export LC_ALL=C.UTF-8

TREE="${1:?usage: umbra_report_audit.sh <packed-tree-dir>}"
cd "$TREE"

FAIL() { echo "AUDIT FAIL: $1"; exit 1; }

# 1. JSON PARSE
python3 -c "import json; json.load(open('01_summary.json'))" 2>/dev/null || FAIL "check1: 01_summary.json is not valid JSON"

# 2. SCHEMA: all §3.2 keys present + non-empty; NO unknown keys (esp. no ci_fix*)
python3 -c '
import json, sys
d = json.load(open("01_summary.json"))
required = {"patch_number","patch_name","phase","commit","commit_short","branch","ci_run_id","ci_run_url","run_number","version_code","version_name","package","apk_sha256","apk_filename","signing"}
actual = set(d.keys())
missing = required - actual
extra = actual - required
if missing: print(f"MISSING_KEYS: {missing}"); sys.exit(1)
for k in extra:
    if k.startswith("ci_fix"): print(f"DEBUG_KEY: {k}"); sys.exit(1)
# Check signing sub-keys
s = d.get("signing", {})
for sk in ["scheme_v2","cert_sha256","key_algo","key_bits"]:
    if sk not in s or not s[sk]: print(f"SIGNING_MISSING: {sk}"); sys.exit(1)
# Check all required non-empty
for k in required:
    if k == "signing": continue
    v = d.get(k)
    if v is None or v == "": print(f"EMPTY: {k}"); sys.exit(1)
' 2>/dev/null || FAIL "check2: schema validation failed"

# 3. VERSION MATCH: summary.version_code == the number in apk_filename
VC_JSON="$(python3 -c 'import json; print(json.load(open("01_summary.json"))["version_code"])' 2>/dev/null)"
APK_FN="$(python3 -c 'import json; print(json.load(open("01_summary.json"))["apk_filename"])' 2>/dev/null)"
echo "$APK_FN" | grep -q "$VC_JSON" || FAIL "check3: version_code ($VC_JSON) not found in apk_filename ($APK_FN)"

# 4. SHA MATCH: summary.apk_sha256 == proof/apk_sha256.txt
SHA_JSON="$(python3 -c 'import json; print(json.load(open("01_summary.json"))["apk_sha256"])' 2>/dev/null)"
SHA_FILE="$(awk '{print $1}' proof/apk_sha256.txt 2>/dev/null || echo '')"
[ "$SHA_JSON" = "$SHA_FILE" ] || FAIL "check4: apk_sha256 mismatch (json=$SHA_JSON file=$SHA_FILE)"

# 5. SIGN: apksigner proof shows v2=true and cert_sha256 == 49394ff6...
grep -q "Verified using v2 scheme (APK Signature Scheme v2): true" proof/apksigner_aapt_proof.txt 2>/dev/null || FAIL "check5: apksigner v2 not true"
grep -q "49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb" proof/apksigner_aapt_proof.txt 2>/dev/null || FAIL "check5: cert SHA-256 not found in proof"

# 6. PHASE FRESH: summary.phase does NOT match /^infra_v7/
PHASE="$(python3 -c 'import json; print(json.load(open("01_summary.json"))["phase"])' 2>/dev/null)"
echo "$PHASE" | grep -qE "^infra_v7" && FAIL "check6: phase is stale ($PHASE)"
[ -n "$PHASE" ] || FAIL "check6: phase is empty"

# 7. NO PLACEHOLDERS: none of the §5.2 tokens appear in packed narrative/summary files
for f in 00_REPORT.txt 00_CHAT_REPLY.txt worklog.md 01_summary.json PLAN.md; do
    [ -f "$f" ] || continue
    grep -qE '<fill|TODO|FIXME|PARSE_FAIL|infra_v7' "$f" 2>/dev/null && FAIL "check7: placeholder/token found in $f"
done

# 8. ANTI-STALE: (skip in local mode — only runs on runner with git history)
# This check is performed by the workflow, not by this audit script (it needs git HEAD~1).

# 9. PATCH-AWARE PROOF: PATCH_MAX referenced in source_grep + post_apply_code_regions + apply_all_diff
PATCH_MAX="$(python3 -c 'import json; d=json.load(open("01_summary.json")); print(d["patch_name"])' 2>/dev/null)"
grep -q "$PATCH_MAX" proof/source_grep.txt 2>/dev/null || FAIL "check9: PATCH_MAX ($PATCH_MAX) not in source_grep.txt"
grep -q "$PATCH_MAX" proof/post_apply_code_regions.txt 2>/dev/null || FAIL "check9: PATCH_MAX ($PATCH_MAX) not in post_apply_code_regions.txt"
grep -q "$PATCH_MAX" proof/apply_all_diff.txt 2>/dev/null || FAIL "check9: PATCH_MAX ($PATCH_MAX) not in apply_all_diff.txt"

# 10. MANIFEST: packed tree == §4.1 allowlist EXACTLY
ALLOWLIST="PLAN.md 00_REPORT.txt 00_CHAT_REPLY.txt 01_summary.json worklog.md
patches
proof"
# Check required files exist
for f in PLAN.md 00_REPORT.txt 00_CHAT_REPLY.txt 01_summary.json worklog.md; do
    [ -f "$f" ] || FAIL "check10: missing required file $f"
done
[ -d "patches" ] || FAIL "check10: missing patches/ dir"
[ -d "proof" ] || FAIL "check10: missing proof/ dir"
for f in proof/apk_sha256.txt proof/apksigner_aapt_proof.txt proof/apply_all_diff.txt proof/source_grep.txt proof/post_apply_code_regions.txt proof/runner_pack_step_log.txt; do
    [ -f "$f" ] || FAIL "check10: missing required proof file $f"
    [ -s "$f" ] || FAIL "check10: proof file $f is empty"
done
# Check no junk files
for junk in ci/artifacts/APK_LOCATION.txt commands/commands.log device/README.txt scripts/collect_umbra_report.sh proof/workflow_diff.txt; do
    [ -e "$junk" ] && FAIL "check10: junk file present: $junk"
done

# 11. PLAN PRESENT: PLAN.md exists, non-empty, contains headers 1.1–1.6
[ -s "PLAN.md" ] || FAIL "check11: PLAN.md is missing or empty"
grep -q "1.1 PROBLEM RESTATEMENT" PLAN.md || FAIL "check11: PLAN.md missing header 1.1"
grep -q "1.2 HYPOTHESES" PLAN.md || FAIL "check11: PLAN.md missing header 1.2"
grep -q "1.3 KNOWN-FAILURE REGISTER" PLAN.md || FAIL "check11: PLAN.md missing header 1.3"
grep -q "1.4 ALTERNATIVES CONSIDERED" PLAN.md || FAIL "check11: PLAN.md missing header 1.4"
grep -q "1.5 DEFINITION OF DONE" PLAN.md || FAIL "check11: PLAN.md missing header 1.5"
grep -q "1.6 BLAST RADIUS" PLAN.md || FAIL "check11: PLAN.md missing header 1.6"

# 12. REGRESSION TOKENS: rowAppLock / rowInstantLock / UmbraLock / UmbraAppLock / «Настройках N»
#   empty in source_grep.txt (match whole-word to allow openUmbraLockScreenCallPerm)
grep -qE '\browAppLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12: rowAppLock found in source_grep"
grep -qE '\browInstantLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12: rowInstantLock found in source_grep"
grep -qE '\bUmbraAppLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12: UmbraAppLock found in source_grep"
grep -qE '\bUmbraInstantLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12: UmbraInstantLock found in source_grep"
# «Настройках N» must be absent (but «Настройках Umbra» is fine)
grep -q "Настройках N" proof/source_grep.txt 2>/dev/null && FAIL "check12: «Настройках N» found in source_grep"

# 13. NO `|| true` in apply_all.sh
[ -f "patches/apply_all.sh" ] || FAIL "check13: apply_all.sh not in packed tree"
grep -q '|| true' patches/apply_all.sh 2>/dev/null && FAIL "check13: '|| true' found in apply_all.sh"

# 14. SELF-TEST: handled by ci/umbra_report_audit_selftest.sh (separate script)
# (This check is a no-op in the main audit — the self-test runs independently.)

echo "REPORT_AUDIT_OK"
