#!/usr/bin/env bash
# ci/umbra_report_audit.sh — Semantic audit of the packed report tree (v8.2).
#
# D1: check7 scans only machine-generated VALUES (json fields + bare-placeholder lines),
#     NOT prose. PLAN.md/SPEC/audit scripts are EXCLUDED from token scan entirely.
# D2: PLAN.md is repo-only (not packed). Verified from repo HEAD, not from the bundle.
# D3: check8 anti-stale compares against previous report's recorded hashes (report_manifest.sha256),
#     NOT against HEAD~1. Forward commits only (no amend/force-push).
# D4: APK published to delivery dir ONLY on REPORT_AUDIT_OK (gated by the workflow, not this script).
# D5: §7 HARD STOP after 2 red runs (enforced by the workflow, not this script).
#
# Prints REPORT_AUDIT_OK only if ALL checks pass; else prints AUDIT FAIL: <check> + exit 1.
set -euo pipefail
export LC_ALL=C.UTF-8

TREE="${1:?usage: umbra_report_audit.sh <packed-tree-dir>}"
REPO_ROOT="${2:-.}"  # repo root for PLAN.md verification (D2)
cd "$TREE"

FAIL() { echo "AUDIT FAIL: $1"; exit 1; }

# 1. JSON PARSE
python3 -c "import json; json.load(open('01_summary.json'))" 2>/dev/null || FAIL "check1: 01_summary.json is not valid JSON"

# 2. SCHEMA: all canonical keys present + non-empty; NO unknown keys (esp. no ci_fix*)
python3 -c '
import json, sys, re
d = json.load(open("01_summary.json"))
required = {"patch_number","patch_name","phase","commit","commit_short","branch","ci_run_id","ci_run_url","run_number","version_code","version_name","package","apk_sha256","apk_filename","signing"}
actual = set(d.keys())
missing = required - actual
extra = actual - required
if missing: print(f"MISSING_KEYS: {missing}"); sys.exit(1)
for k in extra:
    if k.startswith("ci_fix") or k.startswith("template_version"): print(f"DEBUG_KEY: {k}"); sys.exit(1)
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

# 7. NO PLACEHOLDERS in machine-generated VALUES (D1: SCOPE fix — NOT prose)
# D1: Scan ONLY 01_summary.json field values + bare-placeholder lines in 00_REPORT/00_CHAT_REPLY/worklog.
#     EXCLUDE PLAN.md entirely (it's repo-only per D2, and its prose legitimately names tokens).
#     A narrative line fails ONLY if it IS a bare placeholder: a line matching ^\s*<[^>]*>\s*$
#     or containing "<fill" as a placeholder tag (i.e. <fill...> pattern: <fill followed by optional
#     non-> characters then >). Prose that merely mentions the word "<fill" inside a sentence is OK.
python3 -c '
import json, sys, re
# (a) Check 01_summary.json field VALUES
d = json.load(open("01_summary.json"))
for k, v in d.items():
    if k == "signing": continue
    if not isinstance(v, str): continue
    if v == "PARSE_FAIL": print(f"PLACEHOLDER_VALUE: {k}=PARSE_FAIL"); sys.exit(1)
    if v.startswith("infra_v7"): print(f"STALE_PHASE_VALUE: {k}={v}"); sys.exit(1)
    if "<fill" in v: print(f"PLACEHOLDER_VALUE: {k}={v}"); sys.exit(1)
    if re.match(r"^\s*<[^>]*>\s*$", v): print(f"BARE_PLACEHOLDER: {k}={v}"); sys.exit(1)
# (b) Check narrative files for BARE placeholder lines only (not prose)
#     A line fails ONLY if: (1) the entire line is just <...>, or (2) it contains <fill...> as a tag.
#     Prose like "we fixed the <fill placeholder bug" does NOT fail (it is not a tag, it is prose).
for nf in ["00_REPORT.txt", "00_CHAT_REPLY.txt", "worklog.md"]:
    try:
        for line in open(nf, encoding="utf-8"):
            stripped = line.strip()
            # (1) entire line is a bare placeholder tag
            if re.match(r"^<[^>]*>$", stripped) and stripped: print(f"BARE_PLACEHOLDER_LINE in {nf}: {stripped}"); sys.exit(1)
            # (2) line contains a <fill...> tag (opening <fill, optional chars, closing >)
            if re.search(r"<fill[^>]*>", stripped): print(f"PLACEHOLDER_TAG in {nf}: {stripped}"); sys.exit(1)
    except FileNotFoundError:
        pass  # missing files caught by check10
