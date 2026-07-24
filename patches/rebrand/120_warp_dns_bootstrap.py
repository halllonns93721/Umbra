#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
120_warp_dns_bootstrap.py  Phase D  slice D.2  interface DNS/DoH bootstrap

WHAT
  EDIT   UmbraWarpSplitTunnel.java     (+DOH_DNS[] + buildDnsCsv(): DoH resolver
                                        IPs, Cloudflare-first, NO CIDR suffix)
  EDIT   UmbraWarpConfigBuilder.java    (registered .conf: pass buildDnsCsv() as dnsCsv)
  EDIT   UmbraWarpFallback.java         (fallback .conf: pass buildDnsCsv() as dnsCsv)
  EDIT   UmbraAwgConfigParseTest.java   (+2 hermetic @Test; 18 -> 20)
  EDIT   TMessagesProj/build.gradle     (verCode 1275 -> 1276)

WHY
  Phase D.1 (patch 119) routes the DoH resolver IPs through the tunnel via
  AllowedIPs, but the [Interface] emitted NO 'DNS =' line: both the registered
  and the fallback .conf passed dnsCsv=null, so the tunneled app relied on system
  DNS (leak / breakage risk once routing tightens in D.3). This slice points the
  interface DNS at the same DoH resolvers already routed through WARP.

  DNS set (user-approved, Cloudflare-first): 1.1.1.1, 1.0.0.1, 8.8.8.8, 8.8.4.4,
  2606:4700:4700::1001, 2001:4860:4860::8844  (no CIDR suffix -- these are DNS
  server addresses, not routes).

  NOTE: apv3.stel.com is Telegram's app-level DoH host, NOT a WireGuard 'DNS ='
  value (that field takes IP addresses). Wiring it belongs to a separate client
  bootstrap slice (D.2b) and is intentionally out of scope here.

  The 'DNS =' emission itself already exists in UmbraWarpConfig.assemble() since
  patch 110 (emits when dnsCsv is non-empty); this slice only supplies the value.

Pure / hermetic (no networking, no Context) -> fully CI device-testable.
Forward-only, idempotent, hard-asserted edit counts.

