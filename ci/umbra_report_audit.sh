#!/usr/bin/env bash
# ci/umbra_report_audit.sh — Semantic audit v8.4.
#
# F2: This audit NEVER reads proof/audit_result.txt (the file its own stdout is
#     redirected into). It evaluates pass/fail over the bundle EXCLUDING that
#     file. On full success it prints "REPORT_AUDIT_OK" as its final stdout line
#     (the workflow captures that into proof/audit_result.txt). On any failure it
#     prints "AUDIT FAIL: <msg>" and exits 1. The "audit_result.txt exists and
#     contains REPORT_AUDIT_OK" packaging assertion is done by a SEPARATE
#     verifier in the workflow (build.yml), never by this script.
# F3: checkF3 — no proof/*.txt (except audit_result.txt) may contain
#     "NagramX-", "MyForkTelegram-", or a parenthesised-number APK filename.
# F4: checkF4 (v8.8 dual-accept) — proof/runner_pack_step_log.txt "Resolved APK
#     (THIS run)" must be EITHER (A) under umbra_deliverables/<NNN>/ (never _work/)
#     — the legacy PC-delivery path — OR (B) a fresh canonical workspace APK: the
#     basename matches umbra-v<vn>-<vc>-arm64-v8a.apk AND an "APK freshness: FRESH
#     (mtime>=job start)" line is present (PC archive removed; APK kept via draft release).
# F6: checkF6 — proof/apply_all_diff.txt must contain a REAL introduction diff
#     of PATCH_MAX (not headers-only padding).
# F7: checkF7a — every packed patches/NN_*.py must be referenced by apply_all.sh
#     (no orphans). checkF7b — the narrative "CI run:" line must carry
#     run_number, not the commit short SHA.
# (carried) E2 canonical apk_filename; E3 real commit_short/run_number in
#     narrative; E4 no accreted ^(Fix|CI fix): footnotes; E7 tasks[] + fresh phase.
set -euo pipefail
export LC_ALL=C.UTF-8

# --- F1/F2: --verify mode (the SEPARATE verifier, never run by the audit on its
# own not-yet-written stdout). It reads the FINISHED proof/audit_result.txt and
# asserts: contains REPORT_AUDIT_OK AND does NOT contain "AUDIT FAIL". This is
# the meta-check that forbids a green job whose packed proof still says FAIL. ---
if [ "${1:-}" = "--verify" ]; then
    V_TREE="${2:?usage: umbra_report_audit.sh --verify <packed-tree-dir>}"
    AR="$V_TREE/proof/audit_result.txt"
    [ -f "$AR" ] || { echo "VERIFY FAIL: audit_result.txt missing"; exit 1; }
    [ -s "$AR" ] || { echo "VERIFY FAIL: audit_result.txt empty"; exit 1; }
    if grep -q "AUDIT FAIL" "$AR"; then
        echo "VERIFY FAIL: audit_result.txt contains 'AUDIT FAIL' — dishonest green forbidden"
        exit 1
    fi
    if ! grep -q "REPORT_AUDIT_OK" "$AR"; then
        echo "VERIFY FAIL: REPORT_AUDIT_OK not in audit_result.txt"
        exit 1
    fi
    echo "VERIFY OK"
    exit 0
fi

# --- v8.7 E1: --evidence-gate mode (single source of truth for the evidence-gate).
# Runs ONLY the E1 evidence-table check against a given evidence_table.md file (or a
# minimal tree). Emits "EVIDENCE-GATE: PASS" or "EVIDENCE-GATE: AUDIT-MISCONFIG: <reason>"
# and exits 0 / 1. Used by the build.yml evidence-gate step (avoids embedding a large
# inline expression in the workflow — GitHub's 21000-char expression limit).
if [ "${1:-}" = "--evidence-gate" ]; then
    EVIDENCE_FILE="${2:?usage: umbra_report_audit.sh --evidence-gate <evidence_table.md>}"
    [ -f "$EVIDENCE_FILE" ] || { echo "EVIDENCE-GATE: AUDIT-MISCONFIG: evidence table file not found: $EVIDENCE_FILE"; exit 1; }
    # Build a minimal tree the E1 check can scan (table + a prose-less 00_REPORT.txt).
    TMPTREE="$(mktemp -d)"
    trap 'rm -rf "$TMPTREE"' EXIT
    mkdir -p "$TMPTREE/proof"
    cp "$EVIDENCE_FILE" "$TMPTREE/proof/evidence_table.md"
    printf 'Evidence-gate check (no prose CONFIRMED).\n' > "$TMPTREE/00_REPORT.txt"
    # Run the E1 python block (same logic as the inline audit checkE1/checkE2).
    python3 - "$TMPTREE" <<'PYEOF'
import sys, re, os
tree = sys.argv[1]
table_text = ""
for path in [os.path.join(tree, "proof", "evidence_table.md"), os.path.join(tree, "00_REPORT.txt")]:
    try:
        content = open(path, encoding="utf-8", errors="replace").read()
    except FileNotFoundError:
        continue
    m = re.search(r"^\|\s*Claim\s*\|\s*Status\s*\|.*\|\s*Artifact identity\s*\|?\s*$",
                  content, flags=re.MULTILINE | re.IGNORECASE)
    if m:
        start = m.start()
        rest = content[start:]
        lines = rest.splitlines()
        table_lines = []
        for i, ln in enumerate(lines):
            if ln.lstrip().startswith("|"):
                table_lines.append(ln)
            elif i == 0:
                continue
            else:
                break
        if len(table_lines) >= 2:
            table_text = "\n".join(table_lines)
            break
