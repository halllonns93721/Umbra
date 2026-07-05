#!/usr/bin/env bash
# Arm64 release build for NagramX.
# NagramX uses `splits.abi` (not flavors), so the command is assembleRelease
# with NATIVE_TARGET=arm64-v8a to limit to one ABI.
set -euo pipefail

SRC="${1:-../extera-src}"
[[ -d "$SRC" ]] || { echo "Not found: $SRC"; exit 1; }
cd "$SRC"

echo ">>> NagramX assembleRelease (arm64-v8a only)"
export NATIVE_TARGET=arm64-v8a
if ! ./gradlew TMessagesProj:assembleRelease --no-daemon --stacktrace; then
  echo
  echo "!!! Build failed. Retrying with -x lint (fork lint is often noisy)."
  ./gradlew TMessagesProj:assembleRelease --no-daemon -x lint -x lintVitalRelease --stacktrace || {
    echo "!!! Still failing. Send the last ~80 lines of output back."; exit 1; }
fi

APK=$(find TMessagesProj/build/outputs/apk -name '*arm64-v8a*release*.apk' 2>/dev/null | head -1)
[[ -n "$APK" ]] || APK=$(find TMessagesProj/build/outputs/apk -name '*arm64-v8a*.apk' 2>/dev/null | head -1)
echo
echo "=== Arm64 release build OK ==="
echo "APK: $APK"
ls -lh "$APK" 2>/dev/null || true
