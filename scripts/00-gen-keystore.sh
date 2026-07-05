#!/usr/bin/env bash
# Generate the release signing keystore for the tg-fork.
# - Interactive locally (prompts for passwords).
# - Non-interactive in CI (reads TG_KS_PASS / TG_KEY_PASS / TG_KS_ALIAS env).
# Produces:
#   <KEYSTORE_DIR>/tgfork.jks                  (the keystore)
#   keystore.properties                        (paths + creds, gitignored, chmod 600)
#   local.properties.fragment                  (KEYSTORE_PASS/ALIAS_NAME/ALIAS_PASS for NagramX)
set -euo pipefail

KEYSTORE_DIR="${TG_KEYSTORE_DIR:-$HOME/.android/tg-fork-keystore}"
mkdir -p "$KEYSTORE_DIR"
KEYSTORE="$KEYSTORE_DIR/tgfork.jks"

cd "$(dirname "$0")/.."

if [[ -f "$KEYSTORE" && -f keystore.properties && "${TG_KS_REUSE:-0}" == "1" ]]; then
  echo "Reusing existing keystore: $KEYSTORE"
  # Still (re)write the fragment so downstream install step has current creds.
  if [[ -f keystore.properties ]]; then
    declare -A KP
    while IFS='=' read -r k v; do [[ -z "$k" || "$k" =~ ^# ]] && continue; KP["$k"]="$v"; done < keystore.properties
    cat > local.properties.fragment <<EOF
KEYSTORE_PASS=${KP[storePassword]}
ALIAS_NAME=${KP[keyAlias]}
ALIAS_PASS=${KP[keyPassword]}
EOF
    chmod 600 local.properties.fragment
  fi
  exit 0
fi

# --- Credentials ---
if [[ -n "${TG_KS_PASS:-}" ]]; then
  KS_PASS="$TG_KS_PASS"
  KEY_PASS="${TG_KEY_PASS:-$KS_PASS}"
  ALIAS="${TG_KS_ALIAS:-tgfork}"
  CN="${TG_KS_CN:-tgfork}"
else
  if [[ -f "$KEYSTORE" && -f keystore.properties ]]; then
    echo "Keystore already exists: $KEYSTORE"; echo "keystore.properties already present. Aborting to avoid overwrite."; exit 0
  fi
  read -rsp "Keystore password: " KS_PASS; echo
  read -rsp "Key password (blank = same as keystore): " KEY_PASS; echo
  KEY_PASS="${KEY_PASS:-$KS_PASS}"
  read -p "Alias [tgfork]: " ALIAS; ALIAS="${ALIAS:-tgfork}"
  read -p "Common Name (CN) [tgfork]: " CN; CN="${CN:-tgfork}"
fi

command -v keytool >/dev/null || { echo "keytool not found — install JDK 21 first."; exit 1; }

keytool -genkeypair -v \
  -keystore "$KEYSTORE" -storetype PKCS12 \
  -alias "$ALIAS" -keyalg RSA -keysize 4096 -validity 10000 \
  -storepass "$KS_PASS" -keypass "$KEY_PASS" \
  -dname "CN=$CN, OU=tgfork, O=tgfork, L=NA, ST=NA, C=NA"

cat > keystore.properties <<EOF
storeFile=$KEYSTORE
storePassword=$KS_PASS
keyAlias=$ALIAS
keyPassword=$KEY_PASS
EOF
chmod 600 keystore.properties

# Fragment consumed by 15-install-keystore.sh — NagramX property names.
cat > local.properties.fragment <<EOF
KEYSTORE_PASS=$KS_PASS
ALIAS_NAME=$ALIAS
ALIAS_PASS=$KEY_PASS
EOF
chmod 600 local.properties.fragment

echo
echo "Keystore:   $KEYSTORE"
echo "Properties: $(pwd)/keystore.properties (chmod 600)"
echo "Fragment:   $(pwd)/local.properties.fragment (NagramX signing keys)"
echo
echo "Keep the keystore safe. Losing it means you cannot update the installed app."
