#!/usr/bin/env bash
# ci/umbra_verify_awg_aar.sh — v8.7 E2 (patch 109 pivot): AAR sha256 CI gate.
#
# Scans the Gradle modules cache for amneziawg-android-2.3.7.aar, asserts
# exactly 1 file, correct name, correct size (13107807), and correct sha256.
# Hard-FAILs on any mismatch. Called from ci/umbra_pack_report.sh.
#
# PIN: b08c96190d34244626cad1db79618f1658481974a829a2c42527d7a6989c3429
# SIZE: 13107807 bytes
set -euo pipefail
PIN='b08c96190d34244626cad1db79618f1658481974a829a2c42527d7a6989c3429'
EXPECTED_SIZE=13107807
GH="${GRADLE_USER_HOME:-$HOME/.gradle}"
AARDIR="$GH/caches/modules-2/files-2.1/com.zaneschepke/amneziawg-android/2.3.7"
mapfile -t AARS < <(find "$AARDIR" -type f -name 'amneziawg-android-2.3.7.aar' 2>/dev/null || true)
if [ "${#AARS[@]}" -eq 0 ]; then echo "AWG PIN GATE FAIL: zero amneziawg-android-2.3.7.aar found under $AARDIR" >&2; exit 1; fi
if [ "${#AARS[@]}" -gt 1 ]; then echo "AWG PIN GATE FAIL: found ${#AARS[@]} .aar: ${AARS[*]}" >&2; exit 1; fi
AAR="${AARS[0]}"
SIZE="$(stat -c%s "$AAR")"
if [ "$SIZE" != "$EXPECTED_SIZE" ]; then echo "AWG PIN GATE FAIL: size $SIZE != $EXPECTED_SIZE ($AAR)" >&2; exit 1; fi
echo "AWG PIN GATE: AAR=$AAR size=$SIZE"
bash "$(dirname "$0")/umbra_pin_sha256.sh" --verify "$PIN" "$AAR"   # PIN_OK -> exit 0, PIN_MISMATCH -> exit 1
echo "AWG PIN GATE: PASS (name OK, size OK, sha256 OK)"
