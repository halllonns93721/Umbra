#!/usr/bin/env bash
# =============================================================================
#  Umbra - CI report bundler  (v7)
#
#  HARD POLICY (do not violate):
#   1. The build agent runs NO emulator / no instrumentation / no on-device or
#      runtime testing in its own environment. It ONLY produces the signed APK
#      build ARTIFACT on CI (from the commit). The USER downloads that APK and
#      tests it on the real phone (Tecno Pova 5). Do not spin up emulators, do
#      not "locally verify" behaviour, do not fake device results.
#   2. The report .zip is ATTACHED DIRECTLY INTO THE CHAT. Never leave it buried
#      in some database/workspace folder.
#   3. The written report (00_REPORT.txt) is STRICTLY IN ENGLISH.
#
#  ONE ARCHIVE PER BUILD (v7 - CHANGED):
#   The agent produces ONLY the REPORT archive  <NNN>_<name>.zip
#     Reports, text, logs, proof, patches, commands, worklog ONLY.
#     It carries NO .apk at all (no 'apk/' folder; any stray .apk is stripped
#     out of ci/artifacts/ so this archive stays small).
#     Do NOT add any new folders/directories to this archive.
#
#   The agent does NOT build, copy, stage or ship the .apk in ANY archive.
#   The USER pulls the freshly built latest-commit .apk from the runner (WSL)
#   to the Windows Desktop themselves - see 'PULL THE APK (USER, in WSL)' below.
#
#  ARCHIVE STORE (v7.1): the report .zip is ALSO copied into a single dedicated
#  directory '$HOME/umbra_deliverables/' (WSL home) with the sequential 3-digit prefix
#  (001_, 002_, 003_ ...) and logged in umbra_deliverables/INDEX.txt, so all
#  deliverables live in ONE ordered place instead of scattered in upload/.
#  Override the location with UMBRA_DELIVERABLES_DIR=/abs/path.
#  (The agent MUST still attach the report .zip into the chat - the store is a
#  backup/ordered history, NOT a replacement for the chat attachment.)
#
#  -------------------------------------------------------------------------
#  PULL THE APK (USER, in WSL) - the agent never does this:
#    Run this inside umbra-wsl from the MyForkTelegram repo root AFTER the
#    build finished. It grabs the newest release .apk and copies it to your
#    Windows Desktop, tagged with the short commit SHA:
#
#      APK="$(ls -1t TMessagesProj/build/outputs/apk/release/*.apk 2>/dev/null | head -1)"
#      [ -z "$APK" ] && echo "No APK - build first" && return 2>/dev/null || exit 1
#      SHA="$(git rev-parse --short HEAD)"
#      DESK="$(wslpath "$(cmd.exe /c 'echo %USERPROFILE%' 2>/dev/null | tr -d '\r')")/Desktop"
#      cp -f "$APK" "$DESK/umbra_${SHA}_$(basename "$APK")" && echo "Copied -> $DESK"
#
#    (If your Desktop is under OneDrive, replace DESK with that path, e.g.
#     DESK="/mnt/c/Users/<You>/OneDrive/Desktop".)
#  -------------------------------------------------------------------------
#
#  Requirements on the runner: git, zip, and GitHub CLI 'gh' (authenticated:
#  'gh auth status' must be OK). Run from the repo root of MyForkTelegram.
#
#  Two-phase usage so the agent can drop its own report/proof files in between:
#    1) DIR=$(bash collect_umbra_report.sh init <phase> <commit_sha> <ci_run_id>)
#    2) Agent writes 00_REPORT.txt (ENGLISH), 00_CHAT_REPLY.txt (a VERBATIM copy
#       of the agent's own final chat message to the user, ENGLISH), proof/*,
#       commands/commands.log, scripts/*
#    3) bash collect_umbra_report.sh pack "$DIR"
#
#  device/ is an OPTIONAL drop-zone for the USER's real-phone screenshots only.
# =============================================================================
set -euo pipefail

REPO="halllonns93721/MyForkTelegram"
BRANCH="rebrand/umbra"
DELIVERABLES_DIR="${UMBRA_DELIVERABLES_DIR:-$HOME/umbra_deliverables}"

die() { echo "ERROR: $*" >&2; exit 1; }

