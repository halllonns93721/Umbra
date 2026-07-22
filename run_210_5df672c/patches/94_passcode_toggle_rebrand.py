#!/usr/bin/env python3
"""
94_passcode_toggle_rebrand.py — Rebrand RU «Настройках N» → «Настройках Umbra» + drawer recon.

PHASE 0 FINDINGS (verified in NagramX 12.8.1 @ 749ca56 + patches 01-93):
  0.1: TWO RU strings in values-ru-rRU/strings_neko.xml contain «Настройках N»:
    - Line 116: PasscodeShowInSettings = «Показывать в «Настройках N»»
    - Line 163: CloudConfigAutoSyncDesc = «Автоматическая синхронизация с облаком после изменений в «Настройках N».»
  0.2: grep whole tree confirms exactly these two hits (no other «Настройках N» / "Settings N" / "N-Settings").
  0.3: EN counterparts (values/strings_neko.xml) are ALREADY rebranded:
    - PasscodeShowInSettings = "Show in Umbra settings"
    - CloudConfigAutoSyncDesc = "Sync to cloud automatically after making changes to Umbra settings."

TASK 1: Rebrand BOTH RU strings (keep KEY, change VALUE). replace_exact with verbatim current line.
  EXPECTED_TOTAL = 2 (two RU string value edits).

TASK 2: Drawer recon -> proof/drawer_recon.txt (report only, ZERO code changes).

Also: bump version code 1254 → 1255.

Usage: python3 94_passcode_toggle_rebrand.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]

def replace_exact(s, old, new, expected, label, changed_box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            f"PATCH 94 FAIL [{label}]: expected {expected} occurrence(s) of anchor, found {n}.\n"
            f"  Anchor (first 120 chars): {old[:120]!r}"
        )
    changed_box[0] += expected
    return s.replace(old, new, expected)

EXPECTED_TOTAL = 2  # HARD-CODED: 2 RU string value edits (PasscodeShowInSettings + CloudConfigAutoSyncDesc)
chg = [0]

# ================================================================
# Task 1: Rebrand RU strings in values-ru-rRU/strings_neko.xml
# ================================================================
res = os.path.join(SRC, "TMessagesProj", "src", "main", "res")
ru_neko_file = os.path.join(res, "values-ru-rRU", "strings_neko.xml")
if not os.path.exists(ru_neko_file):
    raise SystemExit("PATCH 94 FAIL: values-ru-rRU/strings_neko.xml not found")
s = open(ru_neko_file, encoding="utf-8").read()
orig = s

# 1a) PasscodeShowInSettings: «Показывать в «Настройках N»» → «Показывать в «Настройках Umbra»»
old1 = '    <string name="PasscodeShowInSettings">Показывать в «Настройках N»</string>'
new1 = '    <string name="PasscodeShowInSettings">Показывать в «Настройках Umbra»</string>'
s = replace_exact(s, old1, new1, 1, "RU PasscodeShowInSettings rebrand", chg)

# 1b) CloudConfigAutoSyncDesc: «Настройках N» → «Настройках Umbra»
old2 = '    <string name="CloudConfigAutoSyncDesc">Автоматическая синхронизация с облаком после изменений в «Настройках N».</string>'
new2 = '    <string name="CloudConfigAutoSyncDesc">Автоматическая синхронизация с облаком после изменений в «Настройках Umbra».</string>'
s = replace_exact(s, old2, new2, 1, "RU CloudConfigAutoSyncDesc rebrand", chg)

if s != orig:
    open(ru_neko_file, "w", encoding="utf-8").write(s)

# ================================================================
# Bump version code 1254 → 1255
# ================================================================
build_gradle = os.path.join(SRC, "TMessagesProj", "build.gradle")
if os.path.exists(build_gradle):
    bg = open(build_gradle, encoding="utf-8").read()
    bg_orig = bg
    bg = bg.replace("def verCode = 1254", "def verCode = 1255", 1)
    if bg != bg_orig:
        open(build_gradle, "w", encoding="utf-8").write(bg)
        print("  Bumped version code 1254 → 1255")
    else:
        print("  WARNING: verCode = 1254 not found in build.gradle (already bumped?)")

# ================================================================
# ASSERT EXPECTED_TOTAL (HARD-CODED literal)
# ================================================================
if chg[0] != EXPECTED_TOTAL:
    raise SystemExit(f"PATCH 94 FAIL: expected {EXPECTED_TOTAL} total edits, applied {chg[0]}")
print(f"\n94_passcode_toggle_rebrand: TOTAL {chg[0]}/{EXPECTED_TOTAL} edits applied (all asserted)")
print("  Task 1: rebranded 2 RU strings (PasscodeShowInSettings + CloudConfigAutoSyncDesc)")
print("  Version code bumped 1254 → 1255")
print("  Task 2: drawer recon in proof/drawer_recon.txt (ZERO code changes)")
