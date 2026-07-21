#!/usr/bin/env bash
# ci/umbra_deliver_report.sh
#
# Push the TEXT report bundle to the `reports` branch so it can be read straight
# from GitHub (no MCP bridge / tunnel needed).
#
# Called at the END of ci/umbra_pack_report.sh, NON-FATALLY:
#     bash "$(dirname "$0")/umbra_deliver_report.sh" "$BUNDLE_DIR" || true
#
# What it delivers: the contents of $BUNDLE_DIR (00_REPORT.txt, 00_CHAT_REPLY.txt,
# worklog.md, 01_summary.json, proof/*, patches/*) — i.e. the report allowlist.
# It NEVER contains the APK (the APK is ~60 MB and lives only in the runner
# delivery dir + the draft release).
#
# Layout on the `reports` branch:
#     run_<run#>_<short>/   full bundle for this run
#     latest/               copy of the newest run (stable path for reading)
# Only the newest $KEEP (default 40) run_* dirs are kept — so the branch stays
# tiny forever and the number of future reports is effectively unlimited.
#
# SAFETY / DESIGN:
#  - Always exits 0. A push failure (VPN/network) leaves the build GREEN and does
#    NOT increment the section-7 red counter.
#  - Reuses the buildkit checkout's persisted GITHUB_TOKEN creds (contents:write).
#  - Target branch `reports` is NOT in build.yml push triggers, the commit carries
#    [skip ci], and pushes made with GITHUB_TOKEN never trigger workflows -> there
#    is no build loop.
#
# Env (provided by the Actions job / Pack step): GITHUB_WORKSPACE, GITHUB_RUN_NUMBER, SHORT.
set -uo pipefail

BUNDLE_DIR="${1:-}"
BR="reports"
KEEP="${UMBRA_REPORTS_KEEP:-40}"
RUN_NO="${GITHUB_RUN_NUMBER:-0}"
SHORT="${SHORT:-unknown}"
WS="${GITHUB_WORKSPACE:-$(pwd)}"

if [ -z "$BUNDLE_DIR" ] || [ ! -d "$WS/$BUNDLE_DIR" ]; then
  echo "Umbra deliver: bundle dir '$WS/$BUNDLE_DIR' not found - skipping (non-fatal)."
  exit 0
fi

cd "$WS" || exit 0
git worktree prune 2>/dev/null || true

if ! git fetch origin "+refs/heads/$BR:refs/remotes/origin/$BR" --depth 1 2>/dev/null; then
  echo "Umbra deliver: fetch $BR failed - skipping (non-fatal)."
  exit 0
fi

WT="$(mktemp -d)"
if ! git worktree add -f --detach "$WT" "origin/$BR" 2>/dev/null; then
  echo "Umbra deliver: worktree add failed - skipping (non-fatal)."
  rm -rf "$WT" 2>/dev/null || true
  exit 0
fi

DEST="run_${RUN_NO}_${SHORT}"
(
  cd "$WT" || exit 0
  rm -rf "$DEST" latest
  mkdir -p "$DEST" latest
  cp -r "$WS/$BUNDLE_DIR/." "$DEST/" 2>/dev/null || true
  cp -r "$WS/$BUNDLE_DIR/." "latest/" 2>/dev/null || true
  # keep only the newest $KEEP run_* dirs (branch stays small forever)
  ls -1dt run_* 2>/dev/null | tail -n +"$((KEEP + 1))" | xargs -r rm -rf
  git add -A
  if git -c user.email=umbra-ci@users.noreply.github.com -c user.name=umbra-ci \
       commit -m "report: run #${RUN_NO} ${SHORT} [skip ci]" 2>/dev/null; then
    if git push origin "HEAD:$BR" 2>/dev/null; then
      echo "Umbra deliver: pushed report for run #${RUN_NO} (${SHORT}) to '$BR' ($DEST + latest/)."
    else
      echo "Umbra deliver: push failed - non-fatal."
    fi
  else
    echo "Umbra deliver: nothing new to commit."
  fi
)

cd "$WS" 2>/dev/null || true
git worktree remove --force "$WT" 2>/dev/null || true
rm -rf "$WT" 2>/dev/null || true
exit 0