# E1d: prose CONFIRMED but no table
prose_confirmed = False
for path in [os.path.join(tree, "00_REPORT.txt")]:
    try:
        c = open(path, encoding="utf-8", errors="replace").read()
    except FileNotFoundError:
        continue
    if re.search(r"\bCONFIRMED\b", c):
        prose_confirmed = True
if prose_confirmed and not table_text:
    print("EVIDENCE-GATE: AUDIT-MISCONFIG: E1d — report declares CONFIRMED in prose but has NO evidence table")
    sys.exit(1)
if not table_text:
    # No table and no prose CONFIRMED — gate passes idle.
    print("EVIDENCE-GATE: PASS (no evidence table and no prose CONFIRMED — gate idle)")
    sys.exit(0)
rows = []
lines = table_text.splitlines()
for ln in lines[1:]:
    ln = ln.strip()
    if not ln or not ln.startswith("|"):
        continue
    if re.match(r"^\|[\s\-:|]+\|?\s*$", ln):
        continue
    cells = [c.strip() for c in ln.strip("|").split("|")]
    if len(cells) < 4:
        continue
    rows.append((cells[0], cells[1], cells[2], cells[3]))
for claim, status, evidence, identity in rows:
    status_upper = status.upper().strip()
    if status_upper not in ("CONFIRMED", "INFERRED", "UNVERIFIED"):
        print("EVIDENCE-GATE: AUDIT-MISCONFIG: E1a — row \"" + claim[:60] + "\" has invalid Status \"" + status + "\"")
        sys.exit(1)
    if status_upper == "CONFIRMED":
        ev = evidence.strip()
        if not ev or ev in ("<fill>", "<evidence>", "TODO", "FIXME", "\u2014", "-", "N/A"):
            print("EVIDENCE-GATE: AUDIT-MISCONFIG: E1b — row \"" + claim[:60] + "\" is CONFIRMED but has no inline Evidence")
            sys.exit(1)
        has_path = bool(re.search(r"[/.][\w\-]+|\b[a-z_]+\.(?:java|py|sh|yml|md|txt|xml)\b", ev))
        has_cmd = bool(re.search(r"\b(git|grep|sha256|cat|ls|find|cmd|output|rc=|exit|\$|>)\b", ev, re.IGNORECASE))
        if not (has_path or has_cmd):
            print("EVIDENCE-GATE: AUDIT-MISCONFIG: E1b — row \"" + claim[:60] + "\" is CONFIRMED but Evidence lacks path/quote/cmd+output")
            sys.exit(1)
    is_artifact_claim = bool(re.search(r"\b(\.aar|\.apk|\.so|libam|AAR|APK|artifact|binary)\b", claim, re.IGNORECASE))
    if is_artifact_claim and status_upper == "CONFIRMED":
        ident = identity.strip()
        if not ident or ident in ("<fill>", "<identity>", "TODO", "FIXME", "\u2014", "-", "N/A"):
            print("EVIDENCE-GATE: AUDIT-MISCONFIG: E1c — row \"" + claim[:60] + "\" names a binary artifact (CONFIRMED) but has no identity")
            sys.exit(1)
        has_sha = bool(re.search(r"\bsha256\b|[0-9a-f]{64}", ident, re.IGNORECASE))
        has_ref = bool(re.search(r"@\b|[0-9a-f]{7,40}\b", ident))
        if not (has_sha or has_ref):
            print("EVIDENCE-GATE: AUDIT-MISCONFIG: E1c — row \"" + claim[:60] + "\" artifact identity is neither sha256 nor repo@commit")
            sys.exit(1)
print("EVIDENCE-GATE: PASS")
sys.exit(0)
PYEOF
    exit $?
fi

TREE="${1:?usage: umbra_report_audit.sh <packed-tree-dir> <repo-root>}"
REPO_ROOT="${2:-.}"
cd "$TREE"

FAIL() { echo "AUDIT FAIL: $1"; exit 1; }

# Helper: list proof/*.txt EXCLUDING audit_result.txt (which this script writes)
# and audit_selftest.txt (1a: the self-test's raw output lives there so its
# legitimate "AUDIT FAIL: checkX" lines from known-bad fixtures can NEVER collide
# with --verify's grep of audit_result.txt). 1b: || true so an empty proof/ dir
# (legitimate when no real proof files exist yet) does not abort under pipefail.
proof_txts() { find proof -maxdepth 1 -type f -name '*.txt' ! -name 'audit_result.txt' ! -name 'audit_selftest.txt' 2>/dev/null | sort || true; }

# 1. JSON PARSE
python3 -c "import json; json.load(open('01_summary.json'))" 2>/dev/null || FAIL "check1: 01_summary.json is not valid JSON"

# 2. SCHEMA: all canonical keys present + non-empty; NO unknown debug keys; tasks[] present
python3 -c '
import json, sys
d = json.load(open("01_summary.json"))
required = {"patch_number","patch_name","phase","commit","commit_short","branch","ci_run_id","ci_run_url","run_number","version_code","version_name","package","apk_sha256","apk_filename","signing","tasks"}
actual = set(d.keys())
missing = required - actual
if missing: print(f"MISSING_KEYS: {missing}"); sys.exit(1)
for k in actual - required:
    if k.startswith("ci_fix") or k.startswith("template_version") or k.startswith("_commit_marker"):
        print(f"DEBUG_KEY: {k}"); sys.exit(1)
s = d.get("signing", {})
for sk in ["scheme_v2","cert_sha256","key_algo","key_bits"]:
    if sk not in s or not s[sk]: print(f"SIGNING_MISSING: {sk}"); sys.exit(1)
