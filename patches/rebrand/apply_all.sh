#!/usr/bin/env bash
# apply_all.sh — Apply all Umbra rebrand patches to a cloned NagramX tree.
# Usage: bash apply_all.sh <nagramx-src-root>
set -euo pipefail

SRC="${1:?usage: apply_all.sh <nagramx-src-root>}"
PATCH_DIR="$(cd "$(dirname "$0")" && pwd)"
ICONS="$PATCH_DIR/icons"

echo "============================================"
echo "  Applying Umbra rebrand patches to: $SRC"
echo "============================================"

echo
echo ">>> 01 — App name -> Umbra (all locales)"
python3 "$PATCH_DIR/01_app_name.py" "$SRC"

echo
echo ">>> 02 — Package ID -> one.umbra.app + FCM json patch"
python3 "$PATCH_DIR/02_package_id.py" "$SRC"

echo
echo ">>> 03 — Install icon assets"
python3 "$PATCH_DIR/03_install_icons.py" "$SRC" "$ICONS"

echo
echo ">>> 04 — AndroidManifest (default icon + 5 alternate aliases)"
python3 "$PATCH_DIR/04_manifest.py" "$SRC"

echo
echo ">>> 05 — Notification icon -> Umbra glyph"
python3 "$PATCH_DIR/05_notification_icon.py" "$SRC"

echo
echo ">>> 06 — About screen text"
python3 "$PATCH_DIR/06_about.py" "$SRC"

echo
echo "============================================"
echo "  Rebrand patches applied successfully."
echo "============================================"
echo
echo "Summary of what changed:"
echo "  - App name: 'Nagram X' -> 'Umbra' (all 26 locales + strings_nax.xml)"
echo "  - Package:  nu.gpu.nagram -> one.umbra.app (gradle.properties + google-services.json)"
echo "  - Icons:    6 new icon sets (main + 5 alternates) at all densities + adaptive XMLs"
echo "  - Manifest: default icon -> ic_launcher_umbra; 5 activity-alias alternates added"
echo "  - Notification: neko_notification -> umbra_notification (white crescent glyph)"
echo "  - About:    'Nagram X' -> 'Umbra' in display text (GPL attribution preserved)"
echo
echo "FCM status: BUILD-OK / PUSH-NONFUNCTIONAL. google-services.json patched to"
echo "match the new package, but the Firebase project still belongs to NagramX."
echo "App runs fine; Telegram falls back to its own push connection. For real FCM"
echo "push, the user must provide their own Firebase project config."
echo
echo "NOT YET DONE (flagged for follow-up):"
echo "  - Default accent color -> #7A5CFF (Theme.java accent system is complex;"
echo "    user can pick manually in Settings for now)"
echo "  - Login/intro screen logo (requires patching LogoView Java code)"
echo "  - Dark background base -> #0E0E12 (theme system, needs deeper patch)"
