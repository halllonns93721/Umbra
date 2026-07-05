#!/usr/bin/env bash
# Install the generated keystore into a cloned NagramX fork, WITHOUT touching
# any upstream source line.
#
# NagramX (TMessagesProj/build.gradle) reads signing creds from local.properties:
#     KEYSTORE_PASS / ALIAS_NAME / ALIAS_PASS
# and expects the keystore at TMessagesProj/release.keystore (a 2726 B placeholder
# ships in the repo). We overwrite the placeholder with our keystore and merge
# the signing props into fork-root local.properties. No source edits. No patches.
set -euo pipefail

SRC="${1:-../extera-src}"
[[ -d "$SRC" ]] || { echo "Not found: $SRC"; exit 1; }
SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

KS_PROPS="$SCRIPT_DIR/keystore.properties"
FRAG="$SCRIPT_DIR/local.properties.fragment"
[[ -f "$KS_PROPS" ]] || { echo "Missing: $KS_PROPS — run scripts/00-gen-keystore.sh first."; exit 1; }

# Load keystore.properties to find the keystore file path.
declare -A KP
while IFS='=' read -r k v; do [[ -z "$k" || "$k" =~ ^# ]] && continue; KP["$k"]="$v"; done < "$KS_PROPS"
STORE_FILE="${KP[storeFile]}"
[[ -f "$STORE_FILE" ]] || { echo "Keystore not found at: $STORE_FILE"; exit 1; }

# 1. Overwrite the fork's placeholder keystore.
DEST_KS="$SRC/TMessagesProj/release.keystore"
mkdir -p "$(dirname "$DEST_KS")"
cp -f "$STORE_FILE" "$DEST_KS"
echo "Installed keystore -> $DEST_KS"

# 2. Merge signing props into fork-root local.properties (idempotent).
LP="$SRC/local.properties"
touch "$LP"
chmod 600 "$LP"

# Remove any prior KEYSTORE_PASS/ALIAS_NAME/ALIAS_PASS lines, then append fresh.
grep -vE '^(KEYSTORE_PASS|ALIAS_NAME|ALIAS_PASS)=' "$LP" > "$LP.tmp" || true
mv "$LP.tmp" "$LP"
if [[ -f "$FRAG" ]]; then
  cat "$FRAG" >> "$LP"
fi

# Ensure sdk.dir is present (CI sets ANDROID_HOME; local builds need it too).
if ! grep -q '^sdk\.dir=' "$LP"; then
  echo "sdk.dir=${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}" >> "$LP"
fi

echo "Wrote/merged $LP (chmod 600)"
echo
echo "Verify:"
echo "  ls -lh $DEST_KS"
echo "  cat $LP   # check KEYSTORE_PASS/ALIAS_NAME/ALIAS_PASS + sdk.dir present"
