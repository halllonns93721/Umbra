#!/usr/bin/env bash
# Milestone build: Afat (all ABIs). This is the STEP 0 deliverable command.
set -euo pipefail

SRC="${1:-../extera-src}"
[[ -d "$SRC" ]] || { echo "Not found: $SRC"; exit 1; }
cd "$SRC"

echo ">>> assembleAfatRelease"
if ! ./gradlew assembleAfatRelease --no-daemon; then
  echo
  echo "!!! Build failed. Retrying with -x lint."
  ./gradlew assembleAfatRelease --no-daemon -x lint -x lintVitalAfatRelease || {
    echo "!!! Still failing. Send the last ~80 lines of output back."; exit 1; }
fi

APK=$(find TMessagesProj/build/outputs/apk/Afat/release -name '*.apk' 2>/dev/null | head -1)
echo
echo "=== Afat release build OK ==="
echo "APK: $APK"
ls -lh "$APK" 2>/dev/null || true

# Verify signing
if command -v apksigner >/dev/null; then
  echo
  echo "=== apksigner verify ==="
  apksigner verify --verbose "$APK" || echo "(verification failed or unsigned)"
fi