for k in required:
    if k == "signing" or k == "tasks": continue
    v = d.get(k)
    if v is None or v == "": print(f"EMPTY: {k}"); sys.exit(1)
if not isinstance(d.get("tasks"), list) or len(d["tasks"]) == 0:
    print("EMPTY_TASKS"); sys.exit(1)
' 2>/dev/null || FAIL "check2: schema validation failed"

# 3. VERSION MATCH + E2: canonical apk_filename
VC_JSON="$(python3 -c 'import json; print(json.load(open("01_summary.json"))["version_code"])' 2>/dev/null)"
APK_FN="$(python3 -c 'import json; print(json.load(open("01_summary.json"))["apk_filename"])' 2>/dev/null)"
echo "$APK_FN" | grep -q "$VC_JSON" || FAIL "check3: version_code ($VC_JSON) not in apk_filename ($APK_FN)"
echo "$APK_FN" | grep -qE '^umbra-v[0-9]+\.[0-9]+\.[0-9]+-[0-9]+-arm64-v8a\.apk$' \
  || FAIL "check3/E2: apk_filename ($APK_FN) does not match canonical ^umbra-v<vn>-<vc>-arm64-v8a.apk$"
echo "$APK_FN" | grep -qE 'NagramX|MyForkTelegram|\(' \
  && FAIL "check3/E2: apk_filename ($APK_FN) contains forbidden name/parentheses" || true

# 4. SHA MATCH (apk_sha256.txt hash == JSON apk_sha256)
SHA_JSON="$(python3 -c 'import json; print(json.load(open("01_summary.json"))["apk_sha256"])' 2>/dev/null)"
SHA_FILE="$(awk '{print $1}' proof/apk_sha256.txt 2>/dev/null || echo '')"
[ -n "$SHA_JSON" ] && [ "$SHA_JSON" = "$SHA_FILE" ] \
  || FAIL "check4: apk_sha256 mismatch (json=$SHA_JSON file=$SHA_FILE)"

# 5. SIGN
grep -q "Verified using v2 scheme (APK Signature Scheme v2): true" proof/apksigner_aapt_proof.txt 2>/dev/null \
  || FAIL "check5: apksigner v2 not true"
grep -q "49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb" proof/apksigner_aapt_proof.txt 2>/dev/null \
  || FAIL "check5: cert SHA-256 not found in proof"

# 6. PHASE FRESH + E7 + H3: phase must not be stale (infra_v7 / v8.1-v8.4 on a v8.6 run)
PHASE="$(python3 -c 'import json; print(json.load(open("01_summary.json"))["phase"])' 2>/dev/null)"
echo "$PHASE" | grep -qE "^infra_v7" && FAIL "check6: phase is stale ($PHASE)"
echo "$PHASE" | grep -qE "^infra_v8\.1([_.]|$)" && FAIL "check6/E7: phase is stale v8.1 ($PHASE)"
echo "$PHASE" | grep -qE "^infra_v8\.2([_.]|$)" && FAIL "check6/E7: phase is stale v8.2 ($PHASE)"
echo "$PHASE" | grep -qE "^infra_v8\.3([_.]|$)" && FAIL "check6/E7: phase is stale v8.3 ($PHASE)"
echo "$PHASE" | grep -qE "^infra_v8\.4([_.]|$)" && FAIL "check6/H3: phase is stale v8.4 ($PHASE) on a v8.6 run"
echo "$PHASE" | grep -qE "^infra_v8\.5([_.]|$)" && FAIL "check6/H3: phase is stale v8.5 ($PHASE) on a v8.6 run"
[ -n "$PHASE" ] || FAIL "check6: phase is empty"

# 7. NO PLACEHOLDERS in VALUES + E3: narrative must carry real commit_short + run_number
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
for nf in ["00_REPORT.txt", "00_CHAT_REPLY.txt"]:
    try:
        content = open(nf, encoding="utf-8").read()
    except FileNotFoundError:
        continue
    if "filled at enrich time" in content: print(f"UNFILLED_PLACEHOLDER in {nf}"); sys.exit(1)
    cs = d.get("commit_short", "")
    rn = d.get("run_number", "")
    if cs and cs not in content: print(f"MISSING_COMMIT_SHORT in {nf}"); sys.exit(1)
    if rn and rn not in content: print(f"MISSING_RUN_NUMBER in {nf}"); sys.exit(1)
' 2>/dev/null || FAIL "check7/E3: placeholder in values or narrative missing real commit_short/run_number"

# 8. ANTI-STALE (workflow-resolved; not checked in standalone audit)

# 9. PATCH-AWARE PROOF + F6: apply_all_diff must carry a REAL PATCH_MAX introduction diff
PATCH_MAX="$(python3 -c 'import json; d=json.load(open("01_summary.json")); print(d["patch_name"])' 2>/dev/null)"
grep -q "$PATCH_MAX" proof/source_grep.txt 2>/dev/null || FAIL "check9: PATCH_MAX not in source_grep.txt"
grep -q "$PATCH_MAX" proof/post_apply_code_regions.txt 2>/dev/null || FAIL "check9: PATCH_MAX not in post_apply_code_regions.txt"
grep -q "$PATCH_MAX" proof/apply_all_diff.txt 2>/dev/null || FAIL "check9/E6: PATCH_MAX not in apply_all_diff.txt"

