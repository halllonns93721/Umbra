#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
122_warp_tunnel.py  Phase E  slice E.1a  UmbraWarpTunnel (Tunnel impl) + hermetic split-tunnel parse assertions

WHAT
  CREATE UmbraWarpTunnel.java            (implements org.amnezia.awg.backend.Tunnel;
                                          name <=15 + NAME_PATTERN; tracks backend
                                          state via onStateChange; pure / hermetic)
  EDIT   UmbraAwgConfigParseTest.java     (+2 imports: backend.Tunnel, config.InetNetwork;
                                          +2 hermetic @Test; 21 -> 23)
  EDIT   TMessagesProj/build.gradle       (verCode 1277 -> 1278)

WHY
  Phase E's entry point is Backend.setState(Tunnel, State, Config). This slice
  adds the Tunnel implementation (the object the backend drives) as a pure,
  CI-testable unit -- no VpnService / Context, so it runs in
  connectedAndroidTest without VPN consent. It also strengthens the config
  assertions by parsing the REAL end-to-end fallback .conf
  (UmbraWarpFallback.buildFallbackConf) and checking the PARSED Config objects:
  exactly one included app (one.umbra.app), no excludes, endpoint present but
  NEVER inside the routed AllowedIPs, and no full route (mask 0).

  The live GoBackend.setState(UP) wiring + VpnService manifest/consent + the
  settings toggle are later on-device Phase E slices. GoBackend already calls
  VpnService.protect() on both transport sockets internally (byte-confirmed),
  so no app-level protect() is required.

