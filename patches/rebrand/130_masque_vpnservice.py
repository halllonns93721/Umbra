#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
130_masque_vpnservice.py  Phase E  slice E.6b  UmbraMasqueVpnService (app-owned VpnService)

WHAT
  CREATE UmbraMasqueVpnService.java   (extends android.net.VpnService; builds the
                                       TUN via Builder, exposes the raw tun fd for
                                       Mobile.start(), and a protect(fd) seam)
  EDIT   TMessagesProj/src/main/AndroidManifest.xml
                                      (+1 <service> for the MASQUE VpnService:
                                       BIND_VPN_SERVICE + android.net.VpnService filter)
  EDIT   TMessagesProj/build.gradle   (verCode 1285 -> 1286)

WHY
  usque's Mobile.start(tunFd, configJson, sni, ..., Protector) requires the CALLER
  to own the VpnService: build the TUN, hand over its fd, and supply a socket
  protector. The AmneziaWG GoBackend hides its own VpnService inside the AAR and
  cannot supply an external fd (architectural gap #1, see Go-deliverable RECON).
  This slice adds the app-owned VpnService that closes that gap. It is
  self-contained: it does NOT depend on the umbramasque .aar (added as a flatDir
  dependency in slice E.6c), so it compiles and ships as an independent,
  revertible unit. The MASQUE backend (E.6c) and reconcile wiring (E.6d) consume it.

  VPN consent (VpnService.prepare) is driven by UmbraWarpController before the
  service is started, exactly as for the AWG path.

[UNVERIFIED] compiles + establishes on device -- flip after CI + device-test.
Forward-only, idempotent, hard-asserted edit counts.

Usage: python3 130_masque_vpnservice.py <nagramx-src-root>
"""
import io
import os
import sys

EXPECTED_MANIFEST_EDITS = 1
EXPECTED_GRADLE_EDITS = 1


def die(msg):
    raise SystemExit("[patch130] FATAL: " + msg)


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
                print("[patch130] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch130] wrote " + label)


SERVICE_JAVA = r'''package org.telegram.umbra.warp;

import android.content.Intent;
import android.net.VpnService;
import android.os.ParcelFileDescriptor;
import android.util.Log;

import java.util.List;

/**
 * UmbraMasqueVpnService -- patch 130 (Phase E, slice E.6b). The app-owned
 * {@link VpnService} for the MASQUE (usque / Connect-IP) transport.
 *
 * Unlike the AmneziaWG GoBackend -- which hides its own VpnService inside the
 * AAR and calls {@link VpnService#protect(int)} itself -- the usque engine
 * (Mobile.start) requires the CALLER to own the VpnService, build the TUN, hand
 * over its fd, and supply a socket protector. This class provides that seam:
 *
 *   1. build the TUN interface from a {@link TunSpec} (addresses/routes/MTU/DNS),
 *   2. expose the raw TUN fd via {@link #establish(TunSpec)} (for Mobile.start),
 *   3. expose protect(fd) via {@link SocketProtector} (adapted to the gomobile
 *      Protector in slice E.6c).
 *
 * Self-contained: it does NOT depend on the umbramasque .aar (added as a flatDir
 * dependency in E.6c), so it compiles and ships as an independent, revertible
 * unit. VPN consent (VpnService.prepare) is driven by UmbraWarpController before
 * this service is started, exactly as for the AWG path.
 *
 * [UNVERIFIED] compiles + establishes on device -- flip after CI + device-test.
 */
public final class UmbraMasqueVpnService extends VpnService {

    public static final String TAG = "UmbraMasqueVpn";

    public static final String ACTION_START = "org.telegram.umbra.warp.MASQUE_START";
    public static final String ACTION_STOP = "org.telegram.umbra.warp.MASQUE_STOP";

    /**
     * Socket protector seam. Implemented by this service via protect(fd). The
     * E.6c backend adapts this to the gomobile mobile.Protector interface.
     */
    public interface SocketProtector {
        boolean protect(int socketFd);
    }

    /** Immutable description of the TUN interface to establish. */
    public static final class TunSpec {
        public final List<String> addresses;  // e.g. ["172.16.0.2/32", "...::/128"]
        public final List<String> dnsServers; // e.g. ["1.1.1.1", "2606:4700:4700::1111"]
        public final List<String> routes;     // CIDRs routed INTO the tunnel (split-tunnel safe)
        public final int mtu;
        public final String sessionName;
        public final String includedApp;      // app-level split tunnel; null => whole device

        public TunSpec(final List<String> addresses, final List<String> dnsServers,
                       final List<String> routes, final int mtu, final String sessionName,
                       final String includedApp) {
            this.addresses = addresses;
            this.dnsServers = dnsServers;
            this.routes = routes;
            this.mtu = mtu;
            this.sessionName = sessionName;
            this.includedApp = includedApp;
        }
    }

    private static volatile UmbraMasqueVpnService instance;
    private ParcelFileDescriptor tun;

    /** Running service instance (null when not started). Used by the backend. */
    public static UmbraMasqueVpnService getInstance() {
        return instance;
    }

    @Override
    public void onCreate() {
        super.onCreate();
        instance = this;
    }

    @Override
    public int onStartCommand(final Intent intent, final int flags, final int startId) {
        final String action = intent != null ? intent.getAction() : null;
        if (ACTION_STOP.equals(action)) {
            stopTun();
            stopSelf();
            return START_NOT_STICKY;
        }
        // START (or system re-delivery): the TUN is established explicitly via
        // establish(TunSpec) by the backend once the usque config is known.
        return START_STICKY;
    }

    /**
     * Build and establish the TUN interface. Returns the raw fd to pass to
     * Mobile.start(tunFd, ...), or -1 on failure. Must be called after VPN
     * consent has been granted and the service is running.
     */
    public synchronized int establish(final TunSpec spec) {
        stopTun();
        final Builder b = new Builder();
        b.setSession(spec.sessionName != null ? spec.sessionName : "Umbra MASQUE");
        b.setMtu(spec.mtu > 0 ? spec.mtu : 1280);

        if (spec.addresses == null || spec.addresses.isEmpty()) {
            Log.e(TAG, "establish: no interface addresses");
            return -1;
        }
        for (final String cidr : spec.addresses) {
            final String[] parts = splitCidr(cidr);
            b.addAddress(parts[0], Integer.parseInt(parts[1]));
        }
        if (spec.routes != null) {
            for (final String cidr : spec.routes) {
                final String[] parts = splitCidr(cidr);
                b.addRoute(parts[0], Integer.parseInt(parts[1]));
            }
        }
        if (spec.dnsServers != null) {
            for (final String dns : spec.dnsServers) {
                b.addDnsServer(dns);
            }
        }
        // App-level split tunnel: only the included app's traffic enters the tunnel.
        if (spec.includedApp != null) {
            try {
                b.addAllowedApplication(spec.includedApp);
            } catch (final Exception e) {
                Log.w(TAG, "addAllowedApplication failed for " + spec.includedApp, e);
            }
        }
        b.setBlocking(true);
        try {
            tun = b.establish();
        } catch (final Exception e) {
            Log.e(TAG, "establish failed", e);
            tun = null;
        }
        if (tun == null) {
            return -1;
        }
        return tun.getFd();
    }

    /** Returns a {@link SocketProtector} bound to this running service. */
    public SocketProtector protector() {
        return this::protect;
    }

    public synchronized void stopTun() {
        if (tun != null) {
            try {
                tun.close();
            } catch (final Exception e) {
                Log.w(TAG, "tun close failed", e);
            }
            tun = null;
        }
    }

    @Override
    public void onRevoke() {
        stopTun();
        stopSelf();
        super.onRevoke();
    }

    @Override
    public void onDestroy() {
        stopTun();
        if (instance == this) {
            instance = null;
        }
        super.onDestroy();
    }

    /**
     * Split "10.0.0.2/32" -> ["10.0.0.2", "32"]. With no prefix, defaults to /32
     * for IPv4-looking and /128 for IPv6-looking literals. Pure helper.
     */
    static String[] splitCidr(final String cidr) {
        final int slash = cidr.indexOf('/');
        if (slash >= 0) {
            return new String[]{cidr.substring(0, slash), cidr.substring(slash + 1)};
        }
        final String def = cidr.indexOf(':') >= 0 ? "128" : "32";
        return new String[]{cidr, def};
    }
}
'''


MANIFEST_ANCHOR = "    </application>"
MANIFEST_SERVICE = '''        <!-- Umbra MASQUE (usque / Connect-IP) transport VpnService (patch 130, Phase E.6b).
             App-owned VpnService: builds the TUN, hands its fd to Mobile.start(), and
             provides protect(fd). Consent is driven by UmbraWarpController. -->
        <service
            android:name="org.telegram.umbra.warp.UmbraMasqueVpnService"
            android:exported="false"
            android:permission="android.permission.BIND_VPN_SERVICE">
            <intent-filter>
                <action android:name="android.net.VpnService" />
            </intent-filter>
        </service>

'''


def patch_service(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp", "UmbraMasqueVpnService.java")
    write_if_changed(path, SERVICE_JAVA, "UmbraMasqueVpnService.java")


def patch_manifest(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "AndroidManifest.xml")
    if not os.path.isfile(path):
        die("missing manifest: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    if "org.telegram.umbra.warp.UmbraMasqueVpnService" in t:
        print("[patch130] AndroidManifest.xml MASQUE <service> already present (idempotent)")
        return
    # Indentation-agnostic anchor: a valid manifest has exactly one closing
    # </application> tag. Earlier rebrand patches reindent that line, so match the
    # bare tag and insert our <service> block on the line right before it,
    # preserving whatever whitespace/content surrounds the closing tag.
    close = "</application>"
    n = t.count(close)
    if n != 1:
        die("anchor '</application>' expected 1 occ, found " + str(n))
    idx = t.rindex(close)
    line_start = t.rfind("\n", 0, idx) + 1
    injected = t[:line_start] + MANIFEST_SERVICE + t[line_start:]
    if injected.count("org.telegram.umbra.warp.UmbraMasqueVpnService") != EXPECTED_MANIFEST_EDITS:
        die("post-insert: MASQUE service count != " + str(EXPECTED_MANIFEST_EDITS))
    if injected.count(close) != 1:
        die("post-insert: </application> count changed")
    write_if_changed(path, injected, "AndroidManifest.xml")


def patch_gradle(src):
    path = os.path.join(src, "TMessagesProj", "build.gradle")
    if not os.path.isfile(path):
        die("missing build.gradle: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    old = "def verCode = 1285"
    new = "def verCode = 1286"
    if new in t and old not in t:
        box.append("verCode [already 1286]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1285->1286", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        die("usage: 130_masque_vpnservice.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    print("[patch130] Phase E.6b: UmbraMasqueVpnService (app-owned VpnService)")
    patch_service(src)
    patch_manifest(src)
    patch_gradle(src)
    print("[patch130] done: UmbraMasqueVpnService + manifest <service> + verCode 1286")


if __name__ == "__main__":
    main()
