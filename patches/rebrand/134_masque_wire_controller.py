#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
134_masque_wire_controller.py  Phase E  slice E.6d-2  select MASQUE backend + own the VpnService lifecycle

WHAT
  EDIT   UmbraMasqueBackend.java     + static confSupplierForDevice(Context): a
                                     UmbraWarpEngine.ConfSupplier yielding the usque
                                     config.json (cached, else fresh headless WARP
                                     registration) so the engine isUsableConf gate passes.
  EDIT   UmbraWarpController.java     applyAsync (a) starts the app-owned
                                     UmbraMasqueVpnService and waits (bounded) for its
                                     instance before bring-up, and (b) reconciles with the
                                     MASQUE conf supplier + MASQUE backend, not the AWG pair.
  EDIT   TMessagesProj/build.gradle  verCode 1289 -> 1290.

  Registration in patches/rebrand/apply_all.sh is a separate out-of-band edit
  (124/132/133 precedent).

WHY
  Patch 132 shipped UmbraMasqueBackend COMPILE-ONLY; patch 133 (E.6d-1) lifted the
  usability gate onto BackendPort.isUsableConf so the engine is transport-agnostic. Two
  gaps from patch 132 remained: #1 backend selection (the controller still used the AWG
  backend + WireGuard .conf supplier, so MASQUE was never chosen) and #3 VpnService
  lifecycle (usque/Mobile.start needs the caller to own the VpnService; bringUp throws
  "MASQUE VpnService is not running" when getInstance() is null). This slice closes both.

SAFETY INVARIANTS (preserved, not weakened)
  * Consent unchanged: applyEnabled/syncOnResume still gate UP behind VpnService.prepare()
    == null (patch 127). The service starts only on the enabled path, off the main thread.
  * Fail-closed: if the service instance does not publish within the bounded wait, bring-up
    is skipped and logged -- never a half-open tunnel, never a crash.
  * The MASQUE conf supplier reuses the exact pref key + acceptance predicate of
    resolveConfigJson, so the gate and the live bring-up path agree.
  * Forward-only (HR6), idempotent, hard-asserted edit counts (HR9).

BYTE-CONFIRMED ANCHORS (sha256 of read source on 2026-07-30, post-133 tree)
  UmbraMasqueBackend.java     7a1b9aab0b5970ac...
  UmbraWarpController.java    61bb5b4bc4cc196b...
  TMessagesProj/build.gradle  def verCode = 1289

Usage: python3 134_masque_wire_controller.py <nagramx-src-root>
"""
import io
import os
import sys

EXPECTED_BACKEND_EDITS = 1
EXPECTED_CONTROLLER_EDITS = 1
EXPECTED_GRADLE_EDITS = 1


def die(msg):
    raise SystemExit("[patch134] FATAL: " + msg)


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
                print("[patch134] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch134] wrote " + label)


def warp_dir(src):
    return os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp")


BACKEND_OLD = """    /** A BackendPort backed by the live usque MASQUE engine. */
    public static UmbraMasqueBackend forDevice(final Context ctx) {
        return new UmbraMasqueBackend(ctx != null ? ctx.getApplicationContext() : null);
    }
"""

BACKEND_NEW = """    /** A BackendPort backed by the live usque MASQUE engine. */
    public static UmbraMasqueBackend forDevice(final Context ctx) {
        return new UmbraMasqueBackend(ctx != null ? ctx.getApplicationContext() : null);
    }

    /**
     * A {@link UmbraWarpEngine.ConfSupplier} yielding the usque config.json for the
     * engine's usability gate: the cached config if present, else a freshly registered
     * WARP account (acceptTos=true -- the user has already consented in-app). Reuses the
     * same pref key + predicate as {@link #resolveConfigJson(String)}. Runs off the main
     * thread. Wired into UmbraWarpController in patch 134 (Phase E.6d-2).
     */
    public static UmbraWarpEngine.ConfSupplier confSupplierForDevice(final Context ctx) {
        return () -> {
            final SharedPreferences prefs = MessagesController.getGlobalNotificationsSettings();
            final String cached = prefs.getString(PREF_KEY_MASQUE_CONFIG, null);
            if (cached != null && cached.trim().startsWith("{")) {
                return cached;
            }
            final String fresh = Mobile.register("", "", "", true);
            if (fresh != null && fresh.trim().startsWith("{")) {
                prefs.edit().putString(PREF_KEY_MASQUE_CONFIG, fresh).apply();
            }
            return fresh;
        };
    }
