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
  (c) Add a Gradle build-time sha256 GATE task that resolves the AAR from the
      Gradle artifact cache, computes its sha256, and hard-FAILs if it != the
      pinned value. Wired so assembleRelease depends on it.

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

# EDIT 1b: add AAR dependency (before the last 'compileOnly fileTree' line)
AAR_DEP_LINE = "    implementation 'com.zaneschepke:amneziawg-android:2.3.7' // AmneziaWG engine (Phase B, Apache-2.0)"
AAR_MARKER = "    compileOnly fileTree('libs')"
if AAR_DEP_LINE not in s:
    if AAR_MARKER not in s:
        raise SystemExit(f"PATCH 109 FAIL: marker '{AAR_MARKER}' not found in build.gradle")
    s = s.replace(AAR_MARKER, AAR_DEP_LINE + "\n" + AAR_MARKER, 1)
    chg[0] += 1
    print(f"  build.gradle: 1 edit (add AAR dependency: com.zaneschepke:amneziawg-android:2.3.7)")

# EDIT 1c: add sha256 gate task at the end of build.gradle (after the dependencies block)
# v8.7 E2 (patch 109 fix): CONFIGURATION-CACHE COMPATIBLE.
# 'configurations' and 'gradle' are referenced ONLY at configuration time (inside
# register{}, OUTSIDE doLast). Results are captured into locals. doLast touches
# ONLY captured vars — no 'configurations', no 'gradle.', no 'project.' inside doLast.
GATE_TASK = '''
// =====================================================================
// v8.7 E2 (patch 109): sha256 gate for the AmneziaWG AAR — CONFIG-CACHE SAFE.
//
// CONFIGURATION-CACHE COMPATIBLE: 'configurations' and 'gradle' are accessed
// ONLY at configuration time (inside register{}, outside doLast). The ArtifactView
// is resolved at config time and captured as a FileCollection input. doLast
// touches ONLY captured locals — no project-level script objects at execution time.
//
// MANDATORY SELF-CHECK: the hashed file MUST be named
// 'amneziawg-android-2.3.7.aar' AND be exactly 13107807 bytes. If zero AAR
// files are found, the build FAILs (not skip). This prevents silent no-op.
//
// PIN: b08c96190d34244626cad1db79618f1658481974a829a2c42527d7a6989c3429
// SIZE: 13107807 bytes
// =====================================================================
def umbraAwgAarSha256 = 'b08c96190d34244626cad1db79618f1658481974a829a2c42527d7a6989c3429'
def umbraAwgAarExpectedSize = 13107807L

tasks.register('verifyAmneziawgAarSha256') {
    group = 'verification'
    description = 'Verify the AmneziaWG AAR original .aar sha256 + size match pinned values.'
    // CONFIG TIME (allowed): resolve view + capture FileCollection & cache dir.
    // These references to 'configurations' and 'gradle' happen at configuration
    // time, NOT inside doLast — configuration-cache compatible.
    def aarView = configurations.runtimeClasspath.incoming.artifactView { vc ->
        vc.lenient = true
        vc.componentFilter { id -> id.group == 'com.zaneschepke' && id.module == 'amneziawg-android' }
        vc.attributes { it.attribute(org.gradle.api.attributes.ArtifactTypeDefinition.ARTIFACT_TYPE, 'aar') }
    }.artifacts.artifactFiles
    inputs.files(aarView)
    def cacheDir = new File(gradle.gradleUserHomeDir, "caches/modules-2/files-2.1/com.zaneschepke/amneziawg-android/2.3.7")
    def expectedSha = umbraAwgAarSha256
    def expectedSize = umbraAwgAarExpectedSize
    doLast {
        // EXECUTION TIME: touch ONLY captured locals (aarView, cacheDir, expectedSha, expectedSize).
        // NO 'configurations', NO 'gradle.', NO 'project.' here.
        def aarFiles = aarView.files.findAll { it.name.endsWith('.aar') }
        if (aarFiles.isEmpty() && cacheDir.exists()) {
            cacheDir.eachFileRecurse { f -> if (f.name == 'amneziawg-android-2.3.7.aar') aarFiles << f }
        }
        if (aarFiles.isEmpty()) throw new GradleException("AWG sha256 GATE FAIL: zero .aar files found for com.zaneschepke:amneziawg-android:2.3.7")
        if (aarFiles.size() > 1) throw new GradleException("AWG sha256 GATE FAIL: found ${aarFiles.size()} .aar files: ${aarFiles*.absolutePath}")
        def aarFile = aarFiles[0]
        if (aarFile.name != 'amneziawg-android-2.3.7.aar') throw new GradleException("AWG sha256 GATE FAIL: name ${aarFile.name} != amneziawg-android-2.3.7.aar")
        if (aarFile.length() != expectedSize) throw new GradleException("AWG sha256 GATE FAIL: size ${aarFile.length()} != ${expectedSize}")
        def md = java.security.MessageDigest.getInstance('SHA-256')
        aarFile.withInputStream { is -> byte[] buf = new byte[8192]; int n; while ((n = is.read(buf)) > 0) { md.update(buf, 0, n) } }
        def computed = md.digest().collect { String.format('%02x', it) }.join('')
        logger.lifecycle("AWG sha256 GATE: AAR=${aarFile.name} size=${aarFile.length()} computed=${computed} pinned=${expectedSha}")
        if (computed != expectedSha) throw new GradleException("AWG sha256 GATE FAIL: computed ${computed} != pinned ${expectedSha}")
        logger.lifecycle("AWG sha256 GATE: PASS (name OK, size OK, sha256 OK)")
    }
}

// Wire assembleRelease to depend on the gate task.
afterEvaluate {
    tasks.named('assembleRelease').configure { dependsOn('verifyAmneziawgAarSha256') }
}
'''
if "verifyAmneziawgAarSha256" not in s:
    s = s.rstrip() + "\n" + GATE_TASK
    chg[0] += 1
    print(f"  build.gradle: 1 edit (add sha256 gate task 'verifyAmneziawgAarSha256')")

if s != orig:
    open(BG_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# Assert totals
# =====================================================================
EXPECTED_EDITS = 3  # verCode + dep + gate task
if chg[0] != EXPECTED_EDITS:
    raise SystemExit(f"PATCH 109 FAIL: expected {EXPECTED_EDITS} edits, applied {chg[0]}")

print(f"  build.gradle: 1 edit (verCode 1264 -> 1265)")
print(f"  TOTAL: {chg[0]} edits (EXPECTED_EDITS={EXPECTED_EDITS})")
print("  Patch 109 (AWG engine bundle — AAR dep + verCode 1265 + sha256 gate) applied successfully.")
