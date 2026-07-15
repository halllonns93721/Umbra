#!/usr/bin/env bash
# ci/umbra_report_audit.sh — Semantic audit v8.3.
# E1: APK delivery path must be under umbra_deliverables (not _work/).
# E2: apk_filename must match ^umbra-v<vn>-<vc>-arm64-v8a\.apk$.
# E3: 00_REPORT/00_CHAT_REPLY must contain real commit_short + run_number (not "filled at enrich time").
# E4: No accreted footnotes (lines matching ^Fix: or ^CI fix: in narrative).
# E5: proof/audit_result.txt must exist + contain REPORT_AUDIT_OK.
# E6: apply_all_diff.txt must be non-empty and contain PATCH_MAX (not just headers).
# E7: 01_summary.json must include tasks[]; phase must not be stale (infra_v8.1 on a v8.3 run).
# E8: (hard stop + secret hygiene enforced by workflow, not this script)
set -euo pipefail
export LC_ALL=C.UTF-8

TREE="${1:?usage: umbra_report_audit.sh <packed-tree-dir> <repo-root>}"
REPO_ROOT="${2:-.}"
cd "$TREE"

FAIL() { echo "AUDIT FAIL: $1"; exit 1; }

# 1. JSON PARSE
python3 -c "import json; json.load(open('01_summary.json'))" 2>/dev/null || FAIL "check1: 01_summary.json is not valid JSON"

# 2. SCHEMA: all canonical keys present + non-empty; NO unknown keys; tasks[] present
python3 -c '
import json, sys
d = json.load(open("01_summary.json"))
required = {"patch_number","patch_name","phase","commit","commit_short","branch","ci_run_id","ci_run_url","run_number","version_code","version_name","package","apk_sha256","apk_filename","signing","tasks"}
actual = set(d.keys())
missing = required - actual
extra = actual - required
if missing: print(f"MISSING_KEYS: {missing}"); sys.exit(1)
for k in extra:
    if k.startswith("ci_fix") or k.startswith("template_version"): print(f"DEBUG_KEY: {k}"); sys.exit(1)
s = d.get("signing", {})
for sk in ["scheme_v2","cert_sha256","key_algo","key_bits"]:
    if sk not in s or not s[sk]: print(f"SIGNING_MISSING: {sk}"); sys.exit(1)
for k in required:
    if k == "signing" or k == "tasks": continue
    v = d.get(k)
    if v is None or v == "": print(f"EMPTY: {k}"); sys.exit(1)
# E7: tasks[] must be a non-empty list
if not isinstance(d.get("tasks"), list) or len(d["tasks"]) == 0:
    print("EMPTY_TASKS"); sys.exit(1)
' 2>/dev/null || FAIL "check2: schema validation failed"

# 3. VERSION MATCH + E2: canonical apk_filename
VC_JSON="$(python3 -c 'import json; print(json.load(open("01_summary.json"))["version_code"])' 2>/dev/null)"
APK_FN="$(python3 -c 'import json; print(json.load(open("01_summary.json"))["apk_filename"])' 2>/dev/null)"
echo "$APK_FN" | grep -q "$VC_JSON" || FAIL "check3: version_code ($VC_JSON) not in apk_filename ($APK_FN)"
# E2: canonical name pattern
echo "$APK_FN" | grep -qE '^umbra-v[0-9]+\.[0-9]+\.[0-9]+-[0-9]+-arm64-v8a\.apk$' || FAIL "check3/E2: apk_filename ($APK_FN) does not match canonical pattern ^umbra-v<vn>-<vc>-arm64-v8a.apk$"
echo "$APK_FN" | grep -qE 'NagramX|MyForkTelegram|\(' && FAIL "check3/E2: apk_filename ($APK_FN) contains forbidden name/parentheses" || true

# 4. SHA MATCH
SHA_JSON="$(python3 -c 'import json; print(json.load(open("01_summary.json"))["apk_sha256"])' 2>/dev/null)"
SHA_FILE="$(awk '{print $1}' proof/apk_sha256.txt 2>/dev/null || echo '')"
[ "$SHA_JSON" = "$SHA_FILE" ] || FAIL "check4: apk_sha256 mismatch (json=$SHA_JSON file=$SHA_FILE)"

# 5. SIGN
grep -q "Verified using v2 scheme (APK Signature Scheme v2): true" proof/apksigner_aapt_proof.txt 2>/dev/null || FAIL "check5: apksigner v2 not true"
grep -q "49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb" proof/apksigner_aapt_proof.txt 2>/dev/null || FAIL "check5: cert SHA-256 not found in proof"

# 6. PHASE FRESH + E7: phase must not be stale (infra_v7 or infra_v8.1 on a v8.3 run)
PHASE="$(python3 -c 'import json; print(json.load(open("01_summary.json"))["phase"])' 2>/dev/null)"
echo "$PHASE" | grep -qE "^infra_v7" && FAIL "check6: phase is stale ($PHASE)"
echo "$PHASE" | grep -qE "^infra_v8\.1" && FAIL "check6/E7: phase is stale v8.1 ($PHASE) on a v8.3 run"
[ -n "$PHASE" ] || FAIL "check6: phase is empty"

# 7. NO PLACEHOLDERS in VALUES + E3: narrative must contain real values
python3 -c '
import json, sys, re
d = json.load(open("01_summary.json"))
for k, v in d.items():
    if k == "signing" or k == "tasks": continue
    if not isinstance(v, str): continue
    if v == "PARSE_FAIL": print(f"PLACEHOLDER_VALUE: {k}"); sys.exit(1)
    if v.startswith("infra_v7"): print(f"STALE: {k}={v}"); sys.exit(1)
    if "<fill" in v: print(f"PLACEHOLDER: {k}={v}"); sys.exit(1)
    if re.match(r"^\s*<[^>]*>\s*$", v): print(f"BARE_PLACEHOLDER: {k}={v}"); sys.exit(1)