Usage: python3 120_warp_dns_bootstrap.py <nagramx-src-root>
"""
import io
import os
import sys

EXPECTED_SPLITTUNNEL_EDITS = 1
EXPECTED_BUILDER_EDITS = 1
EXPECTED_FALLBACK_EDITS = 1
EXPECTED_TEST_EDITS = 1
EXPECTED_GRADLE_EDITS = 1


def die(msg):
    raise SystemExit("[patch120] FATAL: " + msg)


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
                print("[patch120] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch120] wrote " + label)


# --------------------------------------------------------------------------
# UmbraWarpSplitTunnel.java: add DOH_DNS[] + buildDnsCsv()
# --------------------------------------------------------------------------
SPLITTUNNEL_OLD = '''    public static String buildAllowedIpsCsv() {
        final StringBuilder sb = new StringBuilder();
        appendAll(sb, TELEGRAM_DC_V4);
        appendAll(sb, TELEGRAM_DC_V6);
        appendAll(sb, DOH_RESOLVERS);
        return sb.toString();
    }
'''

SPLITTUNNEL_NEW = '''    public static String buildAllowedIpsCsv() {
        final StringBuilder sb = new StringBuilder();
        appendAll(sb, TELEGRAM_DC_V4);
        appendAll(sb, TELEGRAM_DC_V6);
        appendAll(sb, DOH_RESOLVERS);
        return sb.toString();
    }

    /**
     * DoH resolver addresses (NO CIDR suffix) for the interface DNS line,
     * Cloudflare-first. Same resolvers already routed via AllowedIPs, so DNS
     * queries resolve through the tunnel rather than the system resolver.
     */
    static final String[] DOH_DNS = {
            "1.1.1.1",
            "1.0.0.1",
            "8.8.8.8",
            "8.8.4.4",
            "2606:4700:4700::1001",
            "2001:4860:4860::8844",
    };

    /** Build the interface DNS CSV from the DoH resolvers (Cloudflare-first). */
    public static String buildDnsCsv() {
        final StringBuilder dns = new StringBuilder();
        appendAll(dns, DOH_DNS);
        return dns.toString();
    }
'''


# --------------------------------------------------------------------------
# UmbraWarpConfigBuilder.java: pass buildDnsCsv() as dnsCsv (was null)
# --------------------------------------------------------------------------
BUILDER_OLD = '''                addressV6,
                null,
                endpoint,
'''

BUILDER_NEW = '''                addressV6,
                UmbraWarpSplitTunnel.buildDnsCsv(),
                endpoint,
'''


# --------------------------------------------------------------------------
# UmbraWarpFallback.java: pass buildDnsCsv() as dnsCsv (was 3rd null)
# --------------------------------------------------------------------------
FALLBACK_OLD = '''        return UmbraWarpConfig.assemble(privateKeyBase64, null, null, null, null, null,
'''

FALLBACK_NEW = '''        return UmbraWarpConfig.assemble(privateKeyBase64, null, null,
                UmbraWarpSplitTunnel.buildDnsCsv(), null, null,
'''


# --------------------------------------------------------------------------
# UmbraAwgConfigParseTest.java: append 2 @Test before class close
# --------------------------------------------------------------------------
TEST_TAIL_OLD = '''    }
}
'''

NEW_TEST_METHODS = '''    // --- patch 120 (Phase D, slice D.2): DNS/DoH bootstrap ---

    @Test
    public void dnsBootstrap_confCarriesDohResolversInInterface() throws Exception {
        final String priv = new KeyPair().getPrivateKey().toBase64();
        final String dns = UmbraWarpSplitTunnel.buildDnsCsv();
        final String conf = UmbraWarpConfig.assemble(priv, "172.16.0.2/32", null, dns,
                "162.159.192.1:2408", null, null, null, null);

        final int dnsIdx = conf.indexOf("DNS = ");
        final int peerIdx = conf.indexOf("[Peer]");
        assertTrue("DNS line must be emitted", dnsIdx >= 0);
        assertTrue("DNS must sit inside [Interface] (before [Peer])",
                peerIdx > 0 && dnsIdx < peerIdx);
        assertTrue("Cloudflare primary resolver must be present",
                conf.contains("1.1.1.1"));

        // the .conf must still parse cleanly with the DNS line present
        parse(conf);
    }

    @Test
    public void dnsBootstrap_dnsCsvIsCloudflareFirstAndCidrFree() {
        final String dns = UmbraWarpSplitTunnel.buildDnsCsv();
        assertTrue("DNS CSV must be non-empty", dns.length() > 0);
        assertTrue("Cloudflare must be first", dns.startsWith("1.1.1.1"));
        assertTrue("Cloudflare secondary present", dns.contains("1.0.0.1"));
        assertTrue("Google fallback present", dns.contains("8.8.8.8"));
        assertTrue("IPv6 resolver present", dns.contains("2606:4700:4700::1001"));
        assertTrue("DNS entries must NOT carry CIDR suffixes",
                !dns.contains("/32") && !dns.contains("/128"));
    }
'''

TEST_TAIL_NEW = '''    }

''' + NEW_TEST_METHODS + '''}
'''


def patch_split_tunnel(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp", "UmbraWarpSplitTunnel.java")
    if not os.path.isfile(path):
        die("missing UmbraWarpSplitTunnel.java: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "buildDnsCsv" not in t:
        t = replace_exact(t, SPLITTUNNEL_OLD, SPLITTUNNEL_NEW, 1, "DOH_DNS + buildDnsCsv", box)
    else:
        box.append("DOH_DNS + buildDnsCsv [present]")
    if len(box) != EXPECTED_SPLITTUNNEL_EDITS:
        die("splittunnel edits expected " + str(EXPECTED_SPLITTUNNEL_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraWarpSplitTunnel.java")


def patch_builder(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp", "UmbraWarpConfigBuilder.java")
    if not os.path.isfile(path):
        die("missing UmbraWarpConfigBuilder.java: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "buildDnsCsv" not in t:
        t = replace_exact(t, BUILDER_OLD, BUILDER_NEW, 1, "builder dns wiring", box)
    else:
        box.append("builder dns wiring [present]")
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
    if "buildDnsCsv" not in t:
        t = replace_exact(t, FALLBACK_OLD, FALLBACK_NEW, 1, "fallback dns wiring", box)
    else:
        box.append("fallback dns wiring [present]")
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
    if "dnsBootstrap_confCarriesDohResolversInInterface" not in t:
        t = replace_exact(t, TEST_TAIL_OLD, TEST_TAIL_NEW, 1, "2 dnsBootstrap @Test", box)
    else:
        box.append("dnsBootstrap @Test [present]")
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
    old = "def verCode = 1275"
    new = "def verCode = 1276"
    if new in t and old not in t:
        box.append("verCode [already 1276]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1275->1276", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        die("usage: 120_warp_dns_bootstrap.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    print("[patch120] Phase D.2: interface DNS/DoH bootstrap (Cloudflare-first)")
    patch_split_tunnel(src)
    patch_builder(src)
    patch_fallback(src)
    patch_test(src)
    patch_gradle(src)
    print("[patch120] done: DOH_DNS + buildDnsCsv + registered/fallback dnsCsv wiring "
          "+ 2 tests (18->20) + verCode 1276")


if __name__ == "__main__":
    main()
