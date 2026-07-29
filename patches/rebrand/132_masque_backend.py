#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
132_masque_backend.py  Phase E  slice E.6c-2  UmbraMasqueBackend (live MASQUE BackendPort)

WHAT
  CREATE UmbraMasqueBackend.java     production UmbraWarpEngine.BackendPort for the
                                     MASQUE (usque / Connect-IP) transport. UP: resolve the
                                     usque config.json (register-if-needed) -> build a
                                     TunSpec -> UmbraMasqueVpnService.establish() -> adapt the
                                     socket protector -> mobile.Mobile.start(...). DOWN:
                                     mobile.Tunnel.stop() + stop the VpnService.
  EDIT   TMessagesProj/build.gradle  verCode 1287 -> 1288.

WHY
  Slice E.6b (patch 130) added the app-owned UmbraMasqueVpnService (TUN + protect seam) and
  slice E.6c-1 (patch 131) bundled umbramasque.aar as a flatDir dependency, so the gomobile
  `mobile` package (Mobile.start/register, Protector, Tunnel) is now on the compile classpath.
  This slice supplies the remaining piece: the BackendPort that turns the pure
  UmbraWarpEngine decision into a live usque MASQUE tunnel, mirroring the AWG
  UmbraWarpBackends.forDevice (patch 126) but driving usque instead of GoBackend.

  COMPILE-ONLY: this backend is NOT yet wired into UmbraWarpEngine.reconcile(). The engine
  gates bring-up behind isUsableConf(), which requires a WireGuard [Interface]/[Peer] .conf;
  the MASQUE transport is configured by a usque config.json instead (architectural gap #2).
  Selecting the MASQUE backend and teaching the engine the JSON config shape is slice E.6d.
  Here we only prove the backend compiles against the byte-confirmed ABIs below.

BYTE-CONFIRMED ABI (usque @ 6aa03fc; umbramasque-sources.jar; patches 124/130)
  * mobile.Mobile.start(long tunFd, String configJSON, String sni, boolean useIPv6,
                        long port, long mtu, boolean insecure, mobile.Protector p) -> mobile.Tunnel  (throws Exception)
  * mobile.Mobile.register(String model, String locale, String deviceName, boolean acceptTos) -> String  (throws Exception)
  * mobile.Protector { boolean protect(long fd); }   // gomobile maps Go int -> Java long
  * mobile.Tunnel { void stop(); }
  * usque config.json (config.Config): assigned interface addresses live in "ipv4"/"ipv6".
  * UmbraMasqueVpnService (130): static getInstance(); int establish(TunSpec); SocketProtector
      protector(); interface SocketProtector { boolean protect(int); }; String ACTION_STOP;
      TunSpec(List<String> addresses, List<String> dnsServers, List<String> routes,
              int mtu, String sessionName, String includedApp).
  * UmbraWarpEngine.BackendPort (124):
      org.amnezia.awg.backend.Tunnel.State setState(UmbraWarpTunnel, Tunnel.State desired, String conf) throws Exception

[UNVERIFIED] compiles on CI + establishes on device -- flip after CI + device-test.
Forward-only, idempotent, hard-asserted edit counts.

Usage: python3 132_masque_backend.py <nagramx-src-root>
"""
import io
import os
import sys

EXPECTED_GRADLE_EDITS = 1


def die(msg):
    raise SystemExit("[patch132] FATAL: " + msg)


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
                print("[patch132] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch132] wrote " + label)


def warp_dir(src):
    return os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp")


BACKEND_JAVA = r'''package org.telegram.umbra.warp;

import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;

import org.amnezia.awg.backend.Tunnel;
import org.json.JSONObject;

import org.telegram.messenger.FileLog;
import org.telegram.messenger.MessagesController;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import mobile.Mobile;
import mobile.Protector;

/**
 * UmbraMasqueBackend -- patch 132 (Phase E, slice E.6c-2): the live
 * {@link UmbraWarpEngine.BackendPort} for the MASQUE (usque / Connect-IP,
 * RFC 9484) transport.
 *
 * Mirrors the AmneziaWG {@link UmbraWarpBackends#forDevice(Context)} (patch 126)
 * but drives the usque engine instead of GoBackend:
 *
 *   UP   -> resolve the usque config.json (registering a fresh WARP account the
 *           first time), build the TUN through the app-owned
 *           {@link UmbraMasqueVpnService}, hand its fd plus a socket protector to
 *           {@link Mobile#start}, and keep the returned {@code mobile.Tunnel}.
 *   DOWN -> stop the usque tunnel and tear the VpnService down.
 *
 * COMPILE-ONLY: not yet wired into {@link UmbraWarpEngine#reconcile}. The engine
 * gates bring-up behind {@link UmbraWarpEngine#isUsableConf(String)}, which
 * expects a WireGuard [Interface]/[Peer] .conf, whereas MASQUE is configured by a
 * usque config.json. Selecting this backend and teaching the engine the JSON
 * shape is slice E.6d. VPN consent + starting the VpnService are driven by
 * {@link UmbraWarpController} before bring-up, exactly as for the AWG path.
 *
 * [UNVERIFIED] compiles on CI + establishes on device -- flip after CI + device-test.
 */
public final class UmbraMasqueBackend implements UmbraWarpEngine.BackendPort {

    private static final String TAG = "UmbraWarp/masque";

    /** Front the TLS handshake with a benign, high-reputation SNI. */
    private static final String FRONT_SNI = "www.cloudflare.com";
    private static final long PORT = 443L;
    private static final int MTU = 1280;

    /** Cloudflare resolvers pushed into the TUN so DNS also rides the tunnel. */
    private static final List<String> DNS_SERVERS =
            Arrays.asList("1.1.1.1", "2606:4700:4700::1111");
    /** Full-device capture; split-tunnel routing is a later refinement. */
    private static final List<String> ROUTES =
            Arrays.asList("0.0.0.0/0", "::/0");

    /** Persisted usque config.json so re-registration is paid at most once. */
    private static final String PREF_KEY_MASQUE_CONFIG = "umbra_masque_config_json";

    private final Context app;
    private volatile mobile.Tunnel active;

    private UmbraMasqueBackend(final Context app) {
        this.app = app;
    }

    /** A BackendPort backed by the live usque MASQUE engine. */
    public static UmbraMasqueBackend forDevice(final Context ctx) {
        return new UmbraMasqueBackend(ctx != null ? ctx.getApplicationContext() : null);
    }

    @Override
    public Tunnel.State setState(final UmbraWarpTunnel tunnel, final Tunnel.State desired,
            final String conf) throws Exception {
        if (desired == Tunnel.State.UP) {
            return bringUp(conf);
        }
        return bringDown();
    }

    private Tunnel.State bringUp(final String conf) throws Exception {
        final String json = resolveConfigJson(conf);
        final JSONObject o = new JSONObject(json);
        final String ipv4 = o.optString("ipv4", "").trim();
        final String ipv6 = o.optString("ipv6", "").trim();

        final List<String> addresses = new ArrayList<>();
        if (!ipv4.isEmpty()) {
            addresses.add(ipv4.indexOf('/') >= 0 ? ipv4 : ipv4 + "/32");
        }
        if (!ipv6.isEmpty()) {
            addresses.add(ipv6.indexOf('/') >= 0 ? ipv6 : ipv6 + "/128");
        }
        if (addresses.isEmpty()) {
            throw new IllegalStateException("usque config has no assigned ipv4/ipv6 address");
        }
        final boolean useIPv6 = !ipv6.isEmpty();

        final UmbraMasqueVpnService.TunSpec spec = new UmbraMasqueVpnService.TunSpec(
                addresses, DNS_SERVERS, ROUTES, MTU, "Umbra MASQUE", null);

        final UmbraMasqueVpnService svc = UmbraMasqueVpnService.getInstance();
        if (svc == null) {
            // Consent + service start are owned by UmbraWarpController (wired in E.6d).
            throw new IllegalStateException("MASQUE VpnService is not running");
        }
        final int tunFd = svc.establish(spec);
        if (tunFd < 0) {
            throw new IllegalStateException("MASQUE VpnService.establish() failed");
        }

        final Protector protector = new ProtectorAdapter(svc.protector());
        final mobile.Tunnel started = Mobile.start(
                tunFd, json, FRONT_SNI, useIPv6, PORT, (long) MTU, false, protector);
        if (started == null) {
            throw new IllegalStateException("Mobile.start returned no tunnel");
        }
        active = started;
        FileLog.d(TAG + " MASQUE tunnel up (useIPv6=" + useIPv6 + ")");
        return Tunnel.State.UP;
    }

    private Tunnel.State bringDown() {
        final mobile.Tunnel t = active;
        active = null;
        if (t != null) {
            try {
                t.stop();
            } catch (final Throwable th) {
                FileLog.e(th);
            }
        }
        if (app != null) {
            try {
                app.startService(new Intent(app, UmbraMasqueVpnService.class)
                        .setAction(UmbraMasqueVpnService.ACTION_STOP));
            } catch (final Throwable th) {
                FileLog.e(th);
            }
        }
        return Tunnel.State.DOWN;
    }

    /**
     * Return a usable usque config.json. A non-blank JSON {@code conf} wins and is
     * cached; otherwise the cached config is reused; otherwise a fresh WARP account
     * is registered headlessly (acceptTos MUST be true -- the user has already
     * consented in-app).
     */
    private String resolveConfigJson(final String conf) throws Exception {
        if (conf != null && conf.trim().startsWith("{")) {
            persist(conf);
            return conf;
        }
        final SharedPreferences prefs = MessagesController.getGlobalNotificationsSettings();
        final String cached = prefs.getString(PREF_KEY_MASQUE_CONFIG, null);
        if (cached != null && cached.trim().startsWith("{")) {
            return cached;
        }
        final String fresh = Mobile.register("", "", "", true);
        persist(fresh);
        return fresh;
    }

    private void persist(final String json) {
        try {
            MessagesController.getGlobalNotificationsSettings()
                    .edit().putString(PREF_KEY_MASQUE_CONFIG, json).apply();
        } catch (final Throwable th) {
            FileLog.e(th);
        }
    }

    /** Adapts the VpnService protect(int) seam to the gomobile Protector (long fd). */
    private static final class ProtectorAdapter implements Protector {
        private final UmbraMasqueVpnService.SocketProtector inner;

        ProtectorAdapter(final UmbraMasqueVpnService.SocketProtector inner) {
            this.inner = inner;
        }

        @Override
        public boolean protect(final long fd) {
            return inner != null && inner.protect((int) fd);
        }
    }
}
'''


def patch_backend(src):
    write_if_changed(os.path.join(warp_dir(src), "UmbraMasqueBackend.java"),
                     BACKEND_JAVA, "UmbraMasqueBackend.java")


def patch_gradle(src):
    path = os.path.join(src, "TMessagesProj", "build.gradle")
    if not os.path.isfile(path):
        die("missing build.gradle: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    old = "def verCode = 1287"
    new = "def verCode = 1288"
    if new in t and old not in t:
        box.append("verCode [already 1288]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1287->1288", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        die("usage: 132_masque_backend.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    print("[patch132] Phase E.6c-2: UmbraMasqueBackend (live MASQUE BackendPort)")
    patch_backend(src)
    patch_gradle(src)
    print("[patch132] done: UmbraMasqueBackend + verCode 1288")


if __name__ == "__main__":
    main()