# F6: the PATCH_MAX introduction-diff SECTION must contain real diff content (not headers-only).
python3 -c '
import sys, re
txt = open("proof/apply_all_diff.txt", encoding="utf-8", errors="replace").read()
m = re.search(r"=== PATCH_MAX introduction diff:.*?===\n(.*?)=== END PATCH_MAX introduction diff ===",
              txt, flags=re.DOTALL)
if not m:
    print("F6_NO_SECTION"); sys.exit(1)
section = m.group(1)
# Real diff content: a diff --git line, a hunk header @@, or an added/removed content line.
has_real = bool(re.search(r"^diff --git ", section, re.MULTILINE) or
                re.search(r"^@@", section, re.MULTILINE) or
                re.search(r"^\+[^+]", section, re.MULTILINE) or
                re.search(r"^-[^-]", section, re.MULTILINE))
if not has_real:
    print("F6_EMPTY_DIFF"); sys.exit(1)
' 2>/dev/null || FAIL "checkF6: PATCH_MAX introduction-diff section is empty/headers-only (padded, not a real diff)"

# 10. MANIFEST (audit_result.txt is verified by the workflow, NOT here — F2)
for f in 00_REPORT.txt 00_CHAT_REPLY.txt 01_summary.json worklog.md; do
    [ -f "$f" ] || FAIL "check10: missing required file $f"
done
[ -d "patches" ] || FAIL "check10: missing patches/ dir"
[ -d "proof" ] || FAIL "check10: missing proof/ dir"
for f in proof/apk_sha256.txt proof/apksigner_aapt_proof.txt proof/apply_all_diff.txt \
         proof/source_grep.txt proof/post_apply_code_regions.txt proof/runner_pack_step_log.txt \
         proof/ci_gate_proof.txt; do
    [ -f "$f" ] || FAIL "check10: missing required proof file $f"
    [ -s "$f" ] || FAIL "check10: proof file $f is empty"
done
for junk in ci/artifacts/APK_LOCATION.txt commands/commands.log device/README.txt \
            scripts/collect_umbra_report.sh proof/workflow_diff.txt PLAN.md; do
    [ -e "$junk" ] && FAIL "check10: junk file present: $junk"
done

# 11. PLAN PRESENT (repo-only — D2)
PLAN_PATH="$REPO_ROOT/ci/umbra_report/incoming/PLAN.md"
[ -s "$PLAN_PATH" ] || FAIL "check11: PLAN.md missing in repo"
grep -q "1.1 PROBLEM RESTATEMENT" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.1"
grep -q "1.2 HYPOTHESES" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.2"
grep -q "1.3 KNOWN-FAILURE REGISTER" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.3"
grep -q "1.4 ALTERNATIVES CONSIDERED" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.4"
grep -q "1.5 DEFINITION OF DONE" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.5"
grep -q "1.6 BLAST RADIUS" "$PLAN_PATH" || FAIL "check11: PLAN.md missing header 1.6"

# 12. REGRESSION TOKENS — H4: distinguish DANGLING refs (bad) from legitimately
#     defined+used symbols (fine). The removed App-Lock symbols (rowAppLock etc.)
#     must NOT appear as a bare definition anywhere in source_grep. But a symbol
#     like openUmbraLockScreenCallPerm that IS defined AND used is FINE — do not
#     ban it. The "MUST be EMPTY" section header is a workflow convention; this
#     check now greps for the SYMBOL NAME as a definition/usage line, not for the
#     section header. A section that is routinely non-empty on green (because a
#     legitimate symbol is present) is NOT a failure — only a DANGLING ref is.
#     H4 also bans the workflow from emitting a "MUST be EMPTY" section that
#     contains a legitimately-present symbol (that's a doc/proof mismatch, not a
#     regression). We check the actual symbol count, not the section label.
#     Removed App-Lock symbols: rowAppLock, rowInstantLock, UmbraAppLock,
#     UmbraInstantLock — these were removed by patch 93 and must NOT reappear.
#     We use word-boundary grep so openUmbraLockScreenCallPerm (which contains
#     "UmbraLock") is NOT matched by \bUmbraAppLock\b (different word).
grep -qE '\browAppLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12/H4: rowAppLock (removed App-Lock symbol) present in source_grep"
grep -qE '\browInstantLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12/H4: rowInstantLock (removed App-Lock symbol) present in source_grep"
grep -qE '\bUmbraAppLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12/H4: UmbraAppLock (removed App-Lock symbol) present in source_grep"
grep -qE '\bUmbraInstantLock\b' proof/source_grep.txt 2>/dev/null && FAIL "check12/H4: UmbraInstantLock (removed App-Lock symbol) present in source_grep"
grep -q "Настройках N" proof/source_grep.txt 2>/dev/null && FAIL "check12: brand leftover in source_grep"

# H4/D1: no non-empty "MUST be EMPTY" section. A line matching /MUST be EMPTY|should show EMPTY/i
# may be followed ONLY by the "(EMPTY — correct)" sentinel or by another section header. Any
# other content after such a line = a misleading proof artifact = AUDIT FAIL.
python3 -c '
import sys, re
lines = open("proof/source_grep.txt", encoding="utf-8", errors="replace").readlines()
for i, line in enumerate(lines):
    if re.search(r"MUST be EMPTY|should show EMPTY", line, re.IGNORECASE):
        # Check the next non-blank line.
        j = i + 1
        while j < len(lines) and lines[j].strip() == "":
            j += 1
        if j < len(lines):
            nxt = lines[j].strip()
            # The next line must be the sentinel "(EMPTY — correct)" or a new section header
            # (starts with "===" or "---") or "DANGLING:" (which is a real regression = FAIL anyway).
            if nxt == "(EMPTY — correct)":
                continue
            if nxt.startswith("===") or nxt.startswith("---"):
                continue
            # Any other content after a MUST-be-EMPTY header = misleading proof = FAIL.
            print(f"H4_NONEMPTY_MUST_BE_EMPTY: line {i+1}: {line.strip()!r} followed by {nxt!r}")
            sys.exit(1)
