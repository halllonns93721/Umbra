#!/usr/bin/env bash
# ci/umbra_pack_report.sh — v8.7 patch 107: Pack step logic extracted from build.yml.
#
# WHY THIS EXISTS: the Pack step's `run:` block in build.yml exceeded GitHub's
# 21000-char expression limit (RAW with YAML indentation = 24683 chars). GitHub
# counts the ENTIRE run: block scalar (including the 10-space-per-line indent)
# as a single expression. Extracting the bulk into this script shrinks the
# Pack step's run: block to a thin call, well under the limit.
#
# WHAT THIS DOES: all the proof-generation + audit + bundle-assembly that was
# inline in the Pack step. Semantics are IDENTICAL to the pre-extraction version.
#
# Inputs (env vars, set by the thin Pack step in build.yml):
#   UMBRA_DELIVERABLES_DIR  — runner deliverables root (/home/nikit/umbra_deliverables)
#   SHORT                   — buildkit commit short SHA
#   COMMIT_FULL             — buildkit commit full SHA
#   CANONICAL_APK           — canonical APK filename (umbra-v<vn>-<vc>-arm64-v8a.apk)
#   VN                      — versionName (from build step output)
#   VC                      — versionCode (from build step output)
#   JOB_START_EPOCH         — job start epoch (from bsha step output)
#   GITHUB_RUN_ID           — github.run_id (injected by Actions)
#   GITHUB_RUN_NUMBER       — github.run_number (injected by Actions)
#   GITHUB_RUN_STARTED_AT   — github.run_started_at (injected by Actions)
#   GITHUB_REF_NAME         — github.ref_name (injected by Actions)
#   GITHUB_WORKSPACE        — github.workspace (injected by Actions)
#   RESOLVED_TASK           — compile-gate resolved task (from env, if set)
#   ANDROID_HOME            — Android SDK root
#
# Working directory: extera-src (the NagramX checkout).
set -euo pipefail

# --- inputs ---
: "${UMBRA_DELIVERABLES_DIR:?UMBRA_DELIVERABLES_DIR required}"
: "${SHORT:?SHORT required}"
: "${COMMIT_FULL:?COMMIT_FULL required}"
: "${CANONICAL_APK:?CANONICAL_APK required}"
: "${VN:?VN required}"
: "${VC:?VC required}"

echo "=== Pack Umbra report (v8.4): runner identity ==="
echo "whoami: $(whoami)"
echo "HOME: $HOME"
echo "UMBRA_DELIVERABLES_DIR: $UMBRA_DELIVERABLES_DIR"
mkdir -p "$UMBRA_DELIVERABLES_DIR"

# v8.7 patch 108: cd to buildkit root so patches/ + .github/ + ci/ resolve.
# The APK + proof/evidence files are under extera-src/.
cd "$GITHUB_WORKSPACE"
echo "cwd: $(pwd)"

# v8.7 E2 (patch 109 pivot): AAR sha256 CI gate — runs BEFORE any packing.
# Hard-FAILs the job if the amneziawg-android AAR sha256/size/name != pinned values.
# This replaces the in-build.gradle Gradle gate task (which hit config-cache + AGP-timing issues).
bash "$(dirname "$0")/umbra_verify_awg_aar.sh"

# --- compute PATCH_MAX (highest patches/NN_*.py) — NUMERIC sort ---
PATCH_MAX="$(ls -1 patches/rebrand/[0-9]*_*.py 2>/dev/null | xargs -n1 basename 2>/dev/null | sort -t_ -k1,1n | tail -1 | sed 's/\.py$//')"
if [ -z "$PATCH_MAX" ]; then
  echo "ERROR: no patches found in patches/rebrand/"; exit 1
fi
PATCH_NUM="${PATCH_MAX%%_*}"
echo "PATCH_MAX: $PATCH_MAX (num=$PATCH_NUM)"

