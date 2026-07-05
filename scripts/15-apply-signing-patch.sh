#!/usr/bin/env bash
# Wire signing.gradle into the cloned fork. Minimal, idempotent, non-invasive.
set -euo pipefail

SRC="${1:-../extera-src}"
[[ -d "$SRC" ]] || { echo "Not found: $SRC"; exit 1; }
SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"

# 1. Copy signing.gradle into the fork root.
cp "$SCRIPT_DIR/build/signing.gradle" "$SRC/signing.gradle"

# 2. Idempotently inject `apply from: rootProject.file('signing.gradle')`
#    before the first `android {` block in TMessagesProj/build.gradle.
GRADLE="$SRC/TMessagesProj/build.gradle"
[[ -f "$GRADLE" ]] || { echo "Not found: $GRADLE"; exit 1; }

if grep -q "signing.gradle" "$GRADLE"; then
  echo "signing.gradle already referenced in $GRADLE — skipping injection."
  exit 0
fi

python3 - "$GRADLE" <<'PY'
import sys, re
path = sys.argv[1]
s = open(path).read()
marker = re.compile(r'(?m)^android\s*\{')
ins = "apply from: rootProject.file('signing.gradle')\n\n"
m = marker.search(s)
if not m:
    print("ERROR: could not find `android {` block in", path, file=sys.stderr)
    sys.exit(2)
s = s[:m.start()] + ins + s[m.start():]
open(path, "w").write(s)
print("Injected apply-from line before `android {` in", path)
PY

echo
echo "Verify manually:"
echo "  grep -n signing.gradle $GRADLE"
echo "  # should show the apply-from line, near the top."
