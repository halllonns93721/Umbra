#!/usr/bin/env python3
"""
89_build_row_umbra_stamp.py — Wire the visible "Build:" row to UMBRA_BUILD.

PROBLEM:
  The "Настройки Umbra" header row currently shows "Build: 12.8.1-1254" (versionName-versionCode),
  because NekoSettingsActivity.java:414 builds the stamp as:
      String buildStamp = "Build: " + BuildConfig.VERSION_NAME + "-" + getBuildSuffix();
  getBuildSuffix() returns the versionCode (1254). This is NOT the build's commit identity — every
  build shows the same "12.8.1-1254", so the user cannot tell which commit is installed.

FIX:
  Wire the row to BuildConfig.UMBRA_BUILD (already injected by patch 81 at build.gradle:58 as
  GITHUB_SHA.take(7) + "-" + GITHUB_RUN_NUMBER). So the row shows "Build: <shortsha>-<runnumber>",
  e.g. "Build: 0c00495-116". This makes every device test verifiable at a glance.

HARD RULE (same as patch 88):
  - Do NOT use silent `if old in s:` skips. Count occurrences; raise SystemExit on mismatch.
  - Assert the edit applied; print the post-apply code region.

Usage: python3 89_build_row_umbra_stamp.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]

def replace_exact(s, old, new, expected, label, changed_box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            f"PATCH 89 FAIL [{label}]: expected {expected} occurrence(s) of anchor, found {n}.\n"
            f"  Anchor (first 120 chars): {old[:120]!r}"
        )
    changed_box[0] += expected
    return s.replace(old, new, expected)

ns = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "settings", "NekoSettingsActivity.java")
if not os.path.exists(ns):
    raise SystemExit("PATCH 89 FAIL: NekoSettingsActivity.java not found")
s = open(ns, encoding="utf-8").read()
orig = s
chg = [0]

# Replace the buildStamp line: VERSION_NAME + "-" + getBuildSuffix() -> BuildConfig.UMBRA_BUILD
old_stamp = '                        String buildStamp = "Build: " + org.telegram.messenger.BuildConfig.VERSION_NAME + "-" + getBuildSuffix();'
new_stamp = '                        String buildStamp = "Build: " + org.telegram.messenger.BuildConfig.UMBRA_BUILD; // Umbra STEP 89: UMBRA_BUILD = <shortsha>-<runnumber>'
s = replace_exact(s, old_stamp, new_stamp, 1, "buildStamp -> UMBRA_BUILD", chg)

if s != orig:
    open(ns, "w", encoding="utf-8").write(s)

EXPECTED = 1
if chg[0] != EXPECTED:
    raise SystemExit(f"PATCH 89 FAIL: expected {EXPECTED} edit, applied {chg[0]}")
print(f"  NekoSettingsActivity: {chg[0]}/{EXPECTED} edit applied (buildStamp -> BuildConfig.UMBRA_BUILD)")
print("  The 'Build:' row now shows 'Build: <shortsha>-<runnumber>' (e.g. 'Build: <newshortsha>-<runnumber>').")