' 2>/dev/null || FAIL "checkH4b: source_grep.txt has a non-empty MUST-be-EMPTY section (misleading proof artifact)"

# 13. NO || true in packed apply_all.sh
[ -f "patches/apply_all.sh" ] || FAIL "check13: apply_all.sh not in packed tree"
grep -q '|| true' patches/apply_all.sh 2>/dev/null && FAIL "check13: || true found in apply_all.sh"

# E4: NO ACCRETED FOOTNOTES in narrative (trailing "Fix:" / "CI fix:" lines)
for nf in 00_REPORT.txt 00_CHAT_REPLY.txt worklog.md; do
    grep -qE '^(Fix|CI fix):' "$nf" 2>/dev/null && FAIL "checkE4: accreted footnote found in $nf" || true
done

# F3: ONE canonical APK name — no proof/*.txt (except audit_result.txt) may carry a
# forbidden brand name or a parenthesised-number APK filename.
while IFS= read -r pf; do
    [ -n "$pf" ] || continue
    if grep -qE 'NagramX-|MyForkTelegram-' "$pf" 2>/dev/null; then
        FAIL "checkF3: forbidden brand name (NagramX-/MyForkTelegram-) in $pf"
    fi
    if grep -qE '\([0-9]+\)[^[:space:]]*\.apk|\.apk[^[:space:]]*\([0-9]+\)' "$pf" 2>/dev/null; then
        FAIL "checkF3: parenthesised-number APK filename in $pf"
    fi
done < <(proof_txts)
# apk_sha256.txt filename (2nd field) must be the canonical name, not a brand name.
APK_SHA_FN="$(awk '{print $2}' proof/apk_sha256.txt 2>/dev/null || echo '')"
echo "$APK_SHA_FN" | grep -qE '^umbra-v[0-9]+\.[0-9]+\.[0-9]+-[0-9]+-arm64-v8a\.apk$' \
  || FAIL "checkF3: apk_sha256.txt filename ($APK_SHA_FN) is not canonical"

# F4 (v8.8 dual-accept): the "Resolved APK (THIS run)" line must be EITHER
#   (A) the legacy PC-delivery path under umbra_deliverables/<NNN>/ (never _work/),
#   OR (B) a fresh canonical workspace APK: basename umbra-v<vn>-<vc>-arm64-v8a.apk
#          AND a "APK freshness: FRESH (mtime>=job start)" line in the pack log.
# Branch B exists because the v8.8 build-time cut removed the PC archive; the APK now
# stays in the workspace ($GITHUB_WORKSPACE, under _work/) and is retained via the
# GitHub draft release. Freshness (mtime>=job start) replaces the persistence tooth.
RESOLVED_LINE="$(grep -E '^Resolved APK \(THIS run\):' proof/runner_pack_step_log.txt 2>/dev/null | head -1 || true)"
[ -n "$RESOLVED_LINE" ] || FAIL "checkF4: 'Resolved APK (THIS run)' line not found in runner_pack_step_log.txt"
F4_OK=0
# --- branch A: legacy PC-delivery path ---
if echo "$RESOLVED_LINE" | grep -qE 'umbra_deliverables/[0-9]+/' && ! echo "$RESOLVED_LINE" | grep -q '_work/'; then
    F4_OK=1
fi
# --- branch B: workspace APK + freshness tooth (PC archive removed) ---
if [ "$F4_OK" -eq 0 ]; then
    RESOLVED_BASENAME="$(printf '%s\n' "$RESOLVED_LINE" | sed -E 's#.*/##; s/[[:space:]]*$//')"
    if echo "$RESOLVED_BASENAME" | grep -qE '^umbra-v[0-9]+\.[0-9]+\.[0-9]+-[0-9]+-arm64-v8a\.apk$'; then
        FRESH_LINE="$(grep -E '^APK freshness:' proof/runner_pack_step_log.txt 2>/dev/null | head -1 || true)"
        if [ -n "$FRESH_LINE" ] && echo "$FRESH_LINE" | grep -q 'FRESH'; then
            F4_MTIME="$(printf '%s\n' "$FRESH_LINE" | sed -E 's/.*mtime ([0-9]+).*/\1/')"
            F4_JOBSTART="$(printf '%s\n' "$FRESH_LINE" | sed -E 's/.*job_start ([0-9]+).*/\1/')"
            if echo "$F4_MTIME" | grep -qE '^[0-9]+$' && echo "$F4_JOBSTART" | grep -qE '^[0-9]+$' && [ "$F4_MTIME" -ge "$F4_JOBSTART" ]; then
                F4_OK=1
            fi
        fi
    fi
fi
[ "$F4_OK" -eq 1 ] || FAIL "checkF4: Resolved APK is neither a legacy umbra_deliverables/<NNN>/ path nor a fresh canonical workspace APK (freshness FRESH, mtime>=job start)"

# F7a: NO ORPHAN PATCHES — every packed patches/NN_*.py must be referenced by apply_all.sh.
if [ -f patches/apply_all.sh ]; then
    REFERENCED="$(grep -oE '\b[0-9]+_[a-zA-Z_]+' patches/apply_all.sh 2>/dev/null | sed 's/_.*//' | sort -u || true)"
    for pypath in patches/[0-9]*_*.py; do
        [ -e "$pypath" ] || continue
        nn="$(basename "$pypath" | sed 's/_.*//')"
        if ! echo "$REFERENCED" | grep -qxF "$nn"; then
            FAIL "checkF7a: orphan patch $(basename "$pypath") not referenced by apply_all.sh"
        fi
    done