ABI NOTE (fix, Build #235 compile-fail root cause)
  The runtime dependency is com.zaneschepke:amneziawg-android:2.3.7, NOT the
  canonical amnezia-vpn/amneziawg-android. The zaneschepke fork's
  org.amnezia.awg.backend.Tunnel interface declares TWO EXTRA abstract methods
  that the canonical interface does not:
      Boolean isIpv4ResolutionPreferred();
      Boolean isMetered();
  and its State enum is {DOWN, UP} (no TOGGLE). UmbraWarpTunnel therefore
  implements all four abstract methods against the FORK ABI (ORIGIN-IS-TRUTH).

Pure / hermetic (no networking, no Context) -> fully CI device-testable.
Forward-only, idempotent, hard-asserted edit counts.

Usage: python3 122_warp_tunnel.py <nagramx-src-root>
"""
import io
import os
import sys

EXPECTED_TEST_EDITS = 2
EXPECTED_GRADLE_EDITS = 1


def die(msg):
    raise SystemExit("[patch122] FATAL: " + msg)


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
                print("[patch122] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch122] wrote " + label)


# --------------------------------------------------------------------------
# UmbraWarpTunnel.java (new file)
# --------------------------------------------------------------------------
TUNNEL_JAVA = r'''package org.telegram.umbra.warp;

import org.amnezia.awg.backend.Tunnel;

/**
 * UmbraWarpTunnel -- patch 122 (Phase E, slice E.1a). Minimal {@link Tunnel}
 * implementation that the AmneziaWG backend drives for the Umbra WARP tunnel.
 *
 * Pure and hermetic: it only holds the tunnel name (validated against
 * {@link Tunnel#NAME_PATTERN}, max 15 chars) and tracks the last {@link State}
 * reported by the backend through {@link #onStateChange(State)}. It has no
 * Android / VpnService / Context dependencies, so it is fully exercised in CI.
 *
 * ABI: the runtime dependency is com.zaneschepke:amneziawg-android:2.3.7, whose
 * Tunnel interface declares four abstract methods -- getName(),
 * onStateChange(State), isIpv4ResolutionPreferred() and isMetered() -- and a
 * State enum of {DOWN, UP} (no TOGGLE). All four are implemented here.
 *
 * The live backend wiring (GoBackend.setState(this, State.UP, config)) plus the
 * VpnService manifest / consent flow and the settings toggle land in later
 * on-device Phase E slices. GoBackend calls VpnService.protect() on its own
 * transport sockets internally, so no app-level protect() is required here.
 */
public final class UmbraWarpTunnel implements Tunnel {

    /** Interface name: <=15 chars and matches {@link Tunnel#NAME_PATTERN}. */
    public static final String TUNNEL_NAME = "umbra-warp";

    /** Listener notified whenever the backend changes the tunnel state. */
    public interface StateListener {
        void onUmbraWarpStateChange(State newState);
    }

    private volatile State lastState = State.DOWN;
    private volatile StateListener listener;

    public UmbraWarpTunnel() {
    }

    public UmbraWarpTunnel(final StateListener listener) {
        this.listener = listener;
    }

    @Override
    public String getName() {
        return TUNNEL_NAME;
    }

    @Override
    public void onStateChange(final State newState) {
        lastState = newState;
        final StateListener l = listener;
        if (l != null) {
            l.onUmbraWarpStateChange(newState);
        }
    }

    /**
     * Prefer IPv4 host resolution: the Umbra WARP endpoint is an IPv4 literal
     * (162.159.192.1), so IPv4 resolution is preferred.
     */
    @Override
    public Boolean isIpv4ResolutionPreferred() {
        return Boolean.TRUE;
    }

    /** The Umbra WARP tunnel is not treated as a metered transport. */
    @Override
    public Boolean isMetered() {
        return Boolean.FALSE;
    }

    /** Last state reported by the backend; defaults to {@link State#DOWN}. */
    public State getLastState() {
        return lastState;
    }

    /** True iff the last reported state is {@link State#UP}. */
    public boolean isUp() {
        return lastState == State.UP;
    }

    public void setListener(final StateListener listener) {
        this.listener = listener;
    }
}
'''


# --------------------------------------------------------------------------
# UmbraAwgConfigParseTest.java anchors
# --------------------------------------------------------------------------
IMPORT_OLD = '''import org.amnezia.awg.config.BadConfigException;
import org.amnezia.awg.config.Config;
import org.amnezia.awg.config.Peer;
import org.amnezia.awg.crypto.KeyPair;
'''

IMPORT_NEW = '''import org.amnezia.awg.backend.Tunnel;
import org.amnezia.awg.config.BadConfigException;
import org.amnezia.awg.config.Config;
import org.amnezia.awg.config.InetNetwork;
import org.amnezia.awg.config.Peer;
import org.amnezia.awg.crypto.KeyPair;
'''

TEST_TAIL_OLD = '''    }
}
'''

NEW_TEST_METHODS = '''    // --- patch 122 (Phase E, slice E.1a): Tunnel impl + parsed split-tunnel assertions ---

    @Test
    public void warpTunnel_nameIsValidAndTracksState() {
        // Name must satisfy the AmneziaWG Tunnel contract (<=15 chars, NAME_PATTERN).
        final String name = UmbraWarpTunnel.TUNNEL_NAME;
        assertTrue("tunnel name must be <= 15 chars", name.length() <= 15);
        assertTrue("tunnel name must satisfy Tunnel.NAME_PATTERN",
                !Tunnel.isNameInvalid(name));

        final UmbraWarpTunnel tunnel = new UmbraWarpTunnel();
        assertEquals("getName() must return the Umbra WARP tunnel name",
                name, tunnel.getName());

        // Fork Tunnel ABI: IPv4 resolution preferred (endpoint is an IPv4 literal),
        // tunnel is not metered.
        assertTrue("prefers IPv4 resolution (WARP endpoint is IPv4)",
                tunnel.isIpv4ResolutionPreferred());
        assertTrue("tunnel is not metered", !tunnel.isMetered());

        // Backend reports state via onStateChange(); we track it. Default is DOWN.
        assertEquals("state defaults to DOWN before any change",
                Tunnel.State.DOWN, tunnel.getLastState());
        assertTrue("isUp() false before UP", !tunnel.isUp());

        final Tunnel.State[] heard = new Tunnel.State[1];
        tunnel.setListener(newState -> heard[0] = newState);

        tunnel.onStateChange(Tunnel.State.UP);
        assertEquals("state tracks UP", Tunnel.State.UP, tunnel.getLastState());
        assertTrue("isUp() true after UP", tunnel.isUp());
        assertEquals("listener notified of UP", Tunnel.State.UP, heard[0]);

        tunnel.onStateChange(Tunnel.State.DOWN);
        assertEquals("state tracks DOWN", Tunnel.State.DOWN, tunnel.getLastState());
        assertTrue("isUp() false after DOWN", !tunnel.isUp());
        assertEquals("listener notified of DOWN", Tunnel.State.DOWN, heard[0]);
    }

    @Test
    public void warpFallbackConf_includesOnlyUmbraAppAndExcludesEndpointFromRoutes() throws Exception {
        final String priv = new KeyPair().getPrivateKey().toBase64();
        final Config cfg = parse(UmbraWarpFallback.buildFallbackConf(priv));

        // Only the Umbra app is tunneled (app-level split tunnel); no excludes.
        assertTrue("only one.umbra.app is included",
                cfg.getInterface().getIncludedApplications().contains("one.umbra.app"));
        assertEquals("exactly one included application", 1,
                cfg.getInterface().getIncludedApplications().size());
        assertTrue("no excluded applications set",
                cfg.getInterface().getExcludedApplications().isEmpty());

        // The WARP endpoint exists as the peer endpoint...
        final Peer peer = cfg.getPeers().get(0);
        assertTrue("endpoint must be present", peer.getEndpoint().isPresent());
        assertTrue("endpoint must be the WARP endpoint",
                peer.getEndpoint().get().toString().contains("162.159.192.1"));

        // ...but the endpoint must NEVER appear in the routed AllowedIPs, and no
        // full route (mask 0) may be present -- otherwise the transport loops.
        assertTrue("AllowedIPs must be non-empty (split tunnel)",
                !peer.getAllowedIps().isEmpty());
        for (final InetNetwork route : peer.getAllowedIps()) {
            assertTrue("WARP endpoint must not be routed into the tunnel: " + route,
                    !route.getAddress().getHostAddress().startsWith("162.159.192."));
            assertTrue("must never full-route (mask 0): " + route,
                    route.getMask() != 0);
        }
    }
'''

TEST_TAIL_NEW = '''    }

''' + NEW_TEST_METHODS + '''}
'''


def patch_tunnel(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp", "UmbraWarpTunnel.java")
    write_if_changed(path, TUNNEL_JAVA, "UmbraWarpTunnel.java")


def patch_test(src):
    path = os.path.join(src, "TMessagesProj", "src", "androidTest", "java", "org",
                        "telegram", "umbra", "warp", "UmbraAwgConfigParseTest.java")
    if not os.path.isfile(path):
        die("missing test file: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "import org.amnezia.awg.backend.Tunnel;" not in t:
        t = replace_exact(t, IMPORT_OLD, IMPORT_NEW, 1, "Tunnel+InetNetwork imports", box)
    else:
        box.append("Tunnel+InetNetwork imports [present]")
    if "warpTunnel_nameIsValidAndTracksState" not in t:
        t = replace_exact(t, TEST_TAIL_OLD, TEST_TAIL_NEW, 1, "2 Phase E.1a @Test", box)
    else:
        box.append("Phase E.1a @Test [present]")
    if len(box) != EXPECTED_TEST_EDITS:
        die("test edits expected " + str(EXPECTED_TEST_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraAwgConfigParseTest.java")
    print("[patch122] test edits: " + ", ".join(box))


def patch_gradle(src):
    path = os.path.join(src, "TMessagesProj", "build.gradle")
    if not os.path.isfile(path):
        die("missing build.gradle: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    old = "def verCode = 1277"
    new = "def verCode = 1278"
    if new in t and old not in t:
        box.append("verCode [already 1278]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1277->1278", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        die("usage: 122_warp_tunnel.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    print("[patch122] Phase E.1a: UmbraWarpTunnel (Tunnel impl) + parsed split-tunnel assertions")
    patch_tunnel(src)
    patch_test(src)
    patch_gradle(src)
    print("[patch122] done: UmbraWarpTunnel + 2 tests (21->23) + verCode 1278")


if __name__ == "__main__":
    main()
