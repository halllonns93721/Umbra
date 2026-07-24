#!/usr/bin/env python3
"""
112_warp_keygen.py — Phase C.2 (slice 2): WARP key-manager wrapper.

CONTEXT:
  Phase C of the Umbra Auto-Bypass epic. Patch 110 (C.1) shipped the compile-safe
  config assembler (UmbraWarpConfig) + at-rest store (UmbraWarpKeyStore). Patch 111
  (C.2 slice 1) stood up the on-device androidTest harness and activated the CI
  device-test gate. This patch (C.2 slice 2) adds the dedicated KEY-MANAGER wrapper
  the later registration client + config assembler will consume, and extends the
  already-gated instrumented test with real on-device coverage for it.

  Scope is deliberately narrow: keygen only. NO networking, NO persistence, NO
  Android Context. On-device private-key persistence (via UmbraWarpKeyStore) and
  Cloudflare WARP registration land in later C.2 slices.

VERIFIED AAR API (source: amnezia-vpn/amneziawg-android @ 5c3f84bd):
  - org.amnezia.awg.crypto.KeyPair: new KeyPair(); new KeyPair(Key privateKey);
        getPrivateKey()/getPublicKey():Key
  - org.amnezia.awg.crypto.Key: String toBase64() (44 chars, ends '=');
        static Key fromBase64(String) throws KeyFormatException
  - org.amnezia.awg.crypto.KeyFormatException: checked exception

CREATES:
  - TMessagesProj/src/main/java/org/telegram/umbra/warp/UmbraWarpKeyManager.java

EDITS:
  - TMessagesProj/src/androidTest/.../UmbraAwgConfigParseTest.java (patch 111 file):
        + assertFalse import; + 3 UmbraWarpKeyManager device tests
  - TMessagesProj/build.gradle: verCode 1267 -> 1268

No new gradle dependency (crypto is in the AAR bundled by patch 109). No release-APK
behavior change (androidTest artifacts are not shipped).

Usage: python3 112_warp_keygen.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 112 FAIL: src root not found: {SRC}")

chg = [0]

def replace_exact(s, old, new, expected, label, box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(f"PATCH 112 FAIL [{label}]: expected {expected} occurrence(s), found {n}")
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
WARP_DIR = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "warp")
TEST_DIR = os.path.join(SRC, "TMessagesProj", "src", "androidTest", "java", "org", "telegram", "umbra", "warp")

# ============================ 1) UmbraWarpKeyManager.java ============================
UMBRA_KEY_MANAGER = r'''package org.telegram.umbra.warp;

import org.amnezia.awg.crypto.Key;
import org.amnezia.awg.crypto.KeyFormatException;
import org.amnezia.awg.crypto.KeyPair;

/**
 * UmbraWarpKeyManager — patch 112 (Phase C.2, slice 2). Thin, dependency-free
 * wrapper around the bundled AmneziaWG Curve25519 crypto (org.amnezia.awg.crypto)
 * that produces base64 key material for the WARP interface.
 *
 * Scope is deliberately narrow (keygen only): no networking, no persistence, and
 * no Android Context. On-device persistence of the private key (via
 * UmbraWarpKeyStore) and Cloudflare registration land in later C.2 slices. The
 * public entry points here are what the registration client and the config
 * assembler (UmbraWarpConfig) will consume.
 *
 * All keys are 44-character base64 strings ending in '=' (Key.Format.BASE64).
 */
public final class UmbraWarpKeyManager {

    private UmbraWarpKeyManager() {}

    /** Immutable holder for a base64-encoded Curve25519 key pair. */
    public static final class WarpKeys {
        public final String publicKeyBase64;
        public final String privateKeyBase64;

        public WarpKeys(final String publicKeyBase64, final String privateKeyBase64) {
            this.publicKeyBase64 = publicKeyBase64;
            this.privateKeyBase64 = privateKeyBase64;
        }
    }

    /**
     * Generate a fresh Curve25519 key pair using the bundled AmneziaWG crypto
     * (SecureRandom-backed). The private key never leaves this process except as
     * the returned base64 string, which the caller is responsible for storing
     * securely (see UmbraWarpKeyStore).
     *
     * @return a freshly generated {@link WarpKeys}
     */
    public static WarpKeys generate() {
        final KeyPair kp = new KeyPair();
        return new WarpKeys(kp.getPublicKey().toBase64(), kp.getPrivateKey().toBase64());
    }

    /**
     * Deterministically re-derive the public key for a previously generated
     * private key. Useful after reloading a stored private key at startup.
     *
     * @param privateKeyBase64 a 44-char base64 private key
     * @return the {@link WarpKeys} whose public key corresponds to the input
     * @throws KeyFormatException       if the string is not a well-formed base64 key
     * @throws IllegalArgumentException if the input is null or empty
     */
    public static WarpKeys fromPrivateKeyBase64(final String privateKeyBase64) throws KeyFormatException {
        if (privateKeyBase64 == null || privateKeyBase64.isEmpty()) {
            throw new IllegalArgumentException("privateKeyBase64 required");
        }
        final Key priv = Key.fromBase64(privateKeyBase64);
        final KeyPair kp = new KeyPair(priv);
        return new WarpKeys(kp.getPublicKey().toBase64(), kp.getPrivateKey().toBase64());
    }

    /**
     * Validate that a string is a well-formed AmneziaWG base64 key (44 chars and
     * decodes cleanly). Does not distinguish public vs private keys.
     *
     * @param base64 the candidate key string (may be null)
     * @return true if the string is a valid base64 key
     */
    public static boolean isValidBase64Key(final String base64) {
        if (base64 == null || base64.length() != 44) {
            return false;
        }
        try {
            Key.fromBase64(base64);
            return true;
        } catch (final KeyFormatException e) {
            return false;
        }
    }
}
'''
created += write_if_changed(os.path.join(WARP_DIR, "UmbraWarpKeyManager.java"), UMBRA_KEY_MANAGER, "UmbraWarpKeyManager.java")

# ============================ 2) extend patch-111 androidTest ============================
TEST_FILE = os.path.join(TEST_DIR, "UmbraAwgConfigParseTest.java")
if not os.path.isfile(TEST_FILE):
    raise SystemExit(f"PATCH 112 FAIL: expected patch-111 test file missing: {TEST_FILE}")
ts = open(TEST_FILE, encoding="utf-8").read()
tchg = [0]

# 2a) assertFalse import
if "import static org.junit.Assert.assertFalse;" not in ts:
    ts = replace_exact(
        ts,
        "import static org.junit.Assert.assertEquals;\n",
        "import static org.junit.Assert.assertEquals;\nimport static org.junit.Assert.assertFalse;\n",
        1, "assertFalse import", tchg)
    print("  test: assertFalse import added")
else:
    print("  test: assertFalse import already present (idempotent)")

# 2b) append UmbraWarpKeyManager tests before the class closing brace
if "keyManager_generate_producesTwoDistinctWellFormedKeys" not in ts:
    OLD_TAIL = (
        '    @Test\n'
        '    public void malformedConfig_throwsBadConfig() {\n'
        '        assertThrows(BadConfigException.class,\n'
        '                () -> parse("this is definitely not an awg config\\n"));\n'
        '    }\n'
        '}\n'
    )
    NEW_TAIL = (
        '    @Test\n'
        '    public void malformedConfig_throwsBadConfig() {\n'
        '        assertThrows(BadConfigException.class,\n'
        '                () -> parse("this is definitely not an awg config\\n"));\n'
        '    }\n'
        '\n'
        '    // --- patch 112 (Phase C.2, slice 2): UmbraWarpKeyManager on-device coverage ---\n'
        '\n'
        '    @Test\n'
        '    public void keyManager_generate_producesTwoDistinctWellFormedKeys() {\n'
        '        final UmbraWarpKeyManager.WarpKeys keys = UmbraWarpKeyManager.generate();\n'
        '        assertEquals("public key must be 44 base64 chars", 44, keys.publicKeyBase64.length());\n'
        '        assertEquals("private key must be 44 base64 chars", 44, keys.privateKeyBase64.length());\n'
        '        assertTrue("public key must end with =", keys.publicKeyBase64.endsWith("="));\n'
        '        assertTrue("private key must end with =", keys.privateKeyBase64.endsWith("="));\n'
        '        assertFalse("public and private keys must differ",\n'
        '                keys.publicKeyBase64.equals(keys.privateKeyBase64));\n'
        '    }\n'
        '\n'
        '    @Test\n'
        '    public void keyManager_derivePublicFromPrivate_isDeterministic() throws Exception {\n'
        '        final UmbraWarpKeyManager.WarpKeys generated = UmbraWarpKeyManager.generate();\n'
        '        final UmbraWarpKeyManager.WarpKeys rederived =\n'
        '                UmbraWarpKeyManager.fromPrivateKeyBase64(generated.privateKeyBase64);\n'
        '        assertEquals("same private key must derive the same public key",\n'
        '                generated.publicKeyBase64, rederived.publicKeyBase64);\n'
        '        assertEquals("private key must be preserved",\n'
        '                generated.privateKeyBase64, rederived.privateKeyBase64);\n'
        '    }\n'
        '\n'
        '    @Test\n'
        '    public void keyManager_isValidBase64Key_acceptsRealRejectsGarbage() {\n'
        '        final UmbraWarpKeyManager.WarpKeys keys = UmbraWarpKeyManager.generate();\n'
        '        assertTrue("generated public key must validate",\n'
        '                UmbraWarpKeyManager.isValidBase64Key(keys.publicKeyBase64));\n'
        '        assertFalse("garbage must not validate",\n'
        '                UmbraWarpKeyManager.isValidBase64Key("not a valid key"));\n'
        '        assertFalse("null must not validate",\n'
        '                UmbraWarpKeyManager.isValidBase64Key(null));\n'
        '    }\n'
        '}\n'
    )
    ts = replace_exact(ts, OLD_TAIL, NEW_TAIL, 1, "keyManager tests", tchg)
    print("  test: UmbraWarpKeyManager tests added")
else:
    print("  test: UmbraWarpKeyManager tests already present (idempotent)")

open(TEST_FILE, "w", encoding="utf-8").write(ts)

EXPECTED_TEST_EDITS = 2
if tchg[0] not in (0, EXPECTED_TEST_EDITS):
    raise SystemExit(f"PATCH 112 FAIL: expected {EXPECTED_TEST_EDITS} test edit(s), applied {tchg[0]}")

# ============================ 3) build.gradle: verCode 1267 -> 1268 ============================
BG = os.path.join(SRC, "TMessagesProj", "build.gradle")
if not os.path.isfile(BG):
    raise SystemExit(f"PATCH 112 FAIL: build.gradle not found at {BG}")
bs = open(BG, encoding="utf-8").read()
if "def verCode = 1267" in bs:
    bs = replace_exact(bs, "def verCode = 1267", "def verCode = 1268", 1, "verCode 1267->1268", chg)
    open(BG, "w", encoding="utf-8").write(bs)
    print("  build.gradle: verCode 1267 -> 1268")
elif "def verCode = 1268" in bs:
    print("  build.gradle: verCode already 1268 (idempotent)")
else:
    raise SystemExit("PATCH 112 FAIL: verCode anchor not found (expected 'def verCode = 1267' or 1268)")

EXPECTED_GRADLE_EDITS = 1
if chg[0] not in (0, EXPECTED_GRADLE_EDITS):
    raise SystemExit(f"PATCH 112 FAIL: expected {EXPECTED_GRADLE_EDITS} gradle edit, applied {chg[0]}")

print(f"\n112_warp_keygen: {created} file(s) written, {tchg[0]} test edit(s), {chg[0]} gradle edit(s).")
print("  org.telegram.umbra.warp: UmbraWarpKeyManager (generate/derive/validate; AAR Curve25519).")
print("  androidTest: +3 UmbraWarpKeyManager device tests (runs under the active v9.0 gate).")
print("  build.gradle: verCode 1268.")