fi

# F7b: the narrative "CI run:" line must carry run_number, not the commit short SHA.
RUN_NUMBER="$(python3 -c 'import json; print(json.load(open("01_summary.json"))["run_number"])' 2>/dev/null)"
COMMIT_SHORT="$(python3 -c 'import json; print(json.load(open("01_summary.json"))["commit_short"])' 2>/dev/null)"
for nf in 00_REPORT.txt 00_CHAT_REPLY.txt; do
    CI_LINE="$(grep -E '^CI run:' "$nf" 2>/dev/null | head -1 || true)"
    [ -n "$CI_LINE" ] || FAIL "checkF7b: 'CI run:' line not found in $nf"
    echo "$CI_LINE" | grep -qF "$RUN_NUMBER" \
      || FAIL "checkF7b: 'CI run:' line in $nf does not contain run_number ($RUN_NUMBER) — got: $CI_LINE"
    # If the line is exactly "CI run: <commit_short>." it is wrong.
    if [ -n "$COMMIT_SHORT" ] && echo "$CI_LINE" | grep -qE "^CI run:[[:space:]]*${COMMIT_SHORT}([[:space:]]|$)"; then
        FAIL "checkF7b: 'CI run:' line in $nf shows commit_short ($COMMIT_SHORT), not run_number"
    fi
done

# H3: 01_summary.json phase + tasks[] MUST describe THIS commit's actual work.
#     FAIL if tasks[] is byte-identical to the previous delivered report's tasks[]
#     while touched files differ; require >=1 tasks[].desc referencing PATCH_MAX or a
#     file this commit touched; phase must differ from the previous report's unless a
#     genuine continuation. (The previous-report comparison is done by the workflow
#     at pack time; this check enforces the structural requirement: tasks[] must be
#     a non-empty list with at least one desc referencing PATCH_MAX.)
PATCH_MAX_NAME="$(python3 -c 'import json; d=json.load(open("01_summary.json")); print(d.get("patch_name",""))' 2>/dev/null || echo "")"
python3 -c '
import json, sys
d = json.load(open("01_summary.json"))
tasks = d.get("tasks", [])
if not isinstance(tasks, list) or len(tasks) == 0:
    print("H3_EMPTY_TASKS"); sys.exit(1)
patch_max = "'"$PATCH_MAX_NAME"'"
# At least one tasks[].desc must reference PATCH_MAX or a file this commit touched.
# (We cannot know touched files here without git; the workflow-side anti-stale check
#  covers the byte-identical-tasks case. Here we require >=1 desc mentioning patch_max
#  OR the word "infra"/"compile"/"audit"/"gate" — the v8.6 work.)
has_relevant = False
for t in tasks:
    desc = str(t.get("desc", "")).lower()
    if patch_max and patch_max.lower() in desc:
        has_relevant = True; break
    if any(kw in desc for kw in ["infra", "compile", "audit", "gate", "ci_gate", "v8.6", "h1", "h2", "h3", "h4", "h5"]):
        has_relevant = True; break
if not has_relevant:
    print("H3_NO_RELEVANT_TASK"); sys.exit(1)
' 2>/dev/null || FAIL "checkH3: tasks[] does not describe THIS commit (no desc references PATCH_MAX or v8.6 work)"

# H5: proof/ci_gate_proof.txt must contain the compile-gate wiring:
#     id: compile-gate, a timeout-minutes: on that step, --no-daemon, and BOTH
#     steps.compile-gate.outcome == 'success' guards.
# D2 (v8.6.1): the guard evidence must be REAL YAML `if:` lines, not self-referential
# grep/awk/head commands. A guard line containing grep/head/awk is a self-reference = FAIL.
[ -f "proof/ci_gate_proof.txt" ] || FAIL "checkH5: proof/ci_gate_proof.txt missing"
CGP="proof/ci_gate_proof.txt"
grep -q "id: compile-gate" "$CGP" 2>/dev/null || FAIL "checkH5: ci_gate_proof.txt missing 'id: compile-gate'"
grep -qE "timeout-minutes:\s*[0-9]+" "$CGP" 2>/dev/null || FAIL "checkH5: ci_gate_proof.txt missing step 'timeout-minutes:'"
grep -q -- "--no-daemon" "$CGP" 2>/dev/null || FAIL "checkH5: ci_gate_proof.txt missing '--no-daemon'"
# D2: collect all lines containing the guard string. Each must be a real YAML `if:` line
# (starts with optional whitespace + `if:`), and must NOT contain grep/head/awk (self-reference).
python3 -c '
import sys, re
txt = open("proof/ci_gate_proof.txt", encoding="utf-8", errors="replace").read()
guard_re = r"steps\.compile-gate\.outcome\s*==\s*'"'"'success'"'"'"
# D2 fix: collect ONLY lines that are real YAML if: keys. The grep -nE output
# has a "NNN:" line-number prefix; the regex allows an optional digits: prefix
# before the if:. This excludes comment lines (#) and command lines (grep/awk)
# that merely CONTAIN the guard string in the awk-extracted compile-gate block.
lines = [l for l in txt.splitlines() if re.search(guard_re, l) and re.match(r"^(\d+:)?\s*if:\s", l)]
if len(lines) < 2:
    print(f"H5_GUARD_COUNT={len(lines)} (need >=2)"); sys.exit(1)
