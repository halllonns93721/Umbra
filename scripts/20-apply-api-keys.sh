#!/usr/bin/env bash
# Write TELEGRAM_APP_ID / TELEGRAM_APP_HASH into the fork's local.properties.
# NagramX reads these from local.properties (or env); NO source patching needed.
#
# STEP 0 REQUIRES the user's own keys (NagramX has no safe built-in pair — the
# build.gradle fallback appId=6 is Telegram's public sample id, ToS-violating).
# Do NOT run this with placeholder values.
set -euo pipefail

SRC="${1:-../extera-src}"
SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
KEYS_FILE="${TG_API_KEYS_FILE:-$SCRIPT_DIR/API_KEYS.local}"
[[ -f "$KEYS_FILE" ]] || { echo "Missing: $KEYS_FILE (copy API_KEYS -> API_KEYS.local, fill TELEGRAM_APP_ID/HASH)"; exit 1; }

# shellcheck disable=SC1090
set -a; . "$KEYS_FILE"; set +a
[[ -n "${TELEGRAM_APP_ID:-}" ]] || { echo "TELEGRAM_APP_ID not set in $KEYS_FILE"; exit 1; }
[[ -n "${TELEGRAM_APP_HASH:-}" ]] || { echo "TELEGRAM_APP_HASH not set in $KEYS_FILE"; exit 1; }
# Refuse obvious placeholders.
if [[ "${TELEGRAM_APP_ID}" == "6" || "${TELEGRAM_APP_ID}" == "4" || "${TELEGRAM_APP_ID}" == "FORK_BUILTIN" ]]; then
  echo "REFUSING placeholder TELEGRAM_APP_ID='${TELEGRAM_APP_ID}'. Provide your own from https://my.telegram.org"; exit 1
fi

LP="$SRC/local.properties"
touch "$LP"; chmod 600 "$LP"
grep -vE '^(TELEGRAM_APP_ID|TELEGRAM_APP_HASH)=' "$LP" > "$LP.tmp" || true
mv "$LP.tmp" "$LP"
{
  echo "TELEGRAM_APP_ID=$TELEGRAM_APP_ID"
  echo "TELEGRAM_APP_HASH=$TELEGRAM_APP_HASH"
} >> "$LP"

echo "Wrote TELEGRAM_APP_ID/HASH into $LP"
echo "Rebuild: bash scripts/30-build-arm64-release.sh $SRC"
