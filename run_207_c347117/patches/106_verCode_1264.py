#!/usr/bin/env python3
"""
106_verCode_1264.py — Bump verCode 1263 -> 1264 (kill the verCode collision).

CONTEXT (v8.7 Phase 5, patch 106):
  dir 018 = umbra-v12.8.1-1263 (56766f3, device-ok)
  dir 019 = umbra-v12.9.0-1263 (1057285, NOT device-verified)
  Same verCode (1263), different versionName (12.8.1 vs 12.9.0) — Android won't
  treat 019 as an update over 018. Cause: base NagramX drifted 12.8.1->12.9.0
  (commit 80c60404) while verCode was not bumped for the v8.7 infra-only commits.

FIX (this patch):
  Bump verCode 1263 -> 1264 in TMessagesProj/build.gradle. Combined with the
  base-SHA pin (fork.meta FORK_SHA=80c60404), this produces
  umbra-v12.9.0-1264-arm64-v8a.apk — a strictly-greater verCode that upgrades
  cleanly over dir 018 (1263) with NO collision.

Usage: python3 106_verCode_1264.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 106 FAIL: src root not found: {SRC}")

# --- replace_exact helper (matches the style of patches 96-103) ---
def replace_exact(s, old, new, expected, label, box):
    count = s.count(old)
    if count != expected:
        raise SystemExit(
            f"PATCH 106 FAIL: {label}: expected {expected} occurrence(s) of "
            f"{old!r}, found {count}"
        )
    s2 = s.replace(old, new)
    box[0] += count
    return s2

chg = [0]

# =====================================================================
# EDIT 1 — build.gradle: verCode 1263 -> 1264
# =====================================================================
BG_PATH = os.path.join(SRC, "TMessagesProj", "build.gradle")
if not os.path.isfile(BG_PATH):
    raise SystemExit(f"PATCH 106 FAIL: TMessagesProj/build.gradle not found at {BG_PATH}")

s = open(BG_PATH, encoding="utf-8").read()
orig = s
s = replace_exact(s, "def verCode = 1263", "def verCode = 1264", 1, "build.gradle verCode 1263->1264", chg)
if s != orig:
    open(BG_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# Assert totals
# =====================================================================
EXPECTED_EDITS = 1
if chg[0] != EXPECTED_EDITS:
    raise SystemExit(f"PATCH 106 FAIL: expected {EXPECTED_EDITS} edits, applied {chg[0]}")

print(f"  build.gradle: 1 edit (verCode 1263 -> 1264)")
print(f"  TOTAL: {chg[0]} edits (EXPECTED_EDITS={EXPECTED_EDITS})")
print("  Patch 106 (verCode 1264 — kill collision with dir 018/019) applied successfully.")