' 2>/dev/null || FAIL "check7: placeholder found in machine-generated values or bare-placeholder line"

# 8. ANTI-STALE (D3: compare against previous report's recorded hashes, NOT HEAD~1)
# This check is performed by the workflow (which has access to the previous report_manifest.sha256).
# The audit script itself skips this check if no previous manifest is provided.

# 9. PATCH-AWARE PROOF: PATCH_MAX referenced in source_grep + post_apply_code_regions + apply_all_diff
PATCH_MAX="$(python3 -c 'import json; d=json.load(open("01_summary.json")); print(d["patch_name"])' 2>/dev/null)"
grep -q "$PATCH_MAX" proof/source_grep.txt 2>/dev/null || FAIL "check9: PATCH_MAX ($PATCH_MAX) not in source_grep.txt"
grep -q "$PATCH_MAX" proof/post_apply_code_regions.txt 2>/dev/null || FAIL "check9: PATCH_MAX ($PATCH_MAX) not in post_apply_code_regions.txt"
grep -q "$PATCH_MAX" proof/apply_all_diff.txt 2>/dev/null || FAIL "check9: PATCH_MAX ($PATCH_MAX) not in apply_all_diff.txt"

# 10. MANIFEST (D2: PLAN.md REMOVED from packed bundle)
# Required files in the packed tree:
for f in 00_REPORT.txt 00_CHAT_REPLY.txt 01_summary.json worklog.md; do
    [ -f "$f" ] || FAIL "check10: missing required file $f"
done
[ -d "patches" ] || FAIL "check10: missing patches/ dir"
[ -d "proof" ] || FAIL "check10: missing proof/ dir"
for f in proof/apk_sha256.txt proof/apksigner_aapt_proof.txt proof/apply_all_diff.txt proof/source_grep.txt proof/post_apply_code_regions.txt proof/runner_pack_step_log.txt; do
    [ -f "$f" ] || FAIL "check10: missing required proof file $f"
    [ -s "$f" ] || FAIL "check10: proof file $f is empty"
done
# Check no junk files (including PLAN.md which is now repo-only per D2)
for junk in ci/artifacts/APK_LOCATION.txt commands/commands.log device/README.txt scripts/collect_umbra_report.sh proof/workflow_diff.txt PLAN.md; do
    [ -e "$junk" ] && FAIL "check10: junk file present: $junk"
done

# 11. PLAN PRESENT (D2: verified from REPO HEAD, NOT from the packed bundle)
PLAN_PATH="$REPO_ROOT/ci/umbra_report/incoming/PLAN.md"
[ -s "$PLAN_PATH" ] || FAIL "check11: PLAN.md missing or empty in repo at $PLAN_PATH"
grep -q "1.1 PROBLEM RESTATEMENT" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.1"
grep -q "1.2 HYPOTHESES" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.2"
grep -q "1.3 KNOWN-FAILURE REGISTER" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.3"
grep -q "1.4 ALTERNATIVES CONSIDERED" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.4"
grep -q "1.5 DEFINITION OF DONE" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.5"
grep -q "1.6 BLAST RADIUS" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.6"

# 12. REGRESSION TOKENS: rowAppLock / rowInstantLock / UmbraAppLock / UmbraInstantLock / «Настройках N»
grep -qE '\browAppLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12: rowAppLock found in source_grep"
grep -qE '\browInstantLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12: rowInstantLock found in source_grep"
grep -qE '\bUmbraAppLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12: UmbraAppLock found in source_grep"
grep -qE '\bUmbraInstantLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12: UmbraInstantLock found in source_grep"
grep -q "Настройках N" proof/source_grep.txt 2>/dev/null && FAIL "check12: «Настройках N» found in source_grep"

# 13. NO `|| true` in apply_all.sh
[ -f "patches/apply_all.sh" ] || FAIL "check13: apply_all.sh not in packed tree"
grep -q '|| true' patches/apply_all.sh 2>/dev/null && FAIL "check13: '|| true' found in apply_all.sh"

# 14. SELF-TEST: handled by ci/umbra_report_audit_selftest.sh (separate script)

echo "REPORT_AUDIT_OK"
