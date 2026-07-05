#!/usr/bin/env bash
# Swap APP_ID / APP_HASH in the fork to your own keys.
# STEP 0 does NOT use this (uses fork built-in keys). Use after you obtain keys
# from https://my.telegram.org.
set -euo pipefail

SRC="${1:-../extera-src}"
SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
KEYS_FILE="${TG_API_KEYS_FILE:-$SCRIPT_DIR/API_KEYS.local}"
[[ -f "$KEYS_FILE" ]] || { echo "Missing: $KEYS_FILE (copy API_KEYS -> API_KEYS.local, fill values)"; exit 1; }

# shellcheck disable=SC1090
set -a; . "$KEYS_FILE"; set +a
[[ -n "${APP_ID:-}" && "${APP_ID}" != "FORK_BUILTIN" ]] || { echo "APP_ID not set in $KEYS_FILE"; exit 1; }
[[ -n "${APP_HASH:-}" && "${APP_HASH}" != "FORK_BUILTIN" ]] || { echo "APP_HASH not set in $KEYS_FILE"; exit 1; }

BV="$SRC/TMessagesProj/src/main/java/org/telegram/messenger/BuildVars.java"
[[ -f "$BV" ]] || { echo "Not found: $BV"; exit 1; }

cp "$BV" "$BV.bak.tgfork"
python3 - "$BV" "$APP_ID" "$APP_HASH" <<'PY'
import sys, re
path, app_id, app_hash = sys.argv[1], sys.argv[2], sys.argv[3]
s = open(path).read()
s = re.sub(r'(public\s+static\s+int\s+APP_ID\s*=\s*)\d+\s*;', r'\g<1>%s;' % app_id, s)
s = re.sub(r'(public\s+static\s+String\s+APP_HASH\s*=\s*)"[^"]*"\s*;', r'\g<1>"%s";' % app_hash, s)
open(path, "w").write(s)
print("Patched APP_ID/APP_HASH in", path)
PY

echo "Backup: $BV.bak.tgfork"
echo "Rebuild now: bash scripts/31-build-afat-release.sh $SRC"
