#!/usr/bin/env bash
# Clone the base fork at the LIVE tip of FORK_BRANCH from fork.meta.
# Records the resolved SHA (for the checkpoint) but does NOT pin it — next
# build always tracks the live branch tip.
# Usage: scripts/10-clone-base.sh [dest]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
META="$SCRIPT_DIR/fork.meta"
[[ -f "$META" ]] || { echo "Missing: $META"; exit 1; }
# shellcheck disable=SC1090
. "$META"

DEST="${1:-../extera-src}"
echo "Fork:   $FORK_URL"
echo "Branch: $FORK_BRANCH (LIVE tip — not pinned)"
echo "Dest:   $DEST"

if [[ -d "$DEST/.git" ]]; then
  echo "Destination exists. Fetching + resetting to live branch tip."
  git -C "$DEST" fetch origin "$FORK_BRANCH"
  git -C "$DEST" checkout -f "$FORK_BRANCH"
  git -C "$DEST" reset --hard "origin/$FORK_BRANCH"
else
  git clone --branch "$FORK_BRANCH" "$FORK_URL" "$DEST"
fi

cd "$DEST"
git submodule update --init --recursive --depth=1 || {
  echo "WARNING: submodule update had non-fatal issues; retrying full…"
  git submodule update --init --recursive || true
}

SHA=$(git rev-parse HEAD)
DATE=$(git log -1 --format=%cI)
MSG=$(git log -1 --format=%s)
echo
echo "=== Base fork checked out (LIVE) ==="
echo "URL:    $FORK_URL"
echo "Branch: $FORK_BRANCH"
echo "SHA:    $SHA"
echo "Date:   $DATE"
echo "Msg:    $MSG"
echo
echo "Record SHA '$SHA' in CHECKPOINT_STEP0.md."
