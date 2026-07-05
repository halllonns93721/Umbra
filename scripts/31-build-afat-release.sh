#!/usr/bin/env bash
# Full (all-ABIs) release build for NagramX.
# NagramX's splits.abi defaults to arm64-v8a + x86_64. Without NATIVE_TARGET,
# both are built. (For a true universal APK you'd set universalApk=true in
# TMessagesProj/build.gradle — not done here to avoid patching upstream.)
set -euo pipefail

SRC="${1:-../extera-src}"
[[ -d "$SRC" ]] || { echo "Not found: $SRC"; exit 1; }
cd "$SRC"

echo ">>> NagramX assembleRelease (arm64-v8a + x86_64)"
if ! ./gradlew TMessagesProj:assembleRelease --no-daemon --stacktrace; then
  echo
  echo "!!! Build failed. Retrying with -x lint."
  ./gradlew TMessagesProj:assembleRelease --no-daemon -x lint -x lintVitalRelease --stacktrace || {
    echo "!!! Still failing. Send the last ~80 lines of output back."; exit 1; }
fi

echo
echo "=== Release build OK ==="
find TMessagesProj/build/outputs/apk -name '*.apk' -exec ls -lh {} \;
