#!/usr/bin/env bash
# Clone the base fork at the pinned SHA from fork.meta (single source of truth).
# Usage: scripts/10-clone-base.sh [dest]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
META="$SCRIPT_DIR/fork.meta"
[[ -f "$META" ]] || { echo "Missing: $META"; exit 1; }

# shellcheck disable=SC1090
. "$META"
DEST="${1:-../extera-src}"

echo "Fork:   $FORK_URL"
echo "Branch: $FORK_BRANCH"
echo "SHA:    $FORK_SHA"
echo "Dest:   $DEST"

if [[ -d "$DEST/.git" ]]; then
  echo "Destination exists. Hard-resetting to pinned SHA."
  git -C "$DEST" fetch --depth=1 origin "$FORK_SHA"
  git -C "$DEST" checkout -f "$FORK_SHA"
else
  git clone --depth=1 --branch "$FORK_BRANCH" "$FORK_URL" "$DEST"
  git -C "$DEST" fetch --depth=1 origin "$FORK_SHA"
  git -C "$DEST" checkout -f "$FORK_SHA"
fi

cd "$DEST"
git submodule update --init --recursive --depth=1 || {
  echo "WARNING: submodule update had non-fatal issues (some forks pin huge submodules)."
  echo "Re-running with --recommend-shallow off…"
  git submodule update --init --recursive || true
}

SHA=$(git rev-parse HEAD)
TAG=$(git describe --tags 2>/dev/null || echo "(no tag)")
echo
echo "=== Base fork checked out ==="
echo "URL:  $FORK_URL"
echo "SHA:  $SHA  (pinned: $FORK_SHA)"
echo "Tag:  $TAG"
[[ "$SHA" == "$FORK_SHA" ]] || echo "WARNING: HEAD ($SHA) != pinned ($FORK_SHA)"
echo "Record these in CHECKPOINT_STEP0.md."
