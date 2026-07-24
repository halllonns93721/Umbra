#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
119_warp_split_tunnel.py  Phase D  slice D.1  WARP split-tunnel routing scope

WHAT
  CREATE UmbraWarpSplitTunnel.java   (pure source of AllowedIPs + IncludedApplications)
  EDIT   UmbraWarpConfig.java         (+3: 9-arg assemble overload; emit
                                       IncludedApplications in [Interface];
                                       emit AllowedIPs in [Peer])
  EDIT   UmbraWarpConfigBuilder.java   (registered .conf carries split-tunnel scope)
  EDIT   UmbraWarpFallback.java        (fallback .conf carries split-tunnel scope)
  EDIT   UmbraAwgConfigParseTest.java  (+2 hermetic @Test; 16 -> 18)
  EDIT   TMessagesProj/build.gradle    (verCode 1274 -> 1275)

Split-tunnel contract (Auto-Bypass spec):
  IncludedApplications = one.umbra.app  (ONLY the Umbra app is tunneled; never 0.0.0.0/0)
  AllowedIPs = Telegram DC ranges (v4+v6) + DoH resolver IPs
  The WARP endpoint subnet (162.159.192.0/24) is deliberately EXCLUDED so the
  encrypted transport is not routed back into the tunnel (protect() = Phase D.3).

Pure / hermetic (no networking, no Context) -> fully CI device-testable.
Forward-only, idempotent, hard-asserted edit counts.