cmd_init() {
  local phase="${1:?usage: init <phase> <commit_sha> <ci_run_id>}"
  local sha="${2:?commit sha required}"
  local run_id="${3:?ci run id required}"
  local ts name out
  ts="$(date -u +%Y%m%d_%H%M%S)"
  name="umbra_${phase}_${sha}_${ts}"
  out="build_reports/${name}"
  mkdir -p "$out"/{ci/job_logs,ci/artifacts,patches,scripts,proof,commands,device}

  cat > "$out/01_summary.json" <<EOF
{
  "phase": "${phase}",
  "commit": "${sha}",
  "branch": "${BRANCH}",
  "ci_run_id": "${run_id}",
  "ci_run_url": "https://github.com/${REPO}/actions/runs/${run_id}",
  "generated_utc": "${ts}",
  "policy": "artifact-only; agent ships NO apk; user pulls apk from WSL; no emulator/runtime testing in agent env; user tests on real device"
}
EOF
  echo "https://github.com/${REPO}/actions/runs/${run_id}" > "$out/ci/run_url.txt"

  if command -v gh >/dev/null 2>&1; then
    gh run view "$run_id" --repo "$REPO"        > "$out/ci/build_status.txt"     2>&1 || true
    gh run view "$run_id" --repo "$REPO" --log  > "$out/ci/job_logs/full_run.log" 2>&1 || true
    gh run download "$run_id" --repo "$REPO" --dir "$out/ci/artifacts"            2>&1 \
      || echo "no downloadable artifacts for run ${run_id}" > "$out/ci/artifacts/NOTE.txt"
  else
    echo "gh CLI not found - CI logs NOT captured. Install/auth gh." > "$out/ci/job_logs/MISSING.txt"
  fi

  # v7: the agent no longer copies the .apk anywhere. If gh happened to pull an
  # .apk artifact into ci/artifacts, pack will strip it so the report stays small.
  # The USER pulls the real .apk from the runner build output to their Windows
  # Desktop with the WSL command documented in the header of this file.

  cp -f patches/rebrand/*.py "$out/patches/" 2>/dev/null || true
  cp -f apply_all.sh "$out/scripts/"         2>/dev/null || true
  cp -f worklog.md   "$out/"                  2>/dev/null || true
  git show --stat "$sha"  > "$out/ci/commit_${sha}.stat.txt" 2>&1 || true
  git show "$sha"         > "$out/ci/commit_${sha}.diff"     2>&1 || true

  cat > "$out/device/README.txt" <<'EOF'
OPTIONAL - for the USER's real-phone screenshots only. The build agent must NOT
put anything here and must NOT run any emulator/device test itself.
Suggested shots (build stamp == commit SHA, notification survived swipe-away,
HiOS autostart manager opened, battery "unrestricted", always-on VPN for Happ).
Name them 1_*.png .. N_*.png in test order.
EOF

  cat > "$out/00_REPORT.txt" <<'EOF'
# REPORT (agent must OVERWRITE this template) - ENGLISH ONLY.
# Policy: artifact-only. NO emulator/runtime testing in the agent environment.
# The agent ships NO .apk in any archive; the user pulls it from WSL.
# For every change, include:
#   - root cause
#   - file:line references
#   - CI run URL (must be SUCCESS) + commit SHA
#   - how the USER verifies it on the real device (numbered steps)
#   - CI static proof (apksigner verify --print-certs, aapt dump, source grep) -> proof/
EOF

  cat > "$out/00_CHAT_REPLY.txt" <<'EOF'
# CHAT REPLY (agent must OVERWRITE this template) - ENGLISH ONLY.
# Paste here a VERBATIM copy of the exact final message you send to the user in
# chat this task. Same text, no summarising. This preserves the chat report
# inside the archive so the user always has it.
EOF

  echo "$out"
}

cmd_pack() {
  local dir="${1:?usage: pack <dir>}"
  [ -d "$dir" ] || die "folder not found: $dir"
  [ -s "$dir/00_REPORT.txt" ] || die "00_REPORT.txt is empty - write the report first"
  grep -q 'agent must OVERWRITE' "$dir/00_REPORT.txt" && die "00_REPORT.txt is still the template - write real content"
  [ -s "$dir/00_CHAT_REPLY.txt" ] || die "00_CHAT_REPLY.txt is missing/empty - paste your final chat message"
  grep -q 'agent must OVERWRITE' "$dir/00_CHAT_REPLY.txt" && die "00_CHAT_REPLY.txt is still the template - paste your real chat message"
  [ -s "$dir/commands/commands.log" ] || echo "WARNING: commands/commands.log is empty - log every command + output" >&2
  [ -n "$(ls -A "$dir/proof" 2>/dev/null)" ] || echo "WARNING: proof/ is empty - add CI static proof (apksigner/aapt/grep)" >&2

  local base parent
  base="$(basename "$dir")"
  parent="$(cd "$(dirname "$dir")" && pwd)"

  # --- REPORT archive only: no .apk ever ships from the agent -----------------
  # Strip any binary so the single report .zip stays small. The USER copies the
  # real .apk from the runner build output to Windows themselves (see header).
  rm -rf "$dir/apk"                                   # no dedicated apk/ folder
  find "$dir/ci/artifacts" -iname '*.apk' -delete 2>/dev/null || true
  # v7.2.1: do NOT clobber an enriched APK_LOCATION.txt already written by the CI step
  # (which has the resolved absolute path + sha256 + asserted matching sha). Only write
  # the default template if no such file exists yet. Also fix the pull command path
  # (repo-root MyForkTelegram-*.apk, fallback extera-src/TMessagesProj/build/outputs/apk/release/*.apk).
  if [ ! -s "$dir/ci/artifacts/APK_LOCATION.txt" ]; then
    cat > "$dir/ci/artifacts/APK_LOCATION.txt" <<'EOF'
The signed .apk is intentionally NOT included in this (or any) agent archive.
Pull it yourself from the runner (WSL) to your Windows Desktop:

  APK="$(ls -1t MyForkTelegram-arm64-v8a-release-*.apk 2>/dev/null | head -1)"
  [ -z "$APK" ] && APK="$(ls -1t extera-src/TMessagesProj/build/outputs/apk/release/*arm64-v8a*release*.apk 2>/dev/null | head -1)"
  SHA="$(git rev-parse --short HEAD)"
  DESK="$(wslpath "$(cmd.exe /c 'echo %USERPROFILE%' 2>/dev/null | tr -d '\r')")/Desktop"
  cp -f "$APK" "$DESK/umbra_${SHA}_$(basename "$APK")"
EOF
  fi

  # --- determine the next sequential number ----------------------------------
  mkdir -p "$DELIVERABLES_DIR"
  local last next
  last="$(find "$DELIVERABLES_DIR" -maxdepth 1 -name '[0-9][0-9][0-9]_*.zip' 2>/dev/null \
          | sed -E 's#.*/([0-9]{3})_.*#\1#' | sort -n | tail -1)"
  if [ -z "$last" ]; then next="001"; else next="$(printf '%03d' $((10#$last + 1)))"; fi

  # --- build the REPORT .zip -------------------------------------------------
  # Prefer the `zip` CLI; fall back to `python3 -m zipfile` if `zip` is not installed
  # (the self-hosted runner may not have `zip` in PATH).
  local report_zip
  report_zip="$parent/${base}.zip"
  rm -f "$report_zip"
  if command -v zip >/dev/null 2>&1; then
    ( cd "$parent" && zip -r "${base}.zip" "$base" >/dev/null )
  else
    python3 - "$parent" "$base" "$report_zip" <<'PYEOF'
import os, sys, zipfile
parent, base, out = sys.argv[1], sys.argv[2], sys.argv[3]
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for root, dirs, files in os.walk(os.path.join(parent, base)):
        for f in files:
            fp = os.path.join(root, f)
            arc = os.path.relpath(fp, parent)
            z.write(fp, arc)
PYEOF
  fi
  [ -s "$report_zip" ] || { echo "ERROR: failed to create $report_zip (neither zip nor python3 zipfile worked)" >&2; exit 1; }

  local numbered_report store_report_abs
  numbered_report="$DELIVERABLES_DIR/${next}_${base}.zip"
  cp -f "$report_zip" "$numbered_report"
  store_report_abs="$(cd "$DELIVERABLES_DIR" && pwd)/${next}_${base}.zip"
  printf '%s  %s  (report, run: %s)\n' "$next" "${base}.zip" "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    >> "$DELIVERABLES_DIR/INDEX.txt"

  echo "============================================================"
  echo " DONE. ATTACH THE REPORT ZIP DIRECTLY INTO THE CHAT (#${next}):"
  echo "------------------------------------------------------------"
  echo "       $report_zip"
  echo " (No .apk inside - the agent ships no APK. Do NOT leave it in a"
  echo "  workspace/database folder.)"
  echo "------------------------------------------------------------"
  echo " Ordered store (#${next}):"
  echo "       $store_report_abs"
  echo " Index: $(cd "$DELIVERABLES_DIR" && pwd)/INDEX.txt"
  echo "------------------------------------------------------------"
  echo " USER: pull the latest-commit .apk to Windows Desktop from WSL:"
  echo "   APK=\$(ls -1t TMessagesProj/build/outputs/apk/release/*.apk | head -1)"
  echo "   SHA=\$(git rev-parse --short HEAD)"
  echo "   DESK=\$(wslpath \"\$(cmd.exe /c 'echo %USERPROFILE%' | tr -d '\\r')\")/Desktop"
  echo "   cp -f \"\$APK\" \"\$DESK/umbra_\${SHA}_\$(basename \"\$APK\")\""
  echo "============================================================"
}

case "${1:-}" in
  init) shift; cmd_init "$@" ;;
  pack) shift; cmd_pack "$@" ;;
  *) die "usage: $0 {init <phase> <sha> <run_id> | pack <dir>}" ;;
esac