"""


def patch_backend(src):
    path = os.path.join(warp_dir(src), "UmbraMasqueBackend.java")
    if not os.path.isfile(path):
        die("missing UmbraMasqueBackend.java: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "confSupplierForDevice" not in t:
        t = replace_exact(t, BACKEND_OLD, BACKEND_NEW, 1,
                          "UmbraMasqueBackend.confSupplierForDevice", box)
    else:
        box.append("UmbraMasqueBackend.confSupplierForDevice [present]")
    if len(box) != EXPECTED_BACKEND_EDITS:
        die("backend edits expected " + str(EXPECTED_BACKEND_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraMasqueBackend.java")
    print("[patch134] backend edits: " + ", ".join(box))


CONTROLLER_OLD = """    private static void applyAsync(final Context app, final boolean enabled) {
        Utilities.globalQueue.postRunnable(() -> {
            try {
                final UmbraWarpEngine.Decision decision = UmbraWarpEngine.reconcile(
                        enabled,
                        TUNNEL,
                        UmbraWarpConfSuppliers.forDevice(app),
                        UmbraWarpBackends.forDevice(app));
                FileLog.d(TAG + " reconcile(enabled=" + enabled + ") -> " + decision);
            } catch (final Throwable t) {
                FileLog.e(t);
            }
        });
    }
"""

CONTROLLER_NEW = """    private static void applyAsync(final Context app, final boolean enabled) {
        Utilities.globalQueue.postRunnable(() -> {
            try {
                if (enabled && !startMasqueServiceAndAwait(app)) {
                    FileLog.d(TAG + " MASQUE VpnService did not start; skipping bring-up");
                    return;
                }
                final UmbraWarpEngine.Decision decision = UmbraWarpEngine.reconcile(
                        enabled,
                        TUNNEL,
                        UmbraMasqueBackend.confSupplierForDevice(app),
                        UmbraMasqueBackend.forDevice(app));
                FileLog.d(TAG + " reconcile(enabled=" + enabled + ") -> " + decision);
            } catch (final Throwable t) {
                FileLog.e(t);
            }
        });
    }

    /**
     * Start the app-owned {@link UmbraMasqueVpnService} and wait (bounded, off the main
     * thread) for its instance to publish, so the MASQUE backend can call
     * {@link UmbraMasqueVpnService#establish} during bring-up. Consent is already present
     * (the caller guarantees it). Returns true once the service is running. Added in
     * patch 134 (Phase E.6d-2): selects MASQUE and owns the usque VpnService lifecycle
     * (gaps #1 and #3 from patch 132). foregroundServiceType is a later slice (E.6d-3).
     */
    private static boolean startMasqueServiceAndAwait(final Context app) {
        if (app == null) {
            return false;
        }
        try {
            app.startService(new Intent(app, UmbraMasqueVpnService.class)
                    .setAction(UmbraMasqueVpnService.ACTION_START));
        } catch (final Throwable t) {
            FileLog.e(t);
            return false;
        }
        for (int i = 0; i < 40 && UmbraMasqueVpnService.getInstance() == null; i++) {
            try {
                Thread.sleep(25L);
            } catch (final InterruptedException ie) {
                Thread.currentThread().interrupt();
                return false;
            }
        }
        return UmbraMasqueVpnService.getInstance() != null;
    }
"""


def patch_controller(src):
    path = os.path.join(warp_dir(src), "UmbraWarpController.java")
    if not os.path.isfile(path):
        die("missing UmbraWarpController.java: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "startMasqueServiceAndAwait" not in t:
        t = replace_exact(t, CONTROLLER_OLD, CONTROLLER_NEW, 1,
                          "UmbraWarpController MASQUE wiring", box)
    else:
        box.append("UmbraWarpController MASQUE wiring [present]")
    if len(box) != EXPECTED_CONTROLLER_EDITS:
        die("controller edits expected " + str(EXPECTED_CONTROLLER_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraWarpController.java")
    print("[patch134] controller edits: " + ", ".join(box))


def patch_gradle(src):
    path = os.path.join(src, "TMessagesProj", "build.gradle")
    if not os.path.isfile(path):
        die("missing build.gradle: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    old = "def verCode = 1289"
    new = "def verCode = 1290"
    if new in t and old not in t:
        box.append("verCode [already 1290]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1289->1290", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")
    print("[patch134] gradle edits: " + ", ".join(box))


def main():
    if len(sys.argv) < 2:
        die("usage: 134_masque_wire_controller.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    print("[patch134] Phase E.6d-2: select MASQUE backend + own the VpnService lifecycle")
    patch_backend(src)
    patch_controller(src)
    patch_gradle(src)
    print("[patch134] done: MASQUE selected + VpnService lifecycle + verCode 1290")


if __name__ == "__main__":
    main()
