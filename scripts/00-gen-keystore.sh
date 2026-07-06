#!/usr/bin/env bash
# Generate the release signing keystore for the tg-fork (idempotent).
# - Interactive locally (prompts for passwords).
# - Non-interactive in CI (reads TG_KS_PASS / TG_KEY_PASS / TG_KS_ALIAS env).
# Produces:
#   <KEYSTORE_DIR>/tgfork.jks                  (the keystore)
#   keystore.properties                        (paths + creds, gitignored, chmod 600)
#   local.properties.fragment                  (KEYSTORE_PASS/ALIAS_NAME/ALIAS_PASS for NagramX)
#
# IDEMPOTENCY:
#   - TG_KS_REUSE=1 (stable CI mode): the keystore was decoded from TG_KS_BASE64
#     by the caller and ALREADY contains the alias. NEVER run keytool -genkeypair.
#     Just verify the keystore + alias, (re)write keystore.properties + fragment
#     from the env vars, and exit 0.
#   - General guard: even without TG_KS_REUSE, before generating we check whether
#     the alias already exists in the keystore and skip generation if so. This
#     makes the script safe to re-run on a persistent $HOME (self-hosted runner).
set -euo pipefail

KEYSTORE_DIR="${TG_KEYSTORE_DIR:-$HOME/.android/tg-fork-keystore}"
mkdir -p "$KEYSTORE_DIR"
KEYSTORE="$KEYSTORE_DIR/tgfork.jks"

cd "$(dirname "$0")/.."

command -v keytool >/dev/null || { echo "keytool not found — install JDK 21 first."; exit 1; }

# ---------------------------------------------------------------------------
# STABLE REUSE MODE (TG_KS_REUSE=1):
# Caller already decoded the keystore from TG_KS_BASE64. The alias exists.
# Do NOT generate. Verify + write properties + exit 0.
# ---------------------------------------------------------------------------
if [[ "${TG_KS_REUSE:-0}" == "1" ]]; then
  if [[ ! -f "$KEYSTORE" ]]; then
    echo "::error::TG_KS_REUSE=1 but keystore not found at $KEYSTORE"
    echo "::error::The caller must decode TG_KS_BASE64 to this path before calling this script."
    exit 1
  fi
  KS_PASS="${TG_KS_PASS:?TG_KS_PASS required when TG_KS_REUSE=1}"
  KEY_PASS="${TG_KEY_PASS:-$KS_PASS}"
  ALIAS="${TG_KS_ALIAS:-tgfork}"
  # Verify the alias is present in the keystore.
  if keytool -list -keystore "$KEYSTORE" -alias "$ALIAS" -storepass "$KS_PASS" >/dev/null 2>&1; then
    echo "::notice::Reusing stable keystore (alias '$ALIAS' present) — skipping genkeypair."
  else
    echo "::error::TG_KS_REUSE=1 but alias '$ALIAS' not found in keystore $KEYSTORE"
    echo "::error::Check that TG_KS_BASE64 / TG_KS_ALIAS / TG_KS_PASS secrets are consistent."
    exit 1
  fi
  # (Re)write keystore.properties + fragment from env so downstream has current creds.
  cat > keystore.properties <<EOF
storeFile=$KEYSTORE
storePassword=$KS_PASS
keyAlias=$ALIAS
keyPassword=$KEY_PASS
EOF
  chmod 600 keystore.properties
  cat > local.properties.fragment <<EOF
KEYSTORE_PASS=$KS_PASS
ALIAS_NAME=$ALIAS
ALIAS_PASS=$KEY_PASS
EOF
  chmod 600 local.properties.fragment
  echo "Keystore:   $KEYSTORE (reused, stable)"
  echo "Properties: $(pwd)/keystore.properties (chmod 600)"
  exit 0
fi

# ---------------------------------------------------------------------------
# GENERATE MODE (interactive local, or CI generate-stable):
# ---------------------------------------------------------------------------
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

# --- General idempotency guard: skip genkeypair if alias already exists ---
# (On a self-hosted runner $HOME persists, so a prior run may have created it.)
if [[ -f "$KEYSTORE" ]] && keytool -list -keystore "$KEYSTORE" -alias "$ALIAS" -storepass "$KS_PASS" >/dev/null 2>&1; then
  echo "::notice::Keystore alias '$ALIAS' already present — reusing, skipping genkeypair."
else
  # Generate (keystore may not exist yet, or alias missing). Safe: -genkeypair
  # creates the keystore file if absent, and adds the alias.
  keytool -genkeypair -v \
    -keystore "$KEYSTORE" -storetype PKCS12 \
    -alias "$ALIAS" -keyalg RSA -keysize 4096 -validity 10000 \
    -storepass "$KS_PASS" -keypass "$KEY_PASS" \
    -dname "CN=$CN, OU=tgfork, O=tgfork, L=NA, ST=NA, C=NA"
fi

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
