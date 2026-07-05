#!/usr/bin/env bash
# Install the most recently built release APK to a connected Android 14 device.
set -euo pipefail

SRC="${1:-../extera-src}"
command -v adb >/dev/null || { echo "adb not found — install platform-tools."; exit 1; }

APK=$(find "$SRC/TMessagesProj/build/outputs/apk" -name '*release*.apk' -printf '%T@ %p\n' 2>/dev/null \
      | sort -rn | head -1 | awk '{print $2}')
[[ -n "$APK" ]] || { echo "No release APK found under $SRC/TMessagesProj/build/outputs/apk"; exit 1; }

echo "Installing: $APK"
adb devices -l
adb install -r "$APK"
echo
echo "If Android 14 refuses install, allow 'Install unknown apps' for your source,"
echo "or run: adb install -r -d --force-queryable \"$APK\""
echo "Open the app (AyuGram icon) and log in with YOUR account."
