#!/usr/bin/env bash
# Clone the base fork (AyuGram4A by default) with all submodules.
# Override base with: TG_FORK_BASE=https://github.com/exteraSquad/exteraGram.git
set -euo pipefail

BASE_REPO="${TG_FORK_BASE:-https://github.com/AyuGram/AyuGram4A.git}"
DEST="${1:-../extera-src}"

echo "Base repo: $BASE_REPO"
echo "Destination: $DEST"

if [[ -d "$DEST/.git" ]]; then
  echo "Destination already cloned. Pulling + updating submodules."
  git -C "$DEST" pull --ff-only
  git -C "$DEST" submodule update --init --recursive
else
  git clone --recursive "$BASE_REPO" "$DEST"
fi

cd "$DEST"
git submodule update --init --recursive

SHA=$(git rev-parse HEAD)
TAG=$(git describe --tags 2>/dev/null || echo "(no tag)")
echo
echo "=== Base fork pinned ==="
echo "URL:  $BASE_REPO"
echo "SHA:  $SHA"
echo "Tag:  $TAG"
echo "Record these in CHECKPOINT_STEP0.md."
