#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
121_warp_protect_contract.py  Phase D  slice D.3  protect() contract (config-level, hermetic)

WHAT
  EDIT   UmbraWarpSplitTunnel.java     (+WARP_ENDPOINT_IP constant
                                        +allowedIpsExcludeEndpoint() invariant
                                        +protect() contract Javadoc)
  EDIT   UmbraAwgConfigParseTest.java   (+1 hermetic @Test; 20 -> 21)
  EDIT   TMessagesProj/build.gradle     (verCode 1276 -> 1277)

WHY
  Phase D.3 originally targeted a live VpnService.protect() on the WARP transport
  socket. RECON finding: the pipeline currently ends at a .conf STRING
  (UmbraWarpProvisioner) -- there is NO backend/Tunnel/setState(UP) yet, so there
  is no live socket to protect(). The real protect() therefore belongs to Phase E
  (auto-engage), where a backend exists.

  What IS enforceable now, hermetically in CI, is the CONFIG-LEVEL invariant that
  makes protect() safe: the WARP endpoint (162.159.192.0/24, host .1) and any
  full route (0.0.0.0/0, ::/0) must NEVER appear in AllowedIPs, otherwise the
  encrypted transport would loop back through the tunnel. Patch 119 already
  excludes the endpoint subnet; this slice pins that guarantee behind an explicit
  constant + invariant method + test, and documents the protect() contract that
  Phase E must honor at the socket level.

Pure / hermetic (no networking, no Context) -> fully CI device-testable.
Forward-only, idempotent, hard-asserted edit counts.

Usage: python3 121_warp_protect_contract.py <nagramx-src-root>
"""
import io
import os
import sys

EXPECTED_SPLITTUNNEL_EDITS = 1
EXPECTED_TEST_EDITS = 1
EXPECTED_GRADLE_EDITS = 1


def die(msg):
    raise SystemExit("[patch121] FATAL: " + msg)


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
                print("[patch121] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch121] wrote " + label)


# --------------------------------------------------------------------------
# UmbraWarpSplitTunnel.java: add endpoint constant + invariant + protect() doc
# --------------------------------------------------------------------------
SPLITTUNNEL_OLD = '''    /** Build the interface DNS CSV from the DoH resolvers (Cloudflare-first). */
    public static String buildDnsCsv() {
        final StringBuilder dns = new StringBuilder();
        appendAll(dns, DOH_DNS);
        return dns.toString();
    }
'''

SPLITTUNNEL_NEW = '''    /** Build the interface DNS CSV from the DoH resolvers (Cloudflare-first). */
    public static String buildDnsCsv() {
        final StringBuilder dns = new StringBuilder();
        appendAll(dns, DOH_DNS);
        return dns.toString();
    }

    /** WARP transport endpoint IP (host inside {@link #WARP_ENDPOINT_SUBNET}). */
    public static final String WARP_ENDPOINT_IP = "162.159.192.1";

    /**
     * protect() contract (Phase D.3 documentation; enforced at the socket level
     * in Phase E auto-engage).
     *
     * When the AmneziaWG backend is started (Phase E), the encrypted WARP
     * transport socket that targets {@link #WARP_ENDPOINT_IP} MUST be protected
     * (VpnService.protect) so it is NOT routed back into the tunnel -- otherwise
     * the transport would loop through WARP and the tunnel could never establish.
     *
     * At configuration level this is ALREADY guaranteed: {@link #buildAllowedIpsCsv()}
     * deliberately excludes the WARP endpoint subnet and never emits a full route
     * (0.0.0.0/0 or ::/0). This method asserts that config-level invariant and is
     * exercised hermetically in CI; the live socket-level protect() lands in
     * Phase E where a running backend actually exists.
     *
     * @param allowedIpsCsv the AllowedIPs CSV to check (null/empty is trivially safe)
     * @return true iff it routes neither the WARP endpoint nor a full v4/v6 route
     */
    public static boolean allowedIpsExcludeEndpoint(final String allowedIpsCsv) {
        if (allowedIpsCsv == null || allowedIpsCsv.isEmpty()) {
            return true;
        }
        return !allowedIpsCsv.contains("162.159.192.")
                && !allowedIpsCsv.contains("0.0.0.0/0")
                && !allowedIpsCsv.contains("::/0");
    }
'''


# --------------------------------------------------------------------------
# UmbraAwgConfigParseTest.java: append 1 @Test before class close
# --------------------------------------------------------------------------
TEST_TAIL_OLD = '''    }
}
'''

NEW_TEST_METHODS = '''    // --- patch 121 (Phase D, slice D.3): protect() contract (config-level, hermetic) ---

    @Test
    public void protectContract_allowedIpsExcludeWarpEndpointAndNeverFullRoute() {
        final String allowed = UmbraWarpSplitTunnel.buildAllowedIpsCsv();
        assertTrue("WARP endpoint IP must never be routed into the tunnel",
                !allowed.contains(UmbraWarpSplitTunnel.WARP_ENDPOINT_IP));
        assertTrue("WARP endpoint subnet must never be routed",
                !allowed.contains("162.159.192."));
        assertTrue("must never full-route v4 (0.0.0.0/0)",
                !allowed.contains("0.0.0.0/0"));
        assertTrue("must never full-route v6 (::/0)",
                !allowed.contains("::/0"));
        assertTrue("invariant helper must confirm the real AllowedIPs are safe",
                UmbraWarpSplitTunnel.allowedIpsExcludeEndpoint(allowed));

        // negative controls: the helper MUST reject unsafe routing scopes
        assertTrue("helper must reject a full v4 route",
                !UmbraWarpSplitTunnel.allowedIpsExcludeEndpoint("0.0.0.0/0"));
        assertTrue("helper must reject a full v6 route",
                !UmbraWarpSplitTunnel.allowedIpsExcludeEndpoint("::/0"));
        assertTrue("helper must reject the WARP endpoint",
                !UmbraWarpSplitTunnel.allowedIpsExcludeEndpoint("162.159.192.1/32"));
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
    if "allowedIpsExcludeEndpoint" not in t:
        t = replace_exact(t, SPLITTUNNEL_OLD, SPLITTUNNEL_NEW, 1, "endpoint invariant + protect contract", box)
    else:
        box.append("endpoint invariant [present]")
    if len(box) != EXPECTED_SPLITTUNNEL_EDITS:
        die("splittunnel edits expected " + str(EXPECTED_SPLITTUNNEL_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraWarpSplitTunnel.java")


def patch_test(src):
    path = os.path.join(src, "TMessagesProj", "src", "androidTest", "java", "org",
                        "telegram", "umbra", "warp", "UmbraAwgConfigParseTest.java")
    if not os.path.isfile(path):
        die("missing test file: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "protectContract_allowedIpsExcludeWarpEndpointAndNeverFullRoute" not in t:
        t = replace_exact(t, TEST_TAIL_OLD, TEST_TAIL_NEW, 1, "1 protectContract @Test", box)
    else:
        box.append("protectContract @Test [present]")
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
    old = "def verCode = 1276"
    new = "def verCode = 1277"
    if new in t and old not in t:
        box.append("verCode [already 1277]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1276->1277", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        die("usage: 121_warp_protect_contract.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    print("[patch121] Phase D.3: protect() contract + hermetic endpoint-exclusion guarantee")
    patch_split_tunnel(src)
    patch_test(src)
    patch_gradle(src)
    print("[patch121] done: WARP_ENDPOINT_IP + allowedIpsExcludeEndpoint + protect() contract "
          "+ 1 test (20->21) + verCode 1277")


if __name__ == "__main__":
    main()
