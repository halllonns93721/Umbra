#!/usr/bin/env bash
# ci/umbra_pin_sha256.sh — v8.7 E2: sha256 pinning for binary artifacts.
#
# Given a URL or a local file, computes the sha256 and prints it in the
# sha256sum-compatible format:
#     sha256  <identity>
# where <identity> is the sha256 hex digest followed by the source path/URL.
# Exit 0 on success, 1 on failure (missing file, fetch error, bad args).
#
# Usage:
#   ci/umbra_pin_sha256.sh <file-path>
#   ci/umbra_pin_sha256.sh <url>
#   ci/umbra_pin_sha256.sh --verify <expected-sha256> <file-or-url>
#
# The --verify mode compares the computed sha256 against an expected value and
# exits 0 (match) or 1 (mismatch), printing "PIN_OK" or "PIN_MISMATCH". This is
# the gate the build.yml evidence-gate step uses to fail on a wrong pin.
#
# First real consumer: the com.zaneschepke:amneziawg-android:2.3.7 AAR in
# Auto-Bypass Phase B (per AGENTS.md §6 v8.7 E2 / ci/UMBRA_REPORT_SPEC.md E2).
set -euo pipefail

if [ $# -lt 1 ]; then
    echo "usage: $0 <file-or-url> | --verify <expected-sha256> <file-or-url>" >&2
    exit 2
fi

VERIFY=""
EXPECTED=""
TARGET=""

if [ "${1:-}" = "--verify" ]; then
    [ $# -ge 3 ] || { echo "usage: $0 --verify <expected-sha256> <file-or-url>" >&2; exit 2; }
    VERIFY=1
    EXPECTED="$2"
    TARGET="$3"
else
    TARGET="$1"
fi

# Determine if target is a URL or a local file.
is_url() {
    case "$1" in
        http://*|https://*) return 0 ;;
        *) return 1 ;;
    esac
}

compute_sha() {
    local t="$1"
    if is_url "$t"; then
        # Fetch to stdout, pipe to sha256sum. -sS: silent + show errors.
        # -L: follow redirects (Maven Central may redirect).
        if ! curl -sSL --fail "$t" | sha256sum | awk '{print $1}'; then
            echo "FETCH_FAIL" >&2
            return 1
        fi
    else
        if [ ! -f "$t" ]; then
            echo "FILE_NOT_FOUND: $t" >&2
            return 1
        fi
        sha256sum "$t" | awk '{print $1}'
    fi
}

SHA="$(compute_sha "$TARGET")" || exit 1

if [ -n "$VERIFY" ]; then
    if [ "$SHA" = "$EXPECTED" ]; then
        echo "PIN_OK  $SHA  $TARGET"
        exit 0
    else
        echo "PIN_MISMATCH  expected=$EXPECTED  got=$SHA  $TARGET" >&2
        exit 1
    fi
else
    echo "sha256  $SHA  $TARGET"
    exit 0
fi