# --- F3: resolve the CANONICAL APK produced by THIS run ---
# The build step (working-directory: extera-src) does `cp "$APK" "../$APK_NAME"`
# which copies it to the buildkit root ($GITHUB_WORKSPACE). This script cd'd to
# $GITHUB_WORKSPACE, so the APK is at ./$CANONICAL_APK.
SRC_APK="./${CANONICAL_APK}"
if [ ! -f "$SRC_APK" ]; then
  echo "ERROR: canonical APK not found at $SRC_APK (cwd=$(pwd)); build step should have copied it to ../\$APK_NAME"; exit 1
fi
echo "$CANONICAL_APK" | grep -qE '^umbra-v[0-9]+\.[0-9]+\.[0-9]+-[0-9]+-arm64-v8a\.apk$' \
  || { echo "ERROR: canonical APK name ($CANONICAL_APK) does not match pattern"; exit 1; }
echo "F3: canonical APK = $CANONICAL_APK (VN=$VN VC=$VC)"

# --- ASSERT fresh build: mtime >= job start ---
JOB_START_EPOCH="${JOB_START_EPOCH:-}"
if [ -z "$JOB_START_EPOCH" ] || [ "$JOB_START_EPOCH" -lt 1 ]; then
  JOB_START_EPOCH="$(date -u -d "${GITHUB_RUN_STARTED_AT:-}" +%s 2>/dev/null || echo 0)"
fi
[ -n "$JOB_START_EPOCH" ] && [ "$JOB_START_EPOCH" -gt 0 ] || { echo "ERROR: JOB_START_EPOCH empty/zero"; exit 1; }
APK_MTIME="$(stat -c%Y "$SRC_APK")"
[ -n "$APK_MTIME" ] && [ "$APK_MTIME" -ge "$JOB_START_EPOCH" ] \
  || { echo "ERROR: STALE APK — mtime ($APK_MTIME) predates job start ($JOB_START_EPOCH). Aborting."; exit 1; }
echo "ASSERT OK: APK mtime ($APK_MTIME) >= job start ($JOB_START_EPOCH)."

# --- F4: assign <NNN> + create the per-run delivery subdir ---
LAST_NNN="$(find "$UMBRA_DELIVERABLES_DIR" -maxdepth 1 -mindepth 1 -type d -name '[0-9][0-9][0-9]' 2>/dev/null \
            | sed -E 's#.*/([0-9]{3})$#\1#' | sort -n | tail -1 || true)"
if [ -z "$LAST_NNN" ]; then NNN="001"; else NNN="$(printf '%03d' $((10#$LAST_NNN + 1)))"; fi
DELIVERY_DIR="$UMBRA_DELIVERABLES_DIR/$NNN"
mkdir -p "$DELIVERY_DIR"
echo "F4: delivery subdir = $DELIVERY_DIR (NNN=$NNN)"

