#!/usr/bin/env bash
# ci/umbra_deliver_report.sh
#
# Push the TEXT report bundle to the `reports` branch so it can be read straight
# from GitHub (no MCP bridge / tunnel needed).
#
# Called at the END of ci/umbra_pack_report.sh, NON-FATALLY:
#     bash "$(dirname "$0")/umbra_deliver_report.sh" "$BUNDLE_DIR" || true
#
# Delivers the contents of $BUNDLE_DIR (00_REPORT.txt, 00_CHAT_REPLY.txt,
# worklog.md, 01_summary.json, proof/*, patches/*). NEVER contains the APK.
#
# Layout on `reports`:
#     run_<run#>_<short>/   full bundle for this run
#     latest/               copy of the newest run (stable read path)
# Only the newest $KEEP (default 40) run_* dirs are kept -> branch stays tiny
# forever, so the number of future reports is effectively unlimited.
#
# SAFETY / DESIGN (v2 — isolated):
#  - Does ALL git work in a throwaway clone in a temp dir. The main checkout's
#    .git is NEVER mutated (build.yml uses fetch-depth:0; we must not shallow it
#    or leave worktree residue). We only READ its persisted auth header.
#  - Always exits 0. A clone/push failure leaves the build GREEN and does NOT
#    bump the section-7 red counter.
#  - Target branch `reports` is NOT in build.yml triggers, commit carries
#    [skip ci], and GITHUB_TOKEN pushes never trigger workflows -> no build loop.
#
# Env (from the Actions job / Pack step): GITHUB_WORKSPACE, GITHUB_RUN_NUMBER, SHORT.
set -uo pipefail

BUNDLE_DIR="${1:-}"
BR="reports"
KEEP="${UMBRA_REPORTS_KEEP:-40}"
RUN_NO="${GITHUB_RUN_NUMBER:-0}"
SHORT="${SHORT:-unknown}"
WS="${GITHUB_WORKSPACE:-$(pwd)}"
REPO_URL="https://github.com/halllonns93721/MyForkTelegram"

TMP=""
cleanup() { [ -n "$TMP" ] && rm -rf "$TMP" 2>/dev/null || true; }
trap cleanup EXIT

if [ -z "$BUNDLE_DIR" ] || [ ! -d "$WS/$BUNDLE_DIR" ]; then
  echo "Umbra deliver: bundle '$WS/$BUNDLE_DIR' not found - skip (non-fatal)."
  exit 0
fi

# Reuse the checkout's persisted auth header WITHOUT mutating the main repo.
AUTH="$(git -C "$WS" config --get-regexp '^http\..*\.extraheader$' 2>/dev/null | head -n1 | sed -E 's/^[^ ]+ //')"

# git wrapper that injects the auth header only when we have one.
gitx() {
  if [ -n "$AUTH" ]; then
    git -c "http.extraheader=$AUTH" "$@"
  else
    git "$@"
  fi
}

if [ -z "$AUTH" ]; then
  echo "Umbra deliver: no persisted auth header found; clone of private repo will likely fail (non-fatal)."
fi

TMP="$(mktemp -d)"
if ! gitx clone --depth 1 --branch "$BR" --single-branch "$REPO_URL" "$TMP/r" 2>/dev/null; then
  echo "Umbra deliver: clone of '$BR' failed - skip (non-fatal)."
  exit 0
fi

cd "$TMP/r" || exit 0
DEST="run_${RUN_NO}_${SHORT}"
rm -rf "$DEST" latest
mkdir -p "$DEST" latest
cp -r "$WS/$BUNDLE_DIR/." "$DEST/" 2>/dev/null || true
cp -r "$WS/$BUNDLE_DIR/." "latest/" 2>/dev/null || true
# keep only the newest $KEEP run_* dirs
ls -1dt run_* 2>/dev/null | tail -n +"$((KEEP + 1))" | xargs -r rm -rf

git add -A
if git -c user.email=umbra-ci@users.noreply.github.com -c user.name=umbra-ci \
     commit -m "report: run #${RUN_NO} ${SHORT} [skip ci]" 2>/dev/null; then
  if gitx push origin "HEAD:$BR" 2>/dev/null; then
    echo "Umbra deliver: pushed report for run #${RUN_NO} (${SHORT}) to '$BR' ($DEST + latest/)."
  else
    echo "Umbra deliver: push failed - non-fatal."
  fi
else
  echo "Umbra deliver: nothing new to commit."
fi
exit 0