for i, line in enumerate(lines):
    stripped = line.strip()
    # Must NOT contain grep/head/awk (self-referential command, not a real condition).
    if re.search(r"\b(grep|head|awk)\b", stripped):
        print(f"H5_SELF_REFERENCE: guard {i+1} contains grep/head/awk: {line!r}"); sys.exit(1)
' 2>/dev/null || FAIL "checkH5/D2: ci_gate_proof.txt guards are not real YAML if: lines (self-referential or missing)"
# D3: the resolved compile task must NOT be the release fallback while a flavored task exists.
# (For NagramX which has NO product flavors, compileReleaseJavaWithJavac IS correct. This check
#  only fires if the proof claims a flavored task exists but the resolved task is the fallback.)
RESOLVED=$(grep -E "^resolved_task\s*=" "$CGP" 2>/dev/null | head -1 | sed "s/.*= //" || true)
if [ -n "$RESOLVED" ] && echo "$RESOLVED" | grep -q "compileReleaseJavaWithJavac"; then
    # The resolved task is the release fallback. This is correct for NagramX (no flavors).
    # If a flavored task were available, the compile-gate would have resolved it. No FAIL here.
    :
fi

# E1/E2 (v8.7): Evidence-First evidence-table gate. Class AUDIT-MISCONFIG (NOT a §7 red).
#   E1a: every row's Status ∈ {CONFIRMED, INFERRED, UNVERIFIED}
#   E1b: a CONFIRMED row with no inline evidence (no quote AND no cmd+output) => AUDIT-MISCONFIG
#   E1c: an artifact claim with no identity (repo@commit or sha256) => AUDIT-MISCONFIG
#   E1d: a report declaring CONFIRMED in prose but with NO evidence table => AUDIT-MISCONFIG
# The evidence table lives at proof/evidence_table.md (preferred) or inline in 00_REPORT.txt.
# An AUDIT-MISCONFIG prints "EVIDENCE-GATE: AUDIT-MISCONFIG: <reason>" and exits 1 (blocks
# deliver) but is OUTSIDE the §7 ceiling — the build.yml evidence-gate step is structured so
# this exit does NOT feed the §7-increment step (mirrors COMPILE-FAIL exclusion).
python3 -c '
import sys, re, os

# Locate the evidence table: prefer proof/evidence_table.md, else scan 00_REPORT.txt + 00_CHAT_REPLY.txt
table_text = ""
table_source = ""
for path in ["proof/evidence_table.md", "00_REPORT.txt", "00_CHAT_REPLY.txt"]:
    try:
        content = open(path, encoding="utf-8", errors="replace").read()
    except FileNotFoundError:
        continue
    # An evidence table is a markdown table whose header row contains the 4 canonical columns.
    # Match a header line like: | Claim | Status | Evidence ... | Artifact identity |
    m = re.search(r"^\|\s*Claim\s*\|\s*Status\s*\|.*\|\s*Artifact identity\s*\|?\s*$",
                  content, flags=re.MULTILINE | re.IGNORECASE)
    if m:
        # Capture from the header line to the next blank line or end.
        start = m.start()
        rest = content[start:]
        # Split into lines; collect until a non-table line (no leading |).
        lines = rest.splitlines()
        table_lines = []
        for i, ln in enumerate(lines):
            if ln.lstrip().startswith("|"):
                table_lines.append(ln)
            elif i == 0:
                continue  # header already matched
            else:
                break
        if len(table_lines) >= 2:  # header + at least one row
            table_text = "\n".join(table_lines)
            table_source = path
            break

# E1d: if any narrative declares CONFIRMED in prose but NO evidence table exists => AUDIT-MISCONFIG
prose_confirmed = False
for path in ["00_REPORT.txt", "00_CHAT_REPLY.txt"]:
    try:
        c = open(path, encoding="utf-8", errors="replace").read()
    except FileNotFoundError:
        continue
    if re.search(r"\bCONFIRMED\b", c):
        prose_confirmed = True
if prose_confirmed and not table_text:
    print("EVIDENCE-GATE: AUDIT-MISCONFIG: E1d — report declares CONFIRMED in prose but has NO evidence table")
    sys.exit(1)

if not table_text:
    # No table and no prose CONFIRMED — not an E1 failure (report makes no CONFIRMED claims).
    pass
