#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
129_warp_bootstrap_cold_start.py  Phase E  slice E.4  pre-registered cold-start bootstrap

WHAT
  CREATE UmbraWarpBootstrap.java        pre-registered shared WARP .conf seed built via
                                        UmbraWarpConfig.assemble(...); no network, no Context.
  EDIT   UmbraWarpConfSuppliers.java     when on-device self-registration is unavailable
                                        (provision() -> Source.FALLBACK / null), serve the
                                        bootstrap seed instead of the useless local-key conf.
  EDIT   UmbraAwgConfigParseTest.java    +2 hermetic @Test.
  EDIT   TMessagesProj/build.gradle      verCode 1284 -> 1285.

WHY (device-test #3, CONFIRMED)
  Behind RF DPI, register() fails with a TLS SocketTimeout, so the provisioner returns the
  FALLBACK conf built from a freshly generated LOCAL key that Cloudflare never registered ->
  the WireGuard Noise handshake can never complete -> a cold device cannot get online.
  Baking a real, already-registered key pair lets the FIRST tunnel come up with no live
  registration call. Shared cold-start seed; per-user self-register replaces it later.

reserved: Cloudflare's 3-byte client_id/reserved demux value is intentionally NOT carried.
  The AmneziaWG config grammar has no reserved field, wgcf profiles omit it, and a registered
  key authenticates by Noise. If the device tunnel test shows reserved is required it must be
  injected at the backend level in a follow-up slice.

Pure/hermetic bootstrap builder -> CI-testable. The supplier edit is device-only. Forward-only,
idempotent, hard-asserted edit counts.

Usage: python3 129_warp_bootstrap_cold_start.py <nagramx-src-root>
"""
import io
import os
import sys

EXPECTED_SUPPLIER_EDITS = 1
EXPECTED_TEST_EDITS = 1
EXPECTED_GRADLE_EDITS = 1


def die(msg):
    raise SystemExit("[patch129] FATAL: " + msg)


def replace_exact(s, old, new, expected, label, box):
    n = s.count(old)
    if n != expected:
        die("anchor '" + label + "' expected " + str(expected) + " occ, found " + str(n))
    box.append(label)
    return s.replace(old, new, expected)


def write_if_changed(path, content, label):
    if os.path.exists(path):
        with io.open(path, "r", encoding="utf-8") as f:
            if f.read() == content:
                print("[patch129] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch129] wrote " + label)


def warp_dir(src):
    return os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp")


BOOTSTRAP_JAVA = r'''package org.telegram.umbra.warp;

/**
 * UmbraWarpBootstrap -- patch 129 (Phase E, slice E.4): cold-start bootstrap seed.
 *
 * Problem this solves (device-test #3, CONFIRMED): on first run behind DPI the
 * on-device Cloudflare WARP self-registration (WarpRegistrationClient.register)
 * fails with a TLS SocketTimeout, so UmbraWarpProvisioner returns the FALLBACK
 * conf -- built from a freshly generated LOCAL key that was never registered with
 * Cloudflare and therefore can never complete the WireGuard Noise handshake.
 * Result: a cold device cannot get online at all.
 *
 * This class supplies a PRE-REGISTERED bootstrap .conf (a real, already-registered
 * WARP key pair obtained out-of-band) so the very first tunnel can come up without
 * any live registration call. It is a shared cold-start seed, intentionally the
 * same for every install; per-user self-registration replaces it once traffic can
 * flow (later slice). Do NOT treat this key as a secret.
 *
 * reserved: Cloudflare's 3-byte client_id/"reserved" demux value is deliberately
 * NOT carried here. The AmneziaWG config grammar (org.amnezia.awg.config.Config)
 * has no reserved field, wgcf-generated profiles omit it, and a registered key
 * authenticates via the Noise handshake by key. Whether reserved is required in
 * practice is decided by the on-device tunnel test; if it is, it must be injected
 * at the backend level in a follow-up slice.
 *
 * Pure / hermetic: builds the .conf via UmbraWarpConfig.assemble(...). No network,
 * no Context -> fully CI-testable.
 */
public final class UmbraWarpBootstrap {

    /** Pre-registered WARP interface private key (shared cold-start seed; not a secret). */
    public static final String BOOTSTRAP_PRIVATE_KEY =
            "0LG60PN0egvo0AzieWtis2dJkU8sOHZKdJW2ed7GeUo=";
    /** Registered client v4 address (WARP shared NAT address). */
    public static final String BOOTSTRAP_ADDRESS_V4 = "172.16.0.2/32";
    /** Registered client v6 address (unique to this bootstrap account). */
    public static final String BOOTSTRAP_ADDRESS_V6 =
            "2606:4700:110:8acb:5a1a:b2ab:23bd:ad9c/128";
    /** WARP endpoint pinned by anycast IP (no DNS) to survive DPI DNS tampering. */
    public static final String BOOTSTRAP_ENDPOINT = "162.159.192.9:2408";

    private UmbraWarpBootstrap() {}

    /**
     * Build the pre-registered cold-start bootstrap .conf using the pinned WARP
     * peer key and endpoint IP with the registered key pair above.
     *
     * @return a ready AmneziaWG .conf string
     */
    public static String buildBootstrapConf() {
        return UmbraWarpConfig.assemble(
                BOOTSTRAP_PRIVATE_KEY,
                BOOTSTRAP_ADDRESS_V4,
                BOOTSTRAP_ADDRESS_V6,
                null,
                BOOTSTRAP_ENDPOINT,
                null,
                UmbraWarpConfig.WARP_PEER_PUBLIC_KEY);
    }
}
'''


NEW_TEST_METHODS = r'''    // --- patch 129 (Phase E, slice E.4): UmbraWarpBootstrap cold-start seed ---

    @Test
    public void warpBootstrap_buildsRegisteredColdStartConf() {
        final String conf = UmbraWarpBootstrap.buildBootstrapConf();
        assertTrue("has [Interface]", conf.contains("[Interface]"));
        assertTrue("uses the pre-registered bootstrap private key",
                conf.contains("PrivateKey = 0LG60PN0egvo0AzieWtis2dJkU8sOHZKdJW2ed7GeUo="));
        assertTrue("carries the registered v4 address", conf.contains("172.16.0.2/32"));
        assertTrue("carries the unique registered v6 address",
                conf.contains("2606:4700:110:8acb:5a1a:b2ab:23bd:ad9c/128"));
        assertTrue("has MTU 1280", conf.contains("MTU = 1280"));
        assertTrue("has [Peer]", conf.contains("[Peer]"));
        assertTrue("uses the constant WARP peer key",
                conf.contains("PublicKey = bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo="));
        assertTrue("pins the endpoint by anycast IP (no DNS)",
                conf.contains("Endpoint = 162.159.192.9:2408"));
        assertTrue("bootstrap conf is usable by the engine",
                UmbraWarpEngine.isUsableConf(conf));
    }

    @Test
    public void warpBootstrap_confIsStableAcrossCalls() {
        final String a = UmbraWarpBootstrap.buildBootstrapConf();
        final String b = UmbraWarpBootstrap.buildBootstrapConf();
        assertTrue("same private key each call",
                a.contains("PrivateKey = 0LG60PN0egvo0AzieWtis2dJkU8sOHZKdJW2ed7GeUo=")
                        && b.contains("PrivateKey = 0LG60PN0egvo0AzieWtis2dJkU8sOHZKdJW2ed7GeUo="));
        assertTrue("same endpoint each call",
                a.contains("Endpoint = 162.159.192.9:2408")
                        && b.contains("Endpoint = 162.159.192.9:2408"));
    }
'''

TEST_TAIL_OLD = "    }\n}\n"
TEST_TAIL_NEW = "    }\n\n" + NEW_TEST_METHODS + "}\n"

SUPPLIER_OLD = "            return result == null ? null : result.conf;\n"
SUPPLIER_NEW = (
    "            if (result == null || result.source == UmbraWarpProvisioner.Source.FALLBACK) {\n"
    "                // Umbra STEP 129 (Phase E.4): on-device self-registration was unavailable\n"
    "                // (e.g. Cloudflare API unreachable behind DPI). The local-key FALLBACK conf\n"
    "                // can never authenticate, so serve the pre-registered cold-start bootstrap seed.\n"
    "                return UmbraWarpBootstrap.buildBootstrapConf();\n"
    "            }\n"
    "            return result.conf;\n"
)


def patch_bootstrap(src):
    write_if_changed(os.path.join(warp_dir(src), "UmbraWarpBootstrap.java"),
                     BOOTSTRAP_JAVA, "UmbraWarpBootstrap.java")


def patch_supplier(src):
    path = os.path.join(warp_dir(src), "UmbraWarpConfSuppliers.java")
    if not os.path.isfile(path):
        die("missing UmbraWarpConfSuppliers.java (patch 125): " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "UmbraWarpBootstrap.buildBootstrapConf()" in t:
        box.append("supplier bootstrap [present]")
    else:
        t = replace_exact(t, SUPPLIER_OLD, SUPPLIER_NEW, 1, "supplier bootstrap fallback", box)
    if len(box) != EXPECTED_SUPPLIER_EDITS:
        die("supplier edits expected " + str(EXPECTED_SUPPLIER_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraWarpConfSuppliers.java")


def patch_test(src):
    path = os.path.join(src, "TMessagesProj", "src", "androidTest", "java", "org",
                        "telegram", "umbra", "warp", "UmbraAwgConfigParseTest.java")
    if not os.path.isfile(path):
        die("missing test file: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "warpBootstrap_buildsRegisteredColdStartConf" in t:
        box.append("bootstrap @Test [present]")
    else:
        t = replace_exact(t, TEST_TAIL_OLD, TEST_TAIL_NEW, 1, "2 bootstrap @Test", box)
    if len(box) != EXPECTED_TEST_EDITS:
        die("test edits expected " + str(EXPECTED_TEST_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraAwgConfigParseTest.java")


def patch_gradle(src):
    path = os.path.join(src, "TMessagesProj", "build.gradle")
    if not os.path.isfile(path):
        die("missing build.gradle: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    old = "def verCode = 1284"
    new = "def verCode = 1285"
    if new in t and old not in t:
        box.append("verCode [already 1285]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1284->1285", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        die("usage: 129_warp_bootstrap_cold_start.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    print("[patch129] Phase E.4: pre-registered cold-start bootstrap")
    patch_bootstrap(src)
    patch_supplier(src)
    patch_test(src)
    patch_gradle(src)
    print("[patch129] done: UmbraWarpBootstrap + supplier cold-start fallback + 2 tests + verCode 1285")


if __name__ == "__main__":
    main()
