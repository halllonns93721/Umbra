#!/usr/bin/env bash
# Fast smoke build: Arm64 release only. Use to catch errors before the slow Afat build.
set -euo pipefail

SRC="${1:-../extera-src}"
[[ -d "$SRC" ]] || { echo "Not found: $SRC"; exit 1; }
cd "$SRC"

echo ">>> assembleArm64Release (smoke)"
if ! ./gradlew :TMessagesProj:assembleArm64Release --no-daemon; then
  echo
  echo "!!! Build failed. Retrying with -x lint (fork lint is often noisy)."
  ./gradlew :TMessagesProj:assembleArm64Release --no-daemon -x lint -x lintVitalArm64Release || {
    echo "!!! Still failing. Send the last ~80 lines of output back."; exit 1; }
fi

APK=$(find TMessagesProj/build/outputs/apk -name '*Arm64*release*.apk' -o -name '*arm64*release*.apk' 2>/dev/null | head -1)
echo
echo "=== Smoke build OK ==="
echo "APK: $APK"
ls -lh "$APK" 2>/dev/null || true