Usage: python3 119_warp_split_tunnel.py <nagramx-src-root>
"""
import io
import os
import sys

EXPECTED_CONFIG_EDITS = 3
EXPECTED_BUILDER_EDITS = 1
EXPECTED_FALLBACK_EDITS = 1
EXPECTED_TEST_EDITS = 1
EXPECTED_GRADLE_EDITS = 1


def die(msg):
    raise SystemExit("[patch119] FATAL: " + msg)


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
                print("[patch119] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch119] wrote " + label)


# --------------------------------------------------------------------------
# UmbraWarpSplitTunnel.java (new file)
# --------------------------------------------------------------------------
SPLIT_TUNNEL_JAVA = r'''package org.telegram.umbra.warp;

/**
 * UmbraWarpSplitTunnel -- patch 119 (Phase D, slice D.1). Pure, hermetic source
 * of the Umbra split-tunnel routing scope: which application is tunneled
 * (IncludedApplications) and which destination networks are routed through WARP
 * (AllowedIPs = Telegram DC ranges + DoH resolvers). Never 0.0.0.0/0.
 *
 * The WARP endpoint subnet is deliberately EXCLUDED from AllowedIPs so the
 * encrypted transport itself is not routed back into the tunnel; enforcing that
 * at the socket level (protect()) is Phase D.3.
 */
public final class UmbraWarpSplitTunnel {

    private UmbraWarpSplitTunnel() {}

    /** Only the Umbra app's traffic is placed inside the tunnel. */
    public static final String INCLUDED_APPLICATIONS = "one.umbra.app";

    /** WARP endpoint subnet -- MUST NOT be routed through the tunnel. */
    public static final String WARP_ENDPOINT_SUBNET = "162.159.192.0/24";

    /** Telegram data-center IPv4 ranges (CIDR). */
    static final String[] TELEGRAM_DC_V4 = {
            "149.154.160.0/20",
            "185.76.151.0/24",
            "91.105.192.0/23",
            "91.108.4.0/22",
            "91.108.8.0/22",
            "91.108.12.0/22",
            "91.108.16.0/22",
            "91.108.20.0/22",
            "91.108.56.0/22",
    };

    /** Telegram data-center IPv6 ranges (CIDR). */
    static final String[] TELEGRAM_DC_V6 = {
            "2001:67c:4e8::/48",
            "2001:b28:f23c::/48",
            "2001:b28:f23d::/48",
            "2001:b28:f23f::/48",
            "2a0a:f280::/32",
    };

    /** DoH resolver IPs so DNS-over-HTTPS bootstrap resolves through the tunnel. */
    static final String[] DOH_RESOLVERS = {
            "8.8.8.8/32",
            "8.8.4.4/32",
            "1.1.1.1/32",
            "1.0.0.1/32",
            "2606:4700:4700::1001/128",
            "2001:4860:4860::8844/128",
    };

    /**
     * Build the AllowedIPs CSV: Telegram DC ranges (v4+v6) + DoH resolvers.
     * Deliberately excludes the WARP endpoint subnet and never uses 0.0.0.0/0.
     */
    public static String buildAllowedIpsCsv() {
        final StringBuilder sb = new StringBuilder();
        appendAll(sb, TELEGRAM_DC_V4);
        appendAll(sb, TELEGRAM_DC_V6);
        appendAll(sb, DOH_RESOLVERS);
        return sb.toString();
    }

    private static void appendAll(final StringBuilder sb, final String[] cidrs) {
        for (final String cidr : cidrs) {
            if (sb.length() > 0) {
                sb.append(", ");
            }
            sb.append(cidr);
        }
    }
}
'''


# --------------------------------------------------------------------------
# UmbraWarpConfig.java anchors
# --------------------------------------------------------------------------
CONFIG_HEADER_OLD = '''    public static String assemble(String privateKeyBase64,
                                  String addressV4,
                                  String addressV6,
                                  String dnsCsv,
                                  String endpoint,
                                  JunkParams junk,
                                  String peerPublicKey) {
'''

CONFIG_HEADER_NEW = '''    public static String assemble(String privateKeyBase64,
                                  String addressV4,
                                  String addressV6,
                                  String dnsCsv,
                                  String endpoint,
                                  JunkParams junk,
                                  String peerPublicKey) {
        return assemble(privateKeyBase64, addressV4, addressV6, dnsCsv, endpoint, junk,
                peerPublicKey, null, null);
    }

    /**
     * Assemble an AmneziaWG .conf with split-tunnel routing scope (Phase D.1).
     * When allowedIpsCsv is non-empty it is emitted as the peer's AllowedIPs;
     * when includedApplicationsCsv is non-empty it is emitted as the interface's
     * IncludedApplications (app-level split tunneling). Both are omitted when
     * null/empty, preserving pre-Phase-D behavior.
     */
    public static String assemble(String privateKeyBase64,
                                  String addressV4,
                                  String addressV6,
                                  String dnsCsv,
                                  String endpoint,
                                  JunkParams junk,
                                  String peerPublicKey,
                                  String allowedIpsCsv,
                                  String includedApplicationsCsv) {
'''

CONFIG_INTERFACE_OLD = r'''        // I1..I5 intentionally omitted (direct-WARP compatibility).
        sb.append("\n[Peer]\n");
'''

CONFIG_INTERFACE_NEW = r'''        // I1..I5 intentionally omitted (direct-WARP compatibility).
        if (includedApplicationsCsv != null && !includedApplicationsCsv.isEmpty()) {
            sb.append("IncludedApplications = ").append(includedApplicationsCsv).append("\n");
        }
        sb.append("\n[Peer]\n");
'''

CONFIG_PEER_OLD = '''        // NOTE: AllowedIPs deliberately NOT set here (split-tunnel scope = Phase D).
'''

CONFIG_PEER_NEW = r'''        if (allowedIpsCsv != null && !allowedIpsCsv.isEmpty()) {
            sb.append("AllowedIPs = ").append(allowedIpsCsv).append("\n");
        }
'''


# --------------------------------------------------------------------------
# UmbraWarpConfigBuilder.java anchors
# --------------------------------------------------------------------------
BUILDER_OLD = '''        return UmbraWarpConfig.assemble(
                privateKeyBase64,
                addressV4,
                addressV6,
                null,
                endpoint,
                null,
                registration.peerPublicKey);
'''

BUILDER_NEW = '''        return UmbraWarpConfig.assemble(
                privateKeyBase64,
                addressV4,
                addressV6,
                null,
                endpoint,
                null,
                registration.peerPublicKey,
                UmbraWarpSplitTunnel.buildAllowedIpsCsv(),
                UmbraWarpSplitTunnel.INCLUDED_APPLICATIONS);
'''


# --------------------------------------------------------------------------
# UmbraWarpFallback.java anchors
# --------------------------------------------------------------------------
FALLBACK_OLD = '''        return UmbraWarpConfig.assemble(privateKeyBase64, null, null, null, null, null);
'''

FALLBACK_NEW = '''        return UmbraWarpConfig.assemble(privateKeyBase64, null, null, null, null, null,
                null,
                UmbraWarpSplitTunnel.buildAllowedIpsCsv(),
                UmbraWarpSplitTunnel.INCLUDED_APPLICATIONS);
'''


# --------------------------------------------------------------------------
# UmbraAwgConfigParseTest.java anchors (append 2 @Test before class close)
# --------------------------------------------------------------------------
TEST_TAIL_OLD = '''    }
}
'''

NEW_TEST_METHODS = '''    // --- patch 119 (Phase D, slice D.1): split-tunnel routing scope ---

    @Test
    public void splitTunnel_confCarriesAllowedIpsAndIncludedApp() throws Exception {
        final String priv = new KeyPair().getPrivateKey().toBase64();
        final String allowed = UmbraWarpSplitTunnel.buildAllowedIpsCsv();
        final String conf = UmbraWarpConfig.assemble(priv, "172.16.0.2/32", null, null,
                "162.159.192.1:2408", null, null, allowed,
                UmbraWarpSplitTunnel.INCLUDED_APPLICATIONS);

        final Config cfg = parse(conf);
        final String includedApps = cfg.getInterface().getIncludedApplications().toString();
        assertTrue("umbra app must be inside the tunnel",
                includedApps.contains("one.umbra.app"));

        final String allowedIps = cfg.getPeers().get(0).getAllowedIps().toString();
        assertTrue("Telegram DC v4 range must be routed",
                allowedIps.contains("149.154.160.0/20"));
        assertTrue("DoH resolver must be routed", allowedIps.contains("1.1.1.1/32"));
        assertTrue("WARP endpoint must NOT be routed into the tunnel",
                !allowedIps.contains("162.159.192"));
    }

    @Test
    public void splitTunnel_allowedIpsExcludeEndpointAndNeverFullRoute() {
        final String allowed = UmbraWarpSplitTunnel.buildAllowedIpsCsv();
        assertTrue("allowed IPs must be non-empty", allowed.length() > 0);
        assertTrue("must include a Telegram DC v4 range",
                allowed.contains("91.108.56.0/22"));
        assertTrue("must include a Telegram DC v6 range",
                allowed.contains("2001:67c:4e8::/48"));
        assertTrue("must include a DoH resolver", allowed.contains("1.0.0.1/32"));
        assertTrue("WARP endpoint subnet must be excluded",
                !allowed.contains("162.159.192.0/24"));
        assertTrue("must never full-route 0.0.0.0/0", !allowed.contains("0.0.0.0/0"));
    }
'''

TEST_TAIL_NEW = '''    }

''' + NEW_TEST_METHODS + '''}
'''


def patch_split_tunnel(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp", "UmbraWarpSplitTunnel.java")
    write_if_changed(path, SPLIT_TUNNEL_JAVA, "UmbraWarpSplitTunnel.java")


def patch_config(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp", "UmbraWarpConfig.java")
    if not os.path.isfile(path):
        die("missing UmbraWarpConfig.java: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "String includedApplicationsCsv) {" not in t:
        t = replace_exact(t, CONFIG_HEADER_OLD, CONFIG_HEADER_NEW, 1, "assemble 9-arg overload", box)
    else:
        box.append("assemble 9-arg overload [present]")
    if "IncludedApplications = " not in t:
        t = replace_exact(t, CONFIG_INTERFACE_OLD, CONFIG_INTERFACE_NEW, 1, "IncludedApplications emit", box)
    else:
        box.append("IncludedApplications emit [present]")
    if 'sb.append("AllowedIPs = ")' not in t:
        t = replace_exact(t, CONFIG_PEER_OLD, CONFIG_PEER_NEW, 1, "AllowedIPs emit", box)
    else:
        box.append("AllowedIPs emit [present]")
    if len(box) != EXPECTED_CONFIG_EDITS:
        die("config edits expected " + str(EXPECTED_CONFIG_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraWarpConfig.java")
    print("[patch119] config edits: " + ", ".join(box))


def patch_builder(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp", "UmbraWarpConfigBuilder.java")
    if not os.path.isfile(path):
        die("missing UmbraWarpConfigBuilder.java: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "UmbraWarpSplitTunnel.buildAllowedIpsCsv()" not in t:
        t = replace_exact(t, BUILDER_OLD, BUILDER_NEW, 1, "builder split-tunnel wiring", box)
    else:
        box.append("builder split-tunnel wiring [present]")
    if len(box) != EXPECTED_BUILDER_EDITS:
        die("builder edits expected " + str(EXPECTED_BUILDER_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraWarpConfigBuilder.java")


def patch_fallback(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp", "UmbraWarpFallback.java")
    if not os.path.isfile(path):
        die("missing UmbraWarpFallback.java: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "UmbraWarpSplitTunnel" not in t:
        t = replace_exact(t, FALLBACK_OLD, FALLBACK_NEW, 1, "fallback split-tunnel wiring", box)
    else:
        box.append("fallback split-tunnel wiring [present]")
    if len(box) != EXPECTED_FALLBACK_EDITS:
        die("fallback edits expected " + str(EXPECTED_FALLBACK_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraWarpFallback.java")


def patch_test(src):
    path = os.path.join(src, "TMessagesProj", "src", "androidTest", "java", "org",
                        "telegram", "umbra", "warp", "UmbraAwgConfigParseTest.java")
    if not os.path.isfile(path):
        die("missing test file: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "splitTunnel_confCarriesAllowedIpsAndIncludedApp" not in t:
        t = replace_exact(t, TEST_TAIL_OLD, TEST_TAIL_NEW, 1, "2 splitTunnel @Test", box)
    else:
        box.append("splitTunnel @Test [present]")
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
    old = "def verCode = 1274"
    new = "def verCode = 1275"
    if new in t and old not in t:
        box.append("verCode [already 1275]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1274->1275", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        die("usage: 119_warp_split_tunnel.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    print("[patch119] Phase D.1: WARP split-tunnel routing scope")
    patch_split_tunnel(src)
    patch_config(src)
    patch_builder(src)
    patch_fallback(src)
    patch_test(src)
    patch_gradle(src)
    print("[patch119] done: UmbraWarpSplitTunnel + assemble 9-arg overload + "
          "registered/fallback split-tunnel + 2 tests (16->18) + verCode 1275")


if __name__ == "__main__":
    main()
