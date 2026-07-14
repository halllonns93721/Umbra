#!/usr/bin/env bash
# =============================================================================
#  Umbra — CI report bundler
#  Run at the END of every FULLY-VERIFIED task to produce a single .zip with a
#  thorough report + all patches/scripts + CI (build/workflow/actions) logs
#  + worklog.md + device screenshots.
#
#  Requirements on the runner: git, zip, and GitHub CLI `gh` (authenticated:
#  `gh auth status` must be OK). Run from the repo root of MyForkTelegram.
#
#  Two-phase usage so the agent can drop its own report/proof files in between:
#
#    1) DIR=$(bash collect_umbra_report.sh init <phase> <commit_sha> <ci_run_id>)
#         -> creates build_reports/<name>/, pulls CI logs + artifacts + patches
#            + commit diff + worklog.md, and prints the folder path.
#
#    2) Agent writes into that folder:
#         $DIR/00_REPORT.txt        (thorough human report, RUSSIAN)
#         $DIR/proof/*              (aapt / grep / dumpsys / apksigner outputs)
#         $DIR/commands/commands.log(every shell command run + its output)
#         $DIR/scripts/*            (any extra .py/.sh generated this task)
#         $DIR/device/*            (device screenshots/photos; user may add too)
#
#    3) bash collect_umbra_report.sh pack "$DIR"
#         -> validates required files exist, then zips to build_reports/<name>.zip
# =============================================================================
set -euo pipefail

REPO="halllonns93721/MyForkTelegram"
BRANCH="rebrand/umbra"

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

  # --- metadata ---
  cat > "$out/01_summary.json" <<EOF
{
  "phase": "${phase}",
  "commit": "${sha}",
  "branch": "${BRANCH}",
  "ci_run_id": "${run_id}",
  "ci_run_url": "https://github.com/${REPO}/actions/runs/${run_id}",
  "generated_utc": "${ts}"
}
EOF
  echo "https://github.com/${REPO}/actions/runs/${run_id}" > "$out/ci/run_url.txt"

  # --- CI: status, full logs, artifacts (gh must be authenticated) ---
  if command -v gh >/dev/null 2>&1; then
    gh run view "$run_id" --repo "$REPO"        > "$out/ci/build_status.txt"     2>&1 || true
    gh run view "$run_id" --repo "$REPO" --log  > "$out/ci/job_logs/full_run.log" 2>&1 || true
    gh run download "$run_id" --repo "$REPO" --dir "$out/ci/artifacts"            2>&1 \
      || echo "no downloadable artifacts for run ${run_id}" > "$out/ci/artifacts/NOTE.txt"
  else
    echo "gh CLI not found — CI logs NOT captured. Install/auth gh." > "$out/ci/job_logs/MISSING.txt"
  fi

  # --- source patches + apply_all.sh + worklog + commit diff ---
  cp -f patches/rebrand/*.py "$out/patches/" 2>/dev/null || true
  cp -f apply_all.sh "$out/scripts/"         2>/dev/null || true
  cp -f worklog.md   "$out/"                  2>/dev/null || true
  git show --stat "$sha"  > "$out/ci/commit_${sha}.stat.txt" 2>&1 || true
  git show "$sha"         > "$out/ci/commit_${sha}.diff"     2>&1 || true

  # --- device screenshots drop-zone ---
  cat > "$out/device/README.txt" <<'EOF'
Drop device screenshots / photos here (build stamp == commit SHA, notification
survived swipe-away, HiOS autostart manager opened, battery "unrestricted",
always-on VPN for Happ). Name them 1_*.png .. N_*.png in test order.
EOF

  # --- report template (agent OVERWRITES this with real content, in Russian) ---
  cat > "$out/00_REPORT.txt" <<'EOF'
# ОТЧЁТ (заполнить агенту, на русском) — перезаписать этот шаблон.
# По каждой правке обязательно:
#   - root cause (первопричина)
#   - файлы:строки
#   - CI run URL (SUCCESS) + commit SHA
#   - как проверить на устройстве (шаги)
#   - доказательства (aapt / grep собранного исходника / dumpsys / apksigner) -> папка proof/
EOF

  echo "$out"
}

cmd_pack() {
  local dir="${1:?usage: pack <dir>}"
  [ -d "$dir" ] || die "folder not found: $dir"
  # sanity checks — never ship an empty/placeholder report
  [ -s "$dir/00_REPORT.txt" ] || die "00_REPORT.txt is empty — write the report first"
  grep -q 'заполнить агенту' "$dir/00_REPORT.txt" && die "00_REPORT.txt is still the template — write real content"
  [ -n "$(ls -A "$dir/proof" 2>/dev/null)" ] || echo "WARNING: proof/ is empty — static/device proofs missing" >&2
  [ -n "$(ls -A "$dir/device" 2>/dev/null | grep -v '^README.txt$')" ] || echo "WARNING: device/ has no screenshots yet" >&2

  local base
  base="$(basename "$dir")"
  ( cd "$(dirname "$dir")" && zip -r "${base}.zip" "$base" >/dev/null )
  echo "DONE -> $(dirname "$dir")/${base}.zip"
}

case "${1:-}" in
  init) shift; cmd_init "$@" ;;
  pack) shift; cmd_pack "$@" ;;
  *) die "usage: $0 {init <phase> <sha> <run_id> | pack <dir>}" ;;
esac
