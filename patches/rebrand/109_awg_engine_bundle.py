#!/usr/bin/env python3
"""
109_awg_engine_bundle.py — Phase B: bundle the AmneziaWG engine AAR (build-only).

CONTEXT:
  Phase B of the Umbra Auto-Bypass epic. Adds the AmneziaWG engine AAR
  (com.zaneschepke:amneziawg-android:2.3.7, Apache-2.0) to the build.
  BUILD-ONLY — NO UI wiring, NO WARP self-registration, NO split-tunnel routing.
  The AAR's manifest (declaring AbstractBackend$VpnService with BIND_VPN_SERVICE)
  auto-merges via AGP — no manual <service> declaration needed.

EDITS to TMessagesProj/build.gradle ONLY:
  (a) Add dependency: implementation 'com.zaneschepke:amneziawg-android:2.3.7'
  (b) Bump verCode: 1264 -> 1265 (monotonic upgrade over blessed dir 024/025)
  sha256 pin enforced by CI gate ci/umbra_verify_awg_aar.sh (NOT a Gradle task).

PIN (sha256 of amneziawg-android-2.3.7.aar, verified by clean re-download):
  b08c96190d34244626cad1db79618f1658481974a829a2c42527d7a6989c3429

Usage: python3 109_awg_engine_bundle.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 109 FAIL: src root not found: {SRC}")

# --- replace_exact helper (matches patches 96-108 style) ---
def replace_exact(s, old, new, expected, label, box):
    count = s.count(old)
    if count != expected:
        raise SystemExit(
            f"PATCH 109 FAIL: {label}: expected {expected} occurrence(s) of "
            f"{old!r}, found {count}"
        )
    s2 = s.replace(old, new)
    box[0] += count
    return s2

chg = [0]

# =====================================================================
# EDIT 1 — build.gradle: verCode 1264 -> 1265
# (after patch 106 applied 1263->1264, this bumps to 1265)
# =====================================================================
BG_PATH = os.path.join(SRC, "TMessagesProj", "build.gradle")
if not os.path.isfile(BG_PATH):
    raise SystemExit(f"PATCH 109 FAIL: TMessagesProj/build.gradle not found at {BG_PATH}")

s = open(BG_PATH, encoding="utf-8").read()
orig = s

# EDIT 1a: verCode bump
s = replace_exact(s, "def verCode = 1264", "def verCode = 1265", 1, "build.gradle verCode 1264->1265", chg)

# EDIT 1b: add AAR dependency with exclude for material (R8 dedup fix).
# NagramX vendors com.google.android.material.color.utilities.* in-source (7 files
# incl. Blend.java). The AAR transitively pulls hevtunnel:1.0.1 which pulls
# com.google.android.material:material:1.12.0, duplicating those classes at R8 time.
# Fix: exclude the material transitive so only the vendored source copy is used.
AAR_DEP_LINE = """    implementation('com.zaneschepke:amneziawg-android:2.3.7') { // AmneziaWG engine (Phase B, Apache-2.0)
        // R8 dedup: NagramX vendors com.google.android.material.color.utilities.* in-source;
        // the AAR transitively pulls com.google.android.material:material which duplicates them.
        exclude group: 'com.google.android.material', module: 'material'
    }"""
AAR_MARKER = "    compileOnly fileTree('libs')"
if "amneziawg-android" not in s:
    if AAR_MARKER not in s:
        raise SystemExit(f"PATCH 109 FAIL: marker '{AAR_MARKER}' not found in build.gradle")
    s = s.replace(AAR_MARKER, AAR_DEP_LINE + "\n" + AAR_MARKER, 1)
    chg[0] += 1
    print(f"  build.gradle: 1 edit (add AAR dependency with material exclude: com.zaneschepke:amneziawg-android:2.3.7)")

if s != orig:
    open(BG_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# Assert totals
# =====================================================================
EXPECTED_EDITS = 2  # verCode + dep (sha256 pin is a CI gate, NOT a Gradle task)
if chg[0] != EXPECTED_EDITS:
    raise SystemExit(f"PATCH 109 FAIL: expected {EXPECTED_EDITS} edits, applied {chg[0]}")

print(f"  build.gradle: 1 edit (verCode 1264 -> 1265)")
print(f"  TOTAL: {chg[0]} edits (EXPECTED_EDITS={EXPECTED_EDITS})")
print("  Patch 109 (AWG engine bundle — AAR dep + verCode 1265) applied successfully.")