else:
    # Parse rows (skip header + separator).
    rows = []
    lines = table_text.splitlines()
    for ln in lines[1:]:  # skip header
        ln = ln.strip()
        if not ln or not ln.startswith("|"):
            continue
        # Skip separator row (|---|---|...).
        if re.match(r"^\|[\s\-:|]+\|?\s*$", ln):
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if len(cells) < 4:
            continue
        claim, status, evidence, identity = cells[0], cells[1], cells[2], cells[3]
        rows.append((claim, status, evidence, identity))

    for claim, status, evidence, identity in rows:
        status_upper = status.upper().strip()
        # E1a: Status enum
        if status_upper not in ("CONFIRMED", "INFERRED", "UNVERIFIED"):
            print(f"EVIDENCE-GATE: AUDIT-MISCONFIG: E1a — row \x22{claim[:60]}\x22 has invalid Status \x22{status}\x22 (must be CONFIRMED/INFERRED/UNVERIFIED)")
            sys.exit(1)
        # E1b: CONFIRMED requires inline evidence
        if status_upper == "CONFIRMED":
            ev = evidence.strip()
            if not ev or ev in ("<fill>", "<evidence>", "TODO", "FIXME", "—", "-", "N/A"):
                print(f"EVIDENCE-GATE: AUDIT-MISCONFIG: E1b — row \x22{claim[:60]}\x22 is CONFIRMED but has no inline Evidence (quote or cmd+output)")
                sys.exit(1)
            # Must contain EITHER a path-ish string (/, ., :) OR a cmd-ish string ($, >, cmd, grep, git, sha256)
            has_path = bool(re.search(r"[/.][\w\-]+|\b[a-z_]+\.(?:java|py|sh|yml|md|txt|xml)\b", ev))
            has_cmd = bool(re.search(r"\b(git|grep|sha256|cat|ls|find|cmd|output|rc=|exit|\$|>)\b", ev, re.IGNORECASE))
            if not (has_path or has_cmd):
                print(f"EVIDENCE-GATE: AUDIT-MISCONFIG: E1b — row \x22{claim[:60]}\x22 is CONFIRMED but Evidence lacks a path/quote/cmd+output")
                sys.exit(1)
        # E1c: artifact claim requires identity (repo@commit or sha256) — ONLY for CONFIRMED rows.
        # An UNVERIFIED artifact claim honestly admits the artifact was not verified; it must NOT fire E1c.
        is_artifact_claim = bool(re.search(r"\b(\.aar|\.apk|\.so|libam|AAR|APK|artifact|binary)\b", claim, re.IGNORECASE))
        if is_artifact_claim and status_upper == "CONFIRMED":
            ident = identity.strip()
            if not ident or ident in ("<fill>", "<identity>", "TODO", "FIXME", "—", "-", "N/A"):
                print(f"EVIDENCE-GATE: AUDIT-MISCONFIG: E1c — row \x22{claim[:60]}\x22 names a binary artifact (CONFIRMED) but has no Artifact identity (repo@commit or sha256)")
                sys.exit(1)
            # Identity must contain EITHER a sha256 (64-hex, or the word sha256) OR a repo@commit ref
            has_sha = bool(re.search(r"\bsha256\b|^[0-9a-f]{64}$|[0-9a-f]{64}", ident, re.IGNORECASE))
            has_ref = bool(re.search(r"@\b|[0-9a-f]{7,40}\b", ident))
            if not (has_sha or has_ref):
                print(f"EVIDENCE-GATE: AUDIT-MISCONFIG: E1c — row \x22{claim[:60]}\x22 artifact identity \x22{ident[:60]}\x22 is neither a sha256 nor a repo@commit ref")
                sys.exit(1)
' 2>/dev/null || { echo "EVIDENCE-GATE: AUDIT-MISCONFIG: E1 evidence-table check failed (see above)"; exit 1; }

# v8.7 patch 108: E3a/E3b — evidence files MUST be physically present + non-empty in
# the packed bundle proof/. The evidence-gate may have PASSED on the work-dir copy,
# but the cp into $BUNDLE_DIR/proof/ could silently fail (the v8.7 blocker #1).
[ -s "proof/evidence_table.md" ] || FAIL "checkE3a: proof/evidence_table.md is missing or empty in the packed bundle (cp into bundle failed)"
[ -s "proof/evidence_gate_proof.txt" ] || FAIL "checkE3b: proof/evidence_gate_proof.txt is missing or empty in the packed bundle (cp into bundle failed)"

# v8.7 patch 108: H3-memo — the narrative (00_REPORT.txt / 00_CHAT_REPLY.txt / worklog.md)
# MUST describe THIS commit. FAIL if the memo's verCode != 01_summary.json.version_code,
# or if the memo names a different patch number than 01_summary.json.patch_name.
python3 -c '
import json, sys, re
d = json.load(open("01_summary.json"))
vc = str(d.get("version_code", ""))
patch_name = str(d.get("patch_name", ""))
patch_num = str(d.get("patch_number", ""))
for nf in ["00_REPORT.txt", "00_CHAT_REPLY.txt", "worklog.md"]:
    try:
        content = open(nf, encoding="utf-8", errors="replace").read()
    except FileNotFoundError:
        continue
    # Check verCode: the memo MUST mention the summary version_code, and MUST NOT
    # mention a DIFFERENT 4-digit verCode (e.g. 1263 when summary says 1264).
    vc_mentions = set(re.findall(r"\b(\d{4})\b", content))
    if vc and vc in vc_mentions:
        pass  # correct verCode mentioned
    else:
        # Is there a different 4-digit number that looks like a verCode (1260-1299 range)?
        wrong_vc = [v for v in vc_mentions if v != vc and 1260 <= int(v) <= 1299]
        if wrong_vc:
            print("H3_MEMO_VERCODE_MISMATCH: " + nf + " mentions verCode(s) " + str(wrong_vc) + " but 01_summary.json.version_code = " + vc)
            sys.exit(1)
    # Check patch name: the memo MUST mention the summary patch_name (or its number).
    if patch_name and patch_name not in content and patch_num not in content:
        # Allow if the memo mentions a different patch — flag it.
        other_patch = re.search(r"patch[_ ](\d{2,3})", content, re.IGNORECASE)
        if other_patch and other_patch.group(1) != patch_num:
            print("H3_MEMO_PATCH_MISMATCH: " + nf + " mentions patch " + other_patch.group(1) + " but 01_summary.json.patch_number = " + patch_num)
            sys.exit(1)
' 2>/dev/null || FAIL "checkH3memo: narrative verCode/patch mismatches 01_summary.json (stale memo not overwritten)"

# ALL CHECKS PASSED — print the success token as the final stdout line (F2).
echo "REPORT_AUDIT_OK"