# --- F5: forbid rewritten history ---
PREV_TIP_FILE="$(find "$UMBRA_DELIVERABLES_DIR" -maxdepth 2 -name tip_commit.txt 2>/dev/null | sort | tail -1 || true)"
if [ -n "$PREV_TIP_FILE" ]; then
  PREV_TIP="$(cat "$PREV_TIP_FILE" 2>/dev/null | tr -dc '0-9a-f' || true)"
  if [ -n "$PREV_TIP" ] && [ ${#PREV_TIP} -ge 7 ]; then
    if ! git -C . merge-base --is-ancestor "$PREV_TIP" HEAD 2>/dev/null; then
      echo "::error::F5: rewritten history detected — previous delivered tip $PREV_TIP is NOT an ancestor of HEAD ($COMMIT_FULL). Aborting."
      exit 1
    fi
    echo "F5: previous tip $PREV_TIP is an ancestor of HEAD — forward history OK."
  fi
else
  echo "F5: no previous tip_commit.txt — first delivered run (amend check skipped)."
fi

# --- F4: deliver the canonical APK to <NNN>/ (atomic), then resolve + hash ---
cp -f "$SRC_APK" "$DELIVERY_DIR/${CANONICAL_APK}.tmp"
mv -f "$DELIVERY_DIR/${CANONICAL_APK}.tmp" "$DELIVERY_DIR/$CANONICAL_APK"
DELIVERED_APK="$DELIVERY_DIR/$CANONICAL_APK"
[ -f "$DELIVERED_APK" ] || { echo "ERROR: delivered APK not found at $DELIVERED_APK"; exit 1; }
case "$DELIVERED_APK" in *_work/*) echo "ERROR: F4 — delivered APK is under _work/"; exit 1 ;; esac
DELIVERED_SHA="$(sha256sum "$DELIVERED_APK" | awk '{print $1}')"
DELIVERED_SIZE="$(stat -c%s "$DELIVERED_APK")"
echo "F4: delivered APK = $DELIVERED_APK  sha256=$DELIVERED_SHA  size=$DELIVERED_SIZE"

# --- BUNDLE_DIR + copy narrative from committed incoming/ ---
STAMP="$(date -u +%Y%m%d_%H%M%S)"
BUNDLE_DIR="build_reports/umbra_p${PATCH_NUM}_${SHORT}_${STAMP}"
mkdir -p "$BUNDLE_DIR"/{patches,proof}
# v8.7 patch 108: copy evidence files from their ABSOLUTE generation path.
# The generate-evidence + evidence-gate steps (working-directory: extera-src) write
# to extera-src/proof/evidence_table.md + extera-src/proof/evidence_gate_proof.txt.
# This script cd'd to $GITHUB_WORKSPACE, so prefix extera-src/.
# HARD-FAIL if either is missing or empty (no || true masking — patch 108 fix).
EVIDENCE_TABLE_SRC="extera-src/proof/evidence_table.md"
EVIDENCE_GATE_PROOF_SRC="extera-src/proof/evidence_gate_proof.txt"
if [ ! -s "$EVIDENCE_TABLE_SRC" ]; then
  echo "::error::F1: $EVIDENCE_TABLE_SRC is missing or empty in the work dir (cwd=$(pwd)). The generate-evidence step must have failed. Aborting."
  exit 1
fi
if [ ! -s "$EVIDENCE_GATE_PROOF_SRC" ]; then
  echo "::error::F1: $EVIDENCE_GATE_PROOF_SRC is missing or empty in the work dir (cwd=$(pwd)). The evidence-gate step must have failed. Aborting."
  exit 1
fi
cp -f "$EVIDENCE_TABLE_SRC" "$BUNDLE_DIR/proof/evidence_table.md"
cp -f "$EVIDENCE_GATE_PROOF_SRC" "$BUNDLE_DIR/proof/evidence_gate_proof.txt"
# Post-copy hard-verify: the files MUST be in the bundle proof/ + non-empty.
[ -s "$BUNDLE_DIR/proof/evidence_table.md" ] || { echo "::error::F1: evidence_table.md not copied into bundle proof/ (missing/empty)"; exit 1; }
[ -s "$BUNDLE_DIR/proof/evidence_gate_proof.txt" ] || { echo "::error::F1: evidence_gate_proof.txt not copied into bundle proof/ (missing/empty)"; exit 1; }
echo "patch 108: evidence files copied to bundle proof/ (evidence_table.md=$(wc -c < "$BUNDLE_DIR/proof/evidence_table.md") bytes, evidence_gate_proof.txt=$(wc -c < "$BUNDLE_DIR/proof/evidence_gate_proof.txt") bytes)"
if [ -d "$GITHUB_WORKSPACE/ci/umbra_report/incoming" ]; then
  cp -f "$GITHUB_WORKSPACE/ci/umbra_report/incoming/00_REPORT.txt" "$BUNDLE_DIR/" 2>/dev/null || true
  cp -f "$GITHUB_WORKSPACE/ci/umbra_report/incoming/00_CHAT_REPLY.txt" "$BUNDLE_DIR/" 2>/dev/null || true
  cp -f "$GITHUB_WORKSPACE/ci/umbra_report/incoming/worklog.md" "$BUNDLE_DIR/" 2>/dev/null || true
  cp -f "$GITHUB_WORKSPACE/ci/umbra_report/incoming/01_summary.json" "$BUNDLE_DIR/" 2>/dev/null || true
fi

# --- F5: anti-stale — only enforce narrative re-authoring when THIS commit added a patch ---
HAS_PARENT="$(git -C . rev-parse --verify HEAD~1^{commit} 2>/dev/null || echo "")"
if [ -n "$HAS_PARENT" ]; then
  TOUCHED="$(git -C . diff --name-only --diff-filter=AM HEAD~1 HEAD 2>/dev/null || true)"
  NEW_PATCH="$(printf '%s\n' "$TOUCHED" | grep -E '^patches/rebrand/[0-9]{2}_[a-z_]+\.py$' | head -1 || true)"
  NARR_TOUCHED="$(printf '%s\n' "$TOUCHED" | grep -E '^ci/umbra_report/incoming/(00_REPORT|00_CHAT_REPLY|worklog|01_summary)' || true)"
  if [ -n "$NEW_PATCH" ] && [ -z "$NARR_TOUCHED" ]; then
    echo "::error::F5: new patch $NEW_PATCH was added but NO narrative file was touched. Re-author the narrative. Aborting."
    exit 1
  fi
  echo "F5: anti-stale OK (new_patch=${NEW_PATCH:-none}, narr_touched=${NARR_TOUCHED:-none})."
fi

# --- generate proof ON THE RUNNER against the DELIVERED canonical APK ---
BT=$(ls "$ANDROID_HOME/build-tools" | sort -V | tail -1)
APKSIGNER="$ANDROID_HOME/build-tools/$BT/apksigner"
AAPT2="$ANDROID_HOME/build-tools/$BT/aapt2"
[ -x "$APKSIGNER" ] || APKSIGNER="java -jar $ANDROID_HOME/build-tools/$BT/lib/apksigner.jar"

{
  echo "=== APK (DELIVERED) ==="
  ls -lh "$DELIVERED_APK"
  echo "sha256: $DELIVERED_SHA"
  echo
  echo "=== apksigner verify --verbose --print-certs ==="
  $APKSIGNER verify --verbose --print-certs "$DELIVERED_APK" 2>&1
  echo
  echo "=== aapt2 dump badging ==="
  "$AAPT2" dump badging "$DELIVERED_APK" 2>&1 | head -8
  echo
  echo "=== aapt2 dump permissions ==="
  "$AAPT2" dump permissions "$DELIVERED_APK" 2>&1 | grep -iE "POST_NOTIFICATIONS|RECEIVE_BOOT|FOREGROUND_SERVICE|WAKE_LOCK|USE_FULL_SCREEN" || true
} > "$BUNDLE_DIR/proof/apksigner_aapt_proof.txt" 2>&1
echo "$DELIVERED_SHA  $CANONICAL_APK" > "$BUNDLE_DIR/proof/apk_sha256.txt"

# --- PATCH-AWARE source_grep (set +e: grep returns 1 on no-match, expected) ---
set +e
{
  echo "=== PATCH_MAX: $PATCH_MAX ==="
  echo
  echo "=== source grep — PATCH_MAX labels (from the patch file) ==="
  grep -E "replace_exact.*label|Task|FAIL\[|edits applied" "patches/rebrand/${PATCH_MAX}.py" 2>&1 | head -20
  echo
  echo "=== regression grep — DANGLING-ref detection (H4/D1) ==="
  echo "--- removed-symbols check (MUST be EMPTY: these symbols were removed by patch 93) ---"
  DANGLING_FOUND=0
  for sym in rowAppLock rowInstantLock UmbraAppLock UmbraInstantLock; do
    USES=$(grep -rn "$sym" extera-src/TMessagesProj/src/main/java/ extera-src/TMessagesProj/src/main/res/values/strings_nax.xml extera-src/TMessagesProj/src/main/res/values-ru-rRU/strings_nax.xml 2>/dev/null | grep -v "${PATCH_MAX}\|__pycache__" | wc -l)
    if [ "$USES" -gt 0 ]; then
      echo "DANGLING: $sym appears $USES time(s) but was removed by patch 93"
      DANGLING_FOUND=1
    fi
  done
  [ "$DANGLING_FOUND" -eq 0 ] && echo "(EMPTY — correct)"
  echo
  echo "--- brand leftover check (MUST be EMPTY: rebranded by patch 94) ---"
  BRAND=$(grep -rn "Настройках N" extera-src/TMessagesProj/src/main/res/ 2>/dev/null | wc -l)
  if [ "$BRAND" -gt 0 ]; then
    grep -rn "Настройках N" extera-src/TMessagesProj/src/main/res/ 2>/dev/null
  else
    echo "(EMPTY — correct)"
  fi
  echo
  echo "=== INFORMATIONAL: legitimately-defined-and-used Umbra symbols (NOT a regression) ==="
  echo "--- openUmbraLockScreenCallPerm (defined + used = fine; shown for transparency) ---"
  grep -rn "openUmbraLockScreenCallPerm" extera-src/TMessagesProj/src/main/java/ 2>/dev/null | head -5 || echo "(not present)"
  echo
  echo "=== manifest grep ==="
  grep -nE "POST_NOTIFICATIONS|RECEIVE_BOOT_COMPLETED|FOREGROUND_SERVICE_DATA_SYNC|<queries>|com.transsion|UmbraBootReceiver|foregroundServiceType|USE_FULL_SCREEN_INTENT|REQUEST_IGNORE_BATTERY" extera-src/TMessagesProj/src/main/AndroidManifest.xml 2>&1
} > "$BUNDLE_DIR/proof/source_grep.txt" 2>&1

# --- PATCH-AWARE post_apply_code_regions ---
{
  echo "=== POST-APPLY: $PATCH_MAX code regions ==="
  STEP_MARKER="Umbra STEP ${PATCH_NUM}"
  echo "--- grep '$STEP_MARKER' in UmbraBackgroundActivity.java ---"
  grep -n "$STEP_MARKER" extera-src/TMessagesProj/src/main/java/org/telegram/umbra/UmbraBackgroundActivity.java 2>&1 | head -10
  echo
  echo "--- grep '$STEP_MARKER' in NotificationsService.java ---"
  grep -n "$STEP_MARKER" extera-src/TMessagesProj/src/main/java/org/telegram/messenger/NotificationsService.java 2>&1 | head -10
  echo
  echo "--- grep '$STEP_MARKER' in NekoSettingsActivity.java ---"
  grep -n "$STEP_MARKER" extera-src/TMessagesProj/src/main/java/tw/nekomimi/nekogram/settings/NekoSettingsActivity.java 2>&1 | head -10
  echo
  echo "--- UmbraBgFullScreen strings (EN+RU) ---"
  grep -n "UmbraBgFullScreen" extera-src/TMessagesProj/src/main/res/values/strings_nax.xml extera-src/TMessagesProj/src/main/res/values-ru-rRU/strings_nax.xml 2>&1 | head -15
  echo
  echo "--- PasscodeShowInSettings strings (EN+RU) ---"
  grep -n "PasscodeShowInSettings" extera-src/TMessagesProj/src/main/res/values/strings_neko.xml extera-src/TMessagesProj/src/main/res/values-ru-rRU/strings_neko.xml 2>&1
  echo
  echo "--- Build row UMBRA_BUILD (NekoSettingsActivity) ---"
  grep -n "BuildConfig.UMBRA_BUILD\|buildStamp" extera-src/TMessagesProj/src/main/java/tw/nekomimi/nekogram/settings/NekoSettingsActivity.java 2>&1 | head -5
  echo
  echo "--- version code ---"
  grep "verCode" extera-src/TMessagesProj/build.gradle 2>&1 | head -2
} > "$BUNDLE_DIR/proof/post_apply_code_regions.txt" 2>&1
if [ ! -s "$BUNDLE_DIR/proof/post_apply_code_regions.txt" ]; then
  echo "ERROR: post_apply_code_regions.txt is empty"; exit 1
fi

# --- F6: apply_all_diff.txt = REAL introduction diff of PATCH_MAX ---
{
  echo "=== PATCH_MAX introduction diff: $PATCH_MAX ==="
  ADD_COMMIT="$(git -C . log --diff-filter=A --format=%H -- "patches/rebrand/${PATCH_MAX}.py" 2>/dev/null | tail -1 || true)"
  if [ -n "$ADD_COMMIT" ]; then
    echo "--- git log --oneline -- patches/rebrand/${PATCH_MAX}.py ---"
    git -C . log --oneline -- "patches/rebrand/${PATCH_MAX}.py" 2>/dev/null | head -10
    echo
    echo "--- git show $ADD_COMMIT -- patches/rebrand/${PATCH_MAX}.py ---"
    git -C . show "$ADD_COMMIT" -- "patches/rebrand/${PATCH_MAX}.py" 2>/dev/null
  else
    echo "ERROR: no adding-commit found for patches/rebrand/${PATCH_MAX}.py (fetch-depth too shallow?)"
  fi
  echo "=== END PATCH_MAX introduction diff ==="
  echo
  echo "=== apply_all.sh patch order ==="
  cat patches/rebrand/apply_all.sh 2>/dev/null
} > "$BUNDLE_DIR/proof/apply_all_diff.txt"
if grep -qiE "^(fatal:|error: bad revision|not a git repository)" "$BUNDLE_DIR/proof/apply_all_diff.txt"; then
  echo "ERROR: apply_all_diff.txt contains a git error"; exit 1
fi
if [ ! -s "$BUNDLE_DIR/proof/apply_all_diff.txt" ]; then
  echo "ERROR: apply_all_diff.txt is empty"; exit 1
fi

# --- runner_pack_step_log.txt (F4: Resolved APK points at the DELIVERED file) ---
{
  echo "=== Pack step runner log (v8.6.1) ==="
  echo "whoami: $(whoami)"
  echo "HOME: $HOME"
  echo "UMBRA_DELIVERABLES_DIR: $UMBRA_DELIVERABLES_DIR"
  echo "PATCH_MAX: $PATCH_MAX"
  echo "Commit (buildkit): $SHORT ($COMMIT_FULL)"
  echo "Run number: ${GITHUB_RUN_NUMBER:-?}"
  echo "Job start epoch (real): $JOB_START_EPOCH"
  echo "Resolved APK (THIS run): $DELIVERED_APK"
  echo "APK sha256 (DELIVERED): $DELIVERED_SHA"
  echo "APK size: $DELIVERED_SIZE bytes"
  echo "version_name: $VN"
  echo "version_code: $VC"
  echo "canonical filename: $CANONICAL_APK"
  echo
  echo "=== ls -la $DELIVERY_DIR ==="
  ls -la "$DELIVERY_DIR" 2>/dev/null
} > "$BUNDLE_DIR/proof/runner_pack_step_log.txt" 2>&1

# --- H5/D2: ci_gate_proof.txt — extract REAL step conditions ---
{
  echo "=== ci_gate_proof.txt (H5: compile-gate wiring) ==="
  echo "--- extracted from .github/workflows/build.yml ---"
  awk '/name: Umbra compile-gate \(runner-only/{p=1} p{print} /^      - name: Upload compile-gate javac log/{if(p)exit}' .github/workflows/build.yml
  echo
  echo "=== compile-gate outcome (this run) ==="
  echo "steps.compile-gate.outcome = ${COMPILE_GATE_OUTCOME:-unknown}"
  echo
  echo "=== RESOLVED compile task (D3) ==="
  echo "resolved_task = ${RESOLVED_TASK:-unknown}"
  echo
  echo "=== Build step guard (real YAML if: line) ==="
  grep -nE "^[[:space:]]*if:[[:space:]]*steps\.compile-gate\.outcome[[:space:]]*==[[:space:]]*'success'" .github/workflows/build.yml | head -1
  echo
  echo "=== increment guard (real YAML if: line) ==="
  grep -nE "^[[:space:]]*if:[[:space:]]*failure\(\)[[:space:]]*&&[[:space:]]*steps\.compile-gate\.outcome[[:space:]]*==[[:space:]]*'success'" .github/workflows/build.yml | head -1
} > "$BUNDLE_DIR/proof/ci_gate_proof.txt" 2>&1
if [ ! -s "$BUNDLE_DIR/proof/ci_gate_proof.txt" ]; then
  echo "ERROR: ci_gate_proof.txt is empty"; exit 1
fi

# --- copy patches into the bundle ---
cp -f patches/rebrand/*.py "$BUNDLE_DIR/patches/" 2>/dev/null || true
cp -f patches/rebrand/apply_all.sh "$BUNDLE_DIR/patches/" 2>/dev/null || true

# --- enrich 01_summary.json + narrative with REAL values (F7: CI run = run_number) ---
set -e
RUN_URL="https://github.com/halllonns93721/MyForkTelegram/actions/runs/${GITHUB_RUN_ID:-}"
RUN_NUMBER="${GITHUB_RUN_NUMBER:-?}"
if [ -f "$BUNDLE_DIR/01_summary.json" ]; then
  PHASE="infra_v8.7_evidence_gate_live"
  python3 $GITHUB_WORKSPACE/ci/umbra_report/enrich_summary.py \
    "$BUNDLE_DIR" \
    "$COMMIT_FULL" "$SHORT" \
    "${GITHUB_RUN_ID:-}" "$RUN_URL" "$RUN_NUMBER" \
    "$VC" "$VN" "$DELIVERED_SHA" \
    "$PATCH_NUM" "$PATCH_MAX" "$PHASE" \
    "$BUNDLE_DIR" "$BUNDLE_DIR"
else
  echo "ERROR: $BUNDLE_DIR/01_summary.json missing — cp from $GITHUB_WORKSPACE/ci/umbra_report/incoming/ failed"; exit 1
fi

# --- narrative must not still be the template ---
grep -q 'agent must OVERWRITE' "$BUNDLE_DIR/00_REPORT.txt" 2>/dev/null && { echo "ERROR: 00_REPORT.txt still template"; exit 1; } || true
grep -q 'agent must OVERWRITE' "$BUNDLE_DIR/00_CHAT_REPLY.txt" 2>/dev/null && { echo "ERROR: 00_CHAT_REPLY.txt still template"; exit 1; } || true

# --- strip junk NOT in the manifest allowlist ---
rm -rf "$BUNDLE_DIR/ci" "$BUNDLE_DIR/commands" "$BUNDLE_DIR/device" "$BUNDLE_DIR/scripts"

# ====================================================================
# F1+F2: SEMANTIC AUDIT — FATAL. NO set +e wrap.
# ====================================================================
chmod +x $GITHUB_WORKSPACE/ci/umbra_report_audit.sh $GITHUB_WORKSPACE/ci/umbra_report_audit_selftest.sh
bash $GITHUB_WORKSPACE/ci/umbra_report_audit.sh "$BUNDLE_DIR" "$GITHUB_WORKSPACE" > "$BUNDLE_DIR/proof/audit_result.txt" 2>&1
AUDIT_RC=$?
bash $GITHUB_WORKSPACE/ci/umbra_report_audit_selftest.sh > "$BUNDLE_DIR/proof/audit_selftest.txt" 2>&1
ST_RC=$?
if [ "$ST_RC" -eq 0 ]; then
  ST_PASS="$(grep -c 'SELF-TEST OK' "$BUNDLE_DIR/proof/audit_selftest.txt" 2>/dev/null || echo 0)"
  ST_TOTAL="$(grep -cE 'SELF-TEST (OK|FAIL)' "$BUNDLE_DIR/proof/audit_selftest.txt" 2>/dev/null || echo 0)"
  echo "SELFTEST: ${ST_PASS}/${ST_TOTAL} PASS" >> "$BUNDLE_DIR/proof/audit_result.txt"
else
  echo "SELFTEST: FAIL (rc=$ST_RC — see proof/audit_selftest.txt)" >> "$BUNDLE_DIR/proof/audit_result.txt"
fi
cat "$BUNDLE_DIR/proof/audit_result.txt"
echo "--- proof/audit_selftest.txt ---"
cat "$BUNDLE_DIR/proof/audit_selftest.txt"
if [ "$AUDIT_RC" -ne 0 ]; then
  echo "::error::F1: semantic audit failed (rc=$AUDIT_RC). proof/audit_result.txt above. CI job turns RED."
  exit 1
fi
bash $GITHUB_WORKSPACE/ci/umbra_report_audit.sh --verify "$BUNDLE_DIR" || {
  echo "::error::F1 meta-check: proof/audit_result.txt is dishonest. CI job turns RED."
  exit 1
}
if [ "$ST_RC" -ne 0 ]; then
  echo "::error::self-test failed (rc=$ST_RC). CI job turns RED. See proof/audit_selftest.txt."
  exit 1
fi
echo "F1/F2: audit OK + meta-check OK + self-test OK."

# --- On REPORT_AUDIT_OK: pack the report zip into <NNN>/ + write manifest ---
chmod +x $GITHUB_WORKSPACE/ci/collect_umbra_report.sh
REPORT_ZIP="$DELIVERY_DIR/$(basename "$BUNDLE_DIR").zip"
bash $GITHUB_WORKSPACE/ci/collect_umbra_report.sh pack "$BUNDLE_DIR" "$REPORT_ZIP"
echo "Report zip: $REPORT_ZIP"

# --- report_manifest.sha256 + tip_commit.txt (F5 amend-detection chain) ---
sha256sum "$BUNDLE_DIR/00_REPORT.txt" "$BUNDLE_DIR/00_CHAT_REPLY.txt" "$BUNDLE_DIR/worklog.md" "$BUNDLE_DIR/01_summary.json" > "$DELIVERY_DIR/report_manifest.sha256"
printf '%s\n' "$COMMIT_FULL" > "$DELIVERY_DIR/tip_commit.txt"
# F5: reset the red-run counter on green.
BRANCH="${GITHUB_REF_NAME:-rebrand/umbra}"
BRANCH_SAFE="$(printf '%s' "$BRANCH" | tr -c 'A-Za-z0-9' '_')"
printf '0' > "$UMBRA_DELIVERABLES_DIR/red_counter_${BRANCH_SAFE}_${PATCH_NUM}.txt"
echo "F5: red-run counter reset to 0 (green). tip_commit=$COMMIT_FULL"

# --- F4: umbra-fetch.bat ---
cat > "$DELIVERY_DIR/umbra-fetch.bat" <<'BAT'
@echo off
REM === Umbra fetch (build #__NNN__, commit __SHORT__) ===
REM Source (DELIVERY DIR - never _work/):
REM   /home/nikit/umbra_deliverables/__NNN__/__APK__
REM Expected sha256: __SHA__
REM From Windows (adjust the distro name if your WSL distro is not "Ubuntu"):
copy /Y "\\wsl$\Ubuntu\home\nikit\umbra_deliverables\__NNN__\__APK__" "%USERPROFILE%\Desktop\__APK__"
if errorlevel 1 (
  echo ERROR: copy failed. From WSL run:
  echo   cp /home/nikit/umbra_deliverables/__NNN__/__APK__ to your Desktop
  exit /b 1
)
echo Copied to %%USERPROFILE%%\Desktop\__APK__
echo Verify sha256: certutil -hashfile "%%USERPROFILE%%\Desktop\__APK__" SHA256
echo Expected sha256: __SHA__
BAT
sed -i \
  -e "s/__NNN__/$NNN/g" \
  -e "s/__SHORT__/$SHORT/g" \
  -e "s|__APK__|$CANONICAL_APK|g" \
  -e "s|__SHA__|$DELIVERED_SHA|g" \
  "$DELIVERY_DIR/umbra-fetch.bat"
echo "F4: umbra-fetch.bat written (Source = $DELIVERY_DIR/$CANONICAL_APK)."

# --- INDEX.txt ---
printf '%s  %s  (report+apk, commit %s, run #%s, %s)\n' "$NNN" "$(basename "$BUNDLE_DIR").zip" "$SHORT" "$RUN_NUMBER" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  >> "$UMBRA_DELIVERABLES_DIR/INDEX.txt"

echo "=== $DELIVERY_DIR (ls -la) ==="
ls -la "$DELIVERY_DIR"
echo "=== umbra_deliverables INDEX.txt (tail) ==="
tail -5 "$UMBRA_DELIVERABLES_DIR/INDEX.txt" 2>/dev/null || true

# --- Umbra: доставка текстового отчёта в ветку reports (не-фатально) ---
bash "$(dirname "$0")/umbra_deliver_report.sh" "$BUNDLE_DIR" || true
