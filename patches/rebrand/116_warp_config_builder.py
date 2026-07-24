#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
patch 116  Phase C.2  slice 5  WARP .conf assembly wiring

WHAT
  EDIT   UmbraWarpConfig.java           (+2: 7-arg assemble overload; peer line uses it)
  CREATE UmbraWarpConfigBuilder.java    (pure bridge: WarpRegistration + priv key -> .conf)
  EDIT   UmbraAwgConfigParseTest.java    (+2 hermetic @Test; 10 -> 12)
  EDIT   TMessagesProj/build.gradle      (verCode 1271 -> 1272)

Pure / hermetic (no networking) -> fully CI-testable. Forward-only, idempotent,
hard-asserted edit counts.
"""
import io
import os
import sys

EXPECTED_CONFIG_EDITS = 2
EXPECTED_TEST_EDITS = 1
EXPECTED_GRADLE_EDITS = 1


def die(msg):
    raise SystemExit("[patch116] FATAL: " + msg)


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
                print("[patch116] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch116] wrote " + label)


# --------------------------------------------------------------------------
# UmbraWarpConfig.java anchors
# --------------------------------------------------------------------------
CONFIG_HEADER_OLD = '''    public static String assemble(String privateKeyBase64,
                                  String addressV4,
                                  String addressV6,
                                  String dnsCsv,
                                  String endpoint,
                                  JunkParams junk) {
'''

CONFIG_HEADER_NEW = '''    public static String assemble(String privateKeyBase64,
                                  String addressV4,
                                  String addressV6,
                                  String dnsCsv,
                                  String endpoint,
                                  JunkParams junk) {
        return assemble(privateKeyBase64, addressV4, addressV6, dnsCsv, endpoint, junk,
                WARP_PEER_PUBLIC_KEY);
    }

    /**
     * Assemble an AmneziaWG .conf with an explicit peer public key. If
     * peerPublicKey is null or empty, falls back to WARP_PEER_PUBLIC_KEY.
     */
    public static String assemble(String privateKeyBase64,
                                  String addressV4,
                                  String addressV6,
                                  String dnsCsv,
                                  String endpoint,
                                  JunkParams junk,
                                  String peerPublicKey) {
'''

CONFIG_PEER_OLD = "append(WARP_PEER_PUBLIC_KEY)"
CONFIG_PEER_NEW = "append((peerPublicKey == null || peerPublicKey.isEmpty()) ? WARP_PEER_PUBLIC_KEY : peerPublicKey)"


# --------------------------------------------------------------------------
# UmbraWarpConfigBuilder.java (new file)
# --------------------------------------------------------------------------
BUILDER_JAVA = '''package org.telegram.umbra.warp;

/**
 * UmbraWarpConfigBuilder -- patch 116 (Phase C.2, slice 5).
 *
 * Pure, hermetic bridge: turns a live WarpRegistration + our interface private
 * key into an AmneziaWG .conf via UmbraWarpConfig.assemble(...). No networking,
 * no persistence, no Android Context -- fully CI-testable.
 *
 * Decisions:
 *   - Peer public key comes from the registration response (authoritative);
 *     UmbraWarpConfig.assemble falls back to the pinned constant if it is empty.
 *   - Endpoint is pinned by the registration v4 ip:port (no DNS); falls back to
 *     the endpoint host, then to WARP_DEFAULT_ENDPOINT inside assemble().
 *   - Client addresses are normalized to CIDR (/32 v4, /128 v6) when the server
 *     returned a bare address (matches wgcf behavior).
 *   - DNS is intentionally omitted here (DNS scope = Phase D).
 */
public final class UmbraWarpConfigBuilder {

    private UmbraWarpConfigBuilder() {}

    /**
     * Build an AmneziaWG .conf from a completed WARP registration and our key.
     *
     * @param registration     parsed registration response; required
     * @param privateKeyBase64  our interface private key (base64); required
     * @return the .conf string
     */
    public static String buildConf(final WarpRegistrationClient.WarpRegistration registration,
            final String privateKeyBase64) {
        if (registration == null) {
            throw new IllegalArgumentException("registration required");
        }
        final String addressV4 = withCidr(registration.clientAddressV4, "/32");
        final String addressV6 = withCidr(registration.clientAddressV6, "/128");
        final String endpoint = pickEndpoint(registration);
        return UmbraWarpConfig.assemble(
                privateKeyBase64,
                addressV4,
                addressV6,
                null,
                endpoint,
                null,
                registration.peerPublicKey);
    }

    /** Prefer the v4 endpoint (pin by ip:port, no DNS); fall back to host, else null. */
    static String pickEndpoint(final WarpRegistrationClient.WarpRegistration registration) {
        if (registration.endpointV4 != null && !registration.endpointV4.isEmpty()) {
            return registration.endpointV4;
        }
        if (registration.endpointHost != null && !registration.endpointHost.isEmpty()) {
            return registration.endpointHost;
        }
        return null;
    }

    /** Append a CIDR suffix if the address lacks one; null/empty -> null (omitted). */
    static String withCidr(final String address, final String suffix) {
        if (address == null || address.isEmpty()) {
            return null;
        }
        return address.contains("/") ? address : address + suffix;
    }
}
'''


# --------------------------------------------------------------------------
# UmbraAwgConfigParseTest.java anchors (append 2 @Test before class close)
# --------------------------------------------------------------------------
TEST_TAIL_OLD = '''    }
}
'''

NEW_TEST_METHODS = '''    // --- patch 116 (Phase C.2, slice 5): WARP .conf assembly wiring ---

    @Test
    public void warpConfigBuilder_usesRegistrationPeerKeyAndAddresses() {
        final WarpRegistrationClient.WarpRegistration reg =
                new WarpRegistrationClient.WarpRegistration(
                        "REGPEERKEYbase64=",
                        "engage.cloudflareclient.com:2408",
                        "162.159.192.1:2408",
                        "[2606:4700:d0::a29f:c001]:2408",
                        "172.16.0.2",
                        "2606:4700:110:8949::1",
                        "acc-1", "tok-1");
        final String conf = UmbraWarpConfigBuilder.buildConf(reg, "PRIVKEYbase64==");
        assertTrue("private key present", conf.contains("PrivateKey = PRIVKEYbase64=="));
        assertTrue("v4 normalized to /32", conf.contains("172.16.0.2/32"));
        assertTrue("v6 normalized to /128", conf.contains("2606:4700:110:8949::1/128"));
        assertTrue("endpoint pinned by v4 ip", conf.contains("Endpoint = 162.159.192.1:2408"));
        assertTrue("peer key from registration", conf.contains("PublicKey = REGPEERKEYbase64="));
        assertTrue("hardcoded peer key not used when reg provides one",
                !conf.contains("bmXOC+F1FxEMF9dyiK2H5"));
    }

    @Test
    public void warpConfigBuilder_fallsBackToConstantPeerKeyWhenMissing() {
        final WarpRegistrationClient.WarpRegistration reg =
                new WarpRegistrationClient.WarpRegistration(
                        "", "", "", "", "172.16.0.9", "", "acc-2", "tok-2");
        final String conf = UmbraWarpConfigBuilder.buildConf(reg, "PRIV2==");
        assertTrue("falls back to constant peer key",
                conf.contains("PublicKey = bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo="));
        assertTrue("falls back to default endpoint",
                conf.contains("Endpoint = 162.159.192.1:2408"));
        assertTrue("v4 normalized", conf.contains("172.16.0.9/32"));
    }
'''

TEST_TAIL_NEW = '''    }

''' + NEW_TEST_METHODS + '''}
'''


def patch_config(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp", "UmbraWarpConfig.java")
    if not os.path.isfile(path):
        die("missing UmbraWarpConfig.java: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "String peerPublicKey) {" not in t:
        t = replace_exact(t, CONFIG_HEADER_OLD, CONFIG_HEADER_NEW, 1, "assemble 7-arg overload", box)
    else:
        box.append("assemble 7-arg overload [present]")
    if "? WARP_PEER_PUBLIC_KEY : peerPublicKey" not in t:
        t = replace_exact(t, CONFIG_PEER_OLD, CONFIG_PEER_NEW, 1, "peer key param", box)
    else:
        box.append("peer key param [present]")
    if len(box) != EXPECTED_CONFIG_EDITS:
        die("config edits expected " + str(EXPECTED_CONFIG_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraWarpConfig.java")
    print("[patch116] config edits: " + ", ".join(box))


def patch_builder(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp", "UmbraWarpConfigBuilder.java")
    write_if_changed(path, BUILDER_JAVA, "UmbraWarpConfigBuilder.java")


def patch_test(src):
    path = os.path.join(src, "TMessagesProj", "src", "androidTest", "java", "org",
                        "telegram", "umbra", "warp", "UmbraAwgConfigParseTest.java")
    if not os.path.isfile(path):
        die("missing test file: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "warpConfigBuilder_usesRegistrationPeerKeyAndAddresses" not in t:
        t = replace_exact(t, TEST_TAIL_OLD, TEST_TAIL_NEW, 1, "2 warpConfigBuilder @Test", box)
    else:
        box.append("warpConfigBuilder @Test [present]")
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
    old = "def verCode = 1271"
    new = "def verCode = 1272"
    if new in t and old not in t:
        box.append("verCode [already 1272]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1271->1272", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        die("usage: 116_warp_config_builder.py <nagramx-src-root>")
    src = sys.argv[1]
    print("[patch116] slice 5: WARP .conf assembly wiring")
    patch_config(src)
    patch_builder(src)
    patch_test(src)
    patch_gradle(src)
    print("[patch116] done: UmbraWarpConfig overload + UmbraWarpConfigBuilder + 2 tests (10->12) + verCode 1272")


if __name__ == "__main__":
    main()
