#!/usr/bin/env python3
"""
111_awg_config_parse_test.py — Phase C.2 (slice 1): AmneziaWG config-parse
instrumented test harness.

CONTEXT:
  Phase C of the Umbra Auto-Bypass epic. Patch 110 (C.1) added the compile-safe
  building blocks (UmbraWarpConfig assembler + UmbraWarpKeyStore) but deliberately
  shipped NO instrumented test, because src/androidTest did not exist and
  build.gradle had no testInstrumentationRunner. This patch (C.2, slice 1) stands
  up that harness and adds the first REAL on-device test: it exercises the bundled
  AmneziaWG AAR (org.amnezia.awg.*) against the .conf our own assembler produces.

  This is also the class the CI "device test" step waits for. The v9.0 workflow
  gate SKIPs connectedDebugAndroidTest until this exact file exists; adding it here
  auto-activates the on-device test, turning a previously vacuous (0-coverage) step
  into a real one. No gate is weakened (HARD RULE 10) — coverage strictly increases.

VERIFIED AAR API (source: amnezia-vpn/amneziawg-android @ 5c3f84bd):
  - org.amnezia.awg.crypto.KeyPair: new KeyPair(); getPrivateKey()/getPublicKey():Key
  - org.amnezia.awg.crypto.Key: String toBase64() (44 chars, ends '=')
  - org.amnezia.awg.config.Config: static Config parse(BufferedReader)
        throws IOException, BadConfigException; List<Peer> getPeers(); Interface getInterface()
  - org.amnezia.awg.config.Peer: Key getPublicKey(); AllowedIPs optional
  - malformed input -> checked org.amnezia.awg.config.BadConfigException

CREATES:
  - TMessagesProj/src/androidTest/java/org/telegram/umbra/warp/UmbraAwgConfigParseTest.java

EDITS (TMessagesProj/build.gradle):
  - defaultConfig: add testInstrumentationRunner "androidx.test.runner.AndroidJUnitRunner"
  - dependencies: add androidTestImplementation junit/runner/ext-junit (androidTest only)
  - verCode 1266 -> 1267 (distinct deliverable)

No networking. No release-APK behavior change (androidTest artifacts are not shipped).

Usage: python3 111_awg_config_parse_test.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 111 FAIL: src root not found: {SRC}")

chg = [0]

def replace_exact(s, old, new, expected, label, box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(f"PATCH 111 FAIL [{label}]: expected {expected} occurrence(s), found {n}")
    box[0] += n
    return s.replace(old, new)

def write_if_changed(path, content, label):
    if os.path.exists(path) and open(path, encoding="utf-8").read() == content:
        print(f"  {label}: unchanged (idempotent)")
        return 0
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(content)
    print(f"  {label}: written")
    return 1

created = 0
TEST_DIR = os.path.join(SRC, "TMessagesProj", "src", "androidTest", "java", "org", "telegram", "umbra", "warp")

# ============================ 1) UmbraAwgConfigParseTest.java ============================
TEST_JAVA = r'''package org.telegram.umbra.warp;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertThrows;
import static org.junit.Assert.assertTrue;

import androidx.test.ext.junit.runners.AndroidJUnit4;

import org.amnezia.awg.config.BadConfigException;
import org.amnezia.awg.config.Config;
import org.amnezia.awg.config.Peer;
import org.amnezia.awg.crypto.KeyPair;
import org.junit.Test;
import org.junit.runner.RunWith;

import java.io.BufferedReader;
import java.io.StringReader;
import java.util.List;

/**
 * UmbraAwgConfigParseTest — patch 111 (Phase C.2, slice 1). Instrumented test that
 * runs on a real device/emulator and exercises the bundled AmneziaWG AAR against
 * the .conf produced by our own assembler (UmbraWarpConfig, patch 110).
 *
 * This is the class the CI "device test" step (v9.0 existence gate) waits for:
 * once this file exists, connectedDebugAndroidTest auto-activates and this test
 * provides real coverage instead of a vacuous pass.
 *
 * No networking: keys are generated locally via the AAR crypto API and the
 * assembled config is parsed back with org.amnezia.awg.config.Config.parse.
 */
@RunWith(AndroidJUnit4.class)
public class UmbraAwgConfigParseTest {

    private static Config parse(final String conf) throws Exception {
        return Config.parse(new BufferedReader(new StringReader(conf)));
    }

    @Test
    public void keyPair_producesWellFormedBase64() {
        final String pub = new KeyPair().getPublicKey().toBase64();
        assertEquals("AmneziaWG base64 key must be 44 chars", 44, pub.length());
        assertTrue("AmneziaWG base64 key must end with '='", pub.endsWith("="));
    }

    @Test
    public void assembledConfig_parsesBackIntoOneWarpPeer() throws Exception {
        final String priv = new KeyPair().getPrivateKey().toBase64();
        final String conf = UmbraWarpConfig.assemble(priv, "172.16.0.2/32", null, null, null, null);

        final Config cfg = parse(conf);
        assertNotNull("interface section must be present", cfg.getInterface());

        final List<Peer> peers = cfg.getPeers();
        assertEquals("exactly one WARP peer expected", 1, peers.size());
        assertEquals("peer must carry the Cloudflare WARP public key",
                UmbraWarpConfig.WARP_PEER_PUBLIC_KEY,
                peers.get(0).getPublicKey().toBase64());
    }

    @Test
    public void malformedConfig_throwsBadConfig() {
        assertThrows(BadConfigException.class,
                () -> parse("this is definitely not an awg config\n"));
    }
}
'''
created += write_if_changed(os.path.join(TEST_DIR, "UmbraAwgConfigParseTest.java"), TEST_JAVA, "androidTest/.../UmbraAwgConfigParseTest.java")

# ============================ 2) build.gradle edits ============================
BG = os.path.join(SRC, "TMessagesProj", "build.gradle")
if not os.path.isfile(BG):
    raise SystemExit(f"PATCH 111 FAIL: build.gradle not found at {BG}")
bs = open(BG, encoding="utf-8").read()

# 2a) testInstrumentationRunner in defaultConfig
RUNNER_LINE = 'testInstrumentationRunner "androidx.test.runner.AndroidJUnitRunner"'
if RUNNER_LINE not in bs:
    bs = replace_exact(
        bs,
        "        versionName verName\n        versionCode verCode\n",
        "        versionName verName\n        versionCode verCode\n\n"
        "        // Umbra patch 111 (Phase C.2): instrumented-test runner for the AmneziaWG config parser.\n"
        "        " + RUNNER_LINE + "\n",
        1, "testInstrumentationRunner", chg)
    print("  build.gradle: testInstrumentationRunner added")
else:
    print("  build.gradle: testInstrumentationRunner already present (idempotent)")

# 2b) androidTest dependencies (androidTest classpath only; not shipped in release)
if "androidTestImplementation" not in bs:
    bs = replace_exact(
        bs,
        "    compileOnly fileTree('libs')\n",
        "    // Umbra patch 111 (Phase C.2): instrumented test harness (androidTest only; not shipped in release).\n"
        "    androidTestImplementation 'androidx.test.ext:junit:1.1.5'\n"
        "    androidTestImplementation 'androidx.test:runner:1.5.2'\n"
        "    androidTestImplementation 'junit:junit:4.13.2'\n"
        "    compileOnly fileTree('libs')\n",
        1, "androidTest deps", chg)
    print("  build.gradle: androidTest dependencies added")
else:
    print("  build.gradle: androidTest dependencies already present (idempotent)")

# 2c) verCode 1266 -> 1267
if "def verCode = 1266" in bs:
    bs = replace_exact(bs, "def verCode = 1266", "def verCode = 1267", 1, "verCode 1266->1267", chg)
    print("  build.gradle: verCode 1266 -> 1267")
elif "def verCode = 1267" in bs:
    print("  build.gradle: verCode already 1267 (idempotent)")
else:
    raise SystemExit("PATCH 111 FAIL: verCode anchor not found (expected 'def verCode = 1266' or 1267)")

open(BG, "w", encoding="utf-8").write(bs)

EXPECTED_GRADLE_EDITS = 3
if chg[0] not in (0, EXPECTED_GRADLE_EDITS):
    raise SystemExit(f"PATCH 111 FAIL: expected {EXPECTED_GRADLE_EDITS} gradle edit(s), applied {chg[0]}")

print(f"\n111_awg_config_parse_test: {created} file(s) written, {chg[0]} gradle edit(s) (EXPECTED_GRADLE_EDITS={EXPECTED_GRADLE_EDITS}).")
print("  src/androidTest: UmbraAwgConfigParseTest (Config.parse round-trip + keygen + malformed).")
print("  build.gradle: testInstrumentationRunner + androidTest deps + verCode 1267.")
print("  This activates the CI device-test step (v9.0 existence gate).")
