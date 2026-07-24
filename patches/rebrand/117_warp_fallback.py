#!/usr/bin/env python3
"""
117_warp_fallback.py — Phase C.2 slice 6: WARP emergency fallback config wiring.

Adds UmbraWarpFallback: an emergency config source used when live WARP
self-registration (patch 115 register()) is unavailable. Builds a valid default
AmneziaWG .conf purely in code via UmbraWarpConfig.assemble(...) with default
address/endpoint/constant peer key plus randomized junk. No asset I/O, no
network, no Context -> fully hermetic and CI device-testable.

Design (owner-approved): build the fallback via assemble() defaults rather than
injecting a key into the bundled REDACTED assets/umbra/warp_seed.conf. Reuses
tested code, gains randomized junk, stays hermetic. warp_seed.conf remains a
static structural reference only.

CREATES: TMessagesProj/src/main/java/org/telegram/umbra/warp/UmbraWarpFallback.java
EDITS:   androidTest UmbraAwgConfigParseTest.java (+2 @Test, 12 -> 14);
         TMessagesProj/build.gradle verCode 1272 -> 1273.

Usage: python3 117_warp_fallback.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1] if len(sys.argv) > 1 else None
if not SRC or not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 117 FAIL: src root not found: {SRC}")

def die(msg):
    raise SystemExit(f"PATCH 117 FAIL: {msg}")

def replace_exact(s, old, new, expected, label, box):
    n = s.count(old)
    if n != expected:
        die(f"[{label}]: expected {expected} occurrence(s), found {n}")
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

created = [0]
WARP_DIR = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "warp")
TEST_FILE = os.path.join(SRC, "TMessagesProj", "src", "androidTest", "java", "org", "telegram", "umbra", "warp", "UmbraAwgConfigParseTest.java")
BG = os.path.join(SRC, "TMessagesProj", "build.gradle")

UMBRA_WARP_FALLBACK = r'''package org.telegram.umbra.warp;

/**
 * UmbraWarpFallback — patch 117 (Phase C.2 slice 6). Emergency fallback config
 * source used when live WARP self-registration is unavailable (offline or
 * Cloudflare unreachable). Builds a valid default AmneziaWG .conf purely in code
 * via UmbraWarpConfig.assemble(...) with default address/endpoint/constant peer
 * key and freshly randomized junk params. No asset I/O, network, or Context.
 *
 * Building the fallback in code (vs. injecting a key into the bundled REDACTED
 * assets/umbra/warp_seed.conf) reuses tested code, gains randomized junk, and
 * stays fully hermetic/CI-testable. warp_seed.conf remains a static reference.
 */
public final class UmbraWarpFallback {

    private UmbraWarpFallback() {}

    /**
     * Build an emergency fallback .conf from our private key plus WARP defaults
     * (default address/endpoint, constant peer key, randomized junk).
     *
     * @param privateKeyBase64 our interface private key (base64); required
     * @return a ready AmneziaWG .conf string
     * @throws IllegalArgumentException if privateKeyBase64 is null/empty
     */
    public static String buildFallbackConf(String privateKeyBase64) {
        return UmbraWarpConfig.assemble(privateKeyBase64, null, null, null, null, null);
    }
}
'''
created[0] += write_if_changed(os.path.join(WARP_DIR, "UmbraWarpFallback.java"), UMBRA_WARP_FALLBACK, "UmbraWarpFallback.java")

if not os.path.isfile(TEST_FILE):
    die(f"test file not found: {TEST_FILE}")
ts = open(TEST_FILE, encoding="utf-8").read()

test_box = [0]
NEW_TESTS = r'''    }

    @Test
    public void warpFallback_buildsValidDefaultConf() {
        String priv = "OURTESTprivateKeyBase64==";
        String conf = UmbraWarpFallback.buildFallbackConf(priv);
        assertTrue("has [Interface]", conf.contains("[Interface]"));
        assertTrue("has our private key", conf.contains("PrivateKey = OURTESTprivateKeyBase64=="));
        assertTrue("has default v4 address", conf.contains("Address = 172.16.0.2/32"));
        assertTrue("has MTU 1280", conf.contains("MTU = 1280"));
        assertTrue("has [Peer]", conf.contains("[Peer]"));
        assertTrue("has constant peer key", conf.contains("PublicKey = bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo="));
        assertTrue("has default endpoint", conf.contains("Endpoint = 162.159.192.1:2408"));
        assertTrue("has keepalive", conf.contains("PersistentKeepalive = 25"));
        assertTrue("no REDACTED placeholder", !conf.contains("REDACTED"));
        assertTrue("has fixed obfuscation headers", conf.contains("S1 = 0") && conf.contains("H1 = 1"));
    }

    @Test
    public void warpFallback_rejectsEmptyPrivateKey() {
        boolean threw = false;
        try {
            UmbraWarpFallback.buildFallbackConf("");
        } catch (IllegalArgumentException e) {
            threw = true;
        }
        assertTrue("empty private key must be rejected", threw);
    }
}
'''

if "warpFallback_buildsValidDefaultConf" in ts:
    print("  UmbraAwgConfigParseTest.java: fallback tests already present (idempotent)")
else:
    ts = replace_exact(ts, "    }\n}\n", NEW_TESTS, 1, "append fallback @Test", test_box)
    open(TEST_FILE, "w", encoding="utf-8").write(ts)
    print("  UmbraAwgConfigParseTest.java: +2 @Test (12 -> 14)")

EXPECTED_TEST_EDITS = 1
if test_box[0] not in (0, EXPECTED_TEST_EDITS):
    die(f"expected {EXPECTED_TEST_EDITS} test edit, applied {test_box[0]}")

if not os.path.isfile(BG):
    die(f"build.gradle not found: {BG}")
bs = open(BG, encoding="utf-8").read()
gradle_box = [0]
if "def verCode = 1272" in bs:
    bs = replace_exact(bs, "def verCode = 1272", "def verCode = 1273", 1, "verCode 1272->1273", gradle_box)
    open(BG, "w", encoding="utf-8").write(bs)
    print("  build.gradle: verCode 1272 -> 1273")
elif "def verCode = 1273" in bs:
    print("  build.gradle: verCode already 1273 (idempotent)")
else:
    die("verCode anchor not found (expected 'def verCode = 1272' or 1273)")

EXPECTED_GRADLE_EDITS = 1
if gradle_box[0] not in (0, EXPECTED_GRADLE_EDITS):
    die(f"expected {EXPECTED_GRADLE_EDITS} gradle edit, applied {gradle_box[0]}")

print("")
print(f"117_warp_fallback: {created[0]} file(s) written, {test_box[0]} test edit(s), {gradle_box[0]} gradle edit(s).")
print("  UmbraWarpFallback.buildFallbackConf() -> assemble() defaults; tests 12 -> 14; verCode 1273")