# E3: 00_REPORT.txt and 00_CHAT_REPLY.txt must NOT contain "filled at enrich time"
for nf in ["00_REPORT.txt", "00_CHAT_REPLY.txt"]:
    try:
        content = open(nf, encoding="utf-8").read()
        if "filled at enrich time" in content: print(f"UNFILLED_PLACEHOLDER in {nf}"); sys.exit(1)
        # Must contain the real commit_short + run_number from 01_summary.json
        cs = d.get("commit_short", "")
        rn = d.get("run_number", "")
        if cs and cs not in content: print(f"MISSING_COMMIT_SHORT in {nf}"); sys.exit(1)
        if rn and rn not in content: print(f"MISSING_RUN_NUMBER in {nf}"); sys.exit(1)
    except FileNotFoundError:
        pass
' 2>/dev/null || FAIL "check7/E3: placeholder in values or narrative missing real commit_short/run_number"

# 8. ANTI-STALE (workflow-resolved; skipped in standalone audit)

# 9. PATCH-AWARE PROOF + E6: apply_all_diff must be non-empty + name PATCH_MAX
PATCH_MAX="$(python3 -c 'import json; d=json.load(open("01_summary.json")); print(d["patch_name"])' 2>/dev/null)"
grep -q "$PATCH_MAX" proof/source_grep.txt 2>/dev/null || FAIL "check9: PATCH_MAX not in source_grep.txt"
grep -q "$PATCH_MAX" proof/post_apply_code_regions.txt 2>/dev/null || FAIL "check9: PATCH_MAX not in post_apply_code_regions.txt"
grep -q "$PATCH_MAX" proof/apply_all_diff.txt 2>/dev/null || FAIL "check9/E6: PATCH_MAX not in apply_all_diff.txt"
# E6: apply_all_diff must have more than just headers (at least 5 non-comment lines)
NON_HEADER="$(grep -cvE '^=|^$|^---' proof/apply_all_diff.txt 2>/dev/null || echo 0)"
[ "$NON_HEADER" -gt 5 ] || FAIL "check9/E6: apply_all_diff.txt is headers-only ($NON_HEADER non-header lines)"

# 10. MANIFEST + E5: audit_result.txt required
for f in 00_REPORT.txt 00_CHAT_REPLY.txt 01_summary.json worklog.md; do
    [ -f "$f" ] || FAIL "check10: missing required file $f"
done
[ -d "patches" ] || FAIL "check10: missing patches/ dir"
[ -d "proof" ] || FAIL "check10: missing proof/ dir"
for f in proof/apk_sha256.txt proof/apksigner_aapt_proof.txt proof/apply_all_diff.txt proof/source_grep.txt proof/post_apply_code_regions.txt proof/runner_pack_step_log.txt proof/audit_result.txt; do
    [ -f "$f" ] || FAIL "check10/E5: missing required proof file $f"
    [ -s "$f" ] || FAIL "check10: proof file $f is empty"
done
for junk in ci/artifacts/APK_LOCATION.txt commands/commands.log device/README.txt scripts/collect_umbra_report.sh proof/workflow_diff.txt PLAN.md; do
    [ -e "$junk" ] && FAIL "check10: junk file present: $junk"
done

# 11. PLAN PRESENT (repo-only)
PLAN_PATH="$REPO_ROOT/ci/umbra_report/incoming/PLAN.md"
[ -s "$PLAN_PATH" ] || FAIL "check11: PLAN.md missing in repo"
grep -q "1.1 PROBLEM RESTATEMENT" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.1"
grep -q "1.2 HYPOTHESES" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.2"
grep -q "1.3 KNOWN-FAILURE REGISTER" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.3"
grep -q "1.4 ALTERNATIVES CONSIDERED" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.4"
grep -q "1.5 DEFINITION OF DONE" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.5"
grep -q "1.6 BLAST RADIUS" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.6"

# 12. REGRESSION TOKENS
grep -qE '\browAppLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12: rowAppLock in source_grep"
grep -qE '\browInstantLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12: rowInstantLock in source_grep"
grep -qE '\bUmbraAppLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12: UmbraAppLock in source_grep"
grep -qE '\bUmbraInstantLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12: UmbraInstantLock in source_grep"
grep -q "Настройках N" proof/source_grep.txt 2>/dev/null && FAIL "check12: brand leftover in source_grep"

# 13. NO || true
[ -f "patches/apply_all.sh" ] || FAIL "check13: apply_all.sh not in packed tree"
grep -q '|| true' patches/apply_all.sh 2>/dev/null && FAIL "check13: || true found in apply_all.sh"

# E4: NO ACCRETED FOOTNOTES in narrative
for nf in 00_REPORT.txt 00_CHAT_REPLY.txt worklog.md; do
    grep -qE '^(Fix|CI fix):' "$nf" 2>/dev/null && FAIL "checkE4: accreted footnote found in $nf" || true
done

# E5: audit_result.txt must contain REPORT_AUDIT_OK
grep -q "REPORT_AUDIT_OK" proof/audit_result.txt 2>/dev/null || FAIL "checkE5: REPORT_AUDIT_OK not in proof/audit_result.txt"

echo "REPORT_AUDIT_OK"
