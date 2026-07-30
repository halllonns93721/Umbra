#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
133_warp_engine_seam.py  Phase E  slice E.6d-1  BackendPort.isUsableConf seam (transport-agnostic engine)

WHAT
  EDIT   UmbraWarpEngine.java          BackendPort gains a default isUsableConf(conf) that
                                       delegates to the existing static AWG-semantics helper;
                                       reconcile() now asks backend.isUsableConf(conf) instead
                                       of the static, so the usability gate becomes
                                       transport-specific. The static stays (AWG default +
                                       3 test call-sites).
  EDIT   UmbraMasqueBackend.java       @Override isUsableConf(conf) -> usque config.json
                                       shape (conf != null && conf.trim().startsWith("{")).
  EDIT   UmbraAwgConfigParseTest.java  +1 hermetic @Test: a stub BackendPort whose isUsableConf
                                       override returns false even for a valid AWG .conf; assert
                                       reconcile() stays IDLE -- proves the seam is actually
                                       consulted, not the static. (29 -> 30)
  EDIT   TMessagesProj/build.gradle    verCode 1288 -> 1289.

  Registration in patches/rebrand/apply_all.sh is performed as a separate out-of-band
  edit, matching the patch 124/132 precedent (those patches also keep apply_all.sh
  registration out of the .py body).

WHY
  Patch 132 (E.6c-2) shipped UmbraMasqueBackend as COMPILE-ONLY: it implements
  UmbraWarpEngine.BackendPort but is never selected, because the engine gates bring-up
  behind the static isUsableConf(), which requires a WireGuard [Interface]/[Peer] .conf,
  whereas MASQUE is configured by a usque config.json. This slice closes architectural
  gap #2 from patch 132's header: lift the usability check onto the BackendPort seam so
  each transport decides what a usable conf looks like. The engine becomes
  transport-agnostic; E.6d-2 (separate patch) will then swap UmbraWarpBackends.forDevice
  -> UmbraMasqueBackend.forDevice in UmbraWarpController and start UmbraMasqueVpnService.

SAFETY INVARIANTS (preserved, not weakened)
  * WireGuard default unchanged: the BackendPort.isUsableConf default body is byte-identical
    to the existing static isUsableConf -- the AWG path behaves exactly as before.
  * 29 existing tests untouched: the static isUsableConf(String) stays callable (3 test
    sites in UmbraAwgConfigParseTest.java); BackendPort stays a functional interface
    (the new method is `default`, so the 3 lambda impls -- 2 in tests, 1 in
    UmbraWarpBackends.forDevice -- keep compiling); reconcile() signature is unchanged.
  * +1 hermetic test proves the seam is live: a stub backend whose isUsableConf returns
    false (even for a valid AWG .conf) keeps reconcile() IDLE -- if the engine fell back
    to the static, this test would ENGAGE instead of staying IDLE.
  * Forward-only (HR6), idempotent, hard-asserted edit counts (HR9).

ABI NOTE
  BackendPort (patch 124) is a functional interface with one abstract method, setState.
  Adding isUsableConf as a `default` method keeps it a functional interface -- lambdas
  stay valid. UmbraMasqueBackend (patch 132) already accepts JSON via
  resolveConfigJson(): `conf != null && conf.trim().startsWith("{")`; the override
  reuses exactly that predicate so the live bring-up path and the usability gate agree.

BYTE-CONFIRMED ANCHORS (sha256 of read source on 2026-07-30)
  UmbraWarpEngine.java          9ab127d5119e2b99...  (applied, patch 124)
  UmbraMasqueBackend.java       054f8a220f64f807...  (applied, patch 132)
  UmbraAwgConfigParseTest.java  44d4ba7778d1cc97...  (applied, 29 @Test)
  TMessagesProj/build.gradle    def verCode = 1288    (applied, patch 132)

Usage: python3 133_warp_engine_seam.py <nagramx-src-root>
"""
import io
import os
import sys

EXPECTED_ENGINE_EDITS = 2   # (a) BackendPort default isUsableConf  (b) reconcile call-site
EXPECTED_MASQUE_EDITS = 1   # @Override isUsableConf
EXPECTED_TEST_EDITS = 1     # +1 hermetic @Test (29 -> 30)
EXPECTED_GRADLE_EDITS = 1   # verCode 1288 -> 1289


def die(msg):
    raise SystemExit("[patch133] FATAL: " + msg)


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
                print("[patch133] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch133] wrote " + label)


def warp_dir(src):
    return os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp")


def test_dir(src):
    return os.path.join(src, "TMessagesProj", "src", "androidTest", "java", "org",
                        "telegram", "umbra", "warp")


# --------------------------------------------------------------------------
# EDIT 1: UmbraWarpEngine.java
#   (a) add default isUsableConf to BackendPort (delegates to static = AWG semantics)
#   (b) reconcile: isUsableConf(conf) -> backend.isUsableConf(conf)
# --------------------------------------------------------------------------
ENGINE_INTERFACE_OLD = (
    "    public interface BackendPort {\n"
    "        Tunnel.State setState(UmbraWarpTunnel tunnel, Tunnel.State desired, String conf)\n"
    "                throws Exception;\n"
    "    }"
)

ENGINE_INTERFACE_NEW = (
    "    public interface BackendPort {\n"
    "        Tunnel.State setState(UmbraWarpTunnel tunnel, Tunnel.State desired, String conf)\n"
    "                throws Exception;\n"
    "\n"
    "        /**\n"
    "         * Whether this backend can drive the supplied conf. Default is the WireGuard\n"
    "         * .conf shape ([Interface]/[Peer]); the MASQUE backend overrides this for the\n"
    "         * usque config.json shape. Lifted onto the seam in patch 133 (Phase E.6d-1)\n"
    "         * so the engine is transport-agnostic.\n"
    "         */\n"
    "        default boolean isUsableConf(final String conf) {\n"
    "            return UmbraWarpEngine.isUsableConf(conf);\n"
    "        }\n"
    "    }"
)

ENGINE_RECONCILE_OLD = "        final boolean usable = isUsableConf(conf);"
ENGINE_RECONCILE_NEW = "        final boolean usable = backend.isUsableConf(conf);"


def patch_engine(src):
    path = os.path.join(warp_dir(src), "UmbraWarpEngine.java")
    if not os.path.isfile(path):
        die("missing UmbraWarpEngine.java: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "default boolean isUsableConf" not in t:
        t = replace_exact(t, ENGINE_INTERFACE_OLD, ENGINE_INTERFACE_NEW, 1,
                          "BackendPort.isUsableConf default", box)
    else:
        box.append("BackendPort.isUsableConf default [present]")
    if "backend.isUsableConf(conf)" not in t:
        t = replace_exact(t, ENGINE_RECONCILE_OLD, ENGINE_RECONCILE_NEW, 1,
                          "reconcile backend.isUsableConf call-site", box)
    else:
        box.append("reconcile backend.isUsableConf call-site [present]")
    if len(box) != EXPECTED_ENGINE_EDITS:
        die("engine edits expected " + str(EXPECTED_ENGINE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraWarpEngine.java")
    print("[patch133] engine edits: " + ", ".join(box))


# --------------------------------------------------------------------------
# EDIT 2: UmbraMasqueBackend.java -- @Override isUsableConf (usque JSON shape)
# --------------------------------------------------------------------------
MASQUE_FORDEVICE_OLD = (
    "    /** A BackendPort backed by the live usque MASQUE engine. */\n"
    "    public static UmbraMasqueBackend forDevice(final Context ctx) {\n"
    "        return new UmbraMasqueBackend(ctx != null ? ctx.getApplicationContext() : null);\n"
    "    }\n"
)

MASQUE_FORDEVICE_NEW = (
    "    /** A BackendPort backed by the live usque MASQUE engine. */\n"
    "    public static UmbraMasqueBackend forDevice(final Context ctx) {\n"
    "        return new UmbraMasqueBackend(ctx != null ? ctx.getApplicationContext() : null);\n"
    "    }\n"
    "\n"
    "    /**\n"
    "     * usque config.json shape: a non-blank JSON object. Mirrors the acceptance\n"
    "     * predicate in {@link #resolveConfigJson(String)} so the usability gate and the\n"
    "     * live bring-up path agree exactly. Lifted onto the seam in patch 133 (E.6d-1).\n"
    "     */\n"
    "    @Override\n"
    "    public boolean isUsableConf(final String conf) {\n"
    "        return conf != null && conf.trim().startsWith(\"{\");\n"
    "    }\n"
)


def patch_masque(src):
    path = os.path.join(warp_dir(src), "UmbraMasqueBackend.java")
    if not os.path.isfile(path):
        die("missing UmbraMasqueBackend.java: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "@Override\n    public boolean isUsableConf" not in t:
        t = replace_exact(t, MASQUE_FORDEVICE_OLD, MASQUE_FORDEVICE_NEW, 1,
                          "UmbraMasqueBackend.isUsableConf override", box)
    else:
        box.append("UmbraMasqueBackend.isUsableConf override [present]")
    if len(box) != EXPECTED_MASQUE_EDITS:
        die("masque edits expected " + str(EXPECTED_MASQUE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraMasqueBackend.java")
    print("[patch133] masque edits: " + ", ".join(box))


# --------------------------------------------------------------------------
# EDIT 3: UmbraAwgConfigParseTest.java -- +1 hermetic @Test (29 -> 30)
# --------------------------------------------------------------------------
TEST_NEW_METHOD = (
    "    // --- patch 133 (Phase E, slice E.6d-1): BackendPort.isUsableConf seam ---\n"
    "\n"
    "    @Test\n"
    "    public void warpEngine_consultsBackendIsUsableConfSeamNotStatic() throws Exception {\n"
    "        // The engine must ask backend.isUsableConf(conf), not the static helper, so a\n"
    "        // backend whose override returns false keeps reconcile() IDLE even when the\n"
    "        // conf is a perfectly valid AWG .conf. If the engine fell back to the static,\n"
    "        // this test would ENGAGE instead of staying IDLE.\n"
    "        final String priv = new KeyPair().getPrivateKey().toBase64();\n"
    "        final String conf = UmbraWarpFallback.buildFallbackConf(priv);\n"
    "        assertTrue(\"precondition: a real fallback conf is usable by the static gate\",\n"
    "                UmbraWarpEngine.isUsableConf(conf));\n"
    "\n"
    "        final UmbraWarpTunnel tunnel = new UmbraWarpTunnel();\n"
    "        final int[] calls = new int[1];\n"
    "        final UmbraWarpEngine.BackendPort backend = new UmbraWarpEngine.BackendPort() {\n"
    "            @Override\n"
    "            public Tunnel.State setState(final UmbraWarpTunnel t, final Tunnel.State desired,\n"
    "                    final String c) {\n"
    "                calls[0]++;\n"
    "                return desired;\n"
    "            }\n"
    "            @Override\n"
    "            public boolean isUsableConf(final String c) {\n"
    "                return false;  // MASQUE-style: rejects the AWG .conf shape\n"
    "            }\n"
    "        };\n"
    "\n"
    "        final UmbraWarpEngine.Decision d =\n"
    "                UmbraWarpEngine.reconcile(Boolean.TRUE, tunnel, () -> conf, backend);\n"
    "        assertEquals(\"backend said conf is unusable -> engine must stay IDLE\",\n"
    "                UmbraWarpEngine.Outcome.IDLE, d.outcome);\n"
    "        assertEquals(\"backend never asked to setState when its own gate rejected the conf\",\n"
    "                0, calls[0]);\n"
    "        assertTrue(\"tunnel stays down\", !tunnel.isUp());\n"
    "    }\n"
    "\n"
)

# Anchor: insert immediately BEFORE the patch-129 bootstrap test region. The
# warpBootstrap_buildsRegisteredColdStartConf method name is unique (1 occ).
TEST_ANCHOR_OLD = (
    "    @Test\n"
    "    public void warpBootstrap_buildsRegisteredColdStartConf() {\n"
)

TEST_ANCHOR_NEW = TEST_NEW_METHOD + TEST_ANCHOR_OLD


def patch_test(src):
    path = os.path.join(test_dir(src), "UmbraAwgConfigParseTest.java")
    if not os.path.isfile(path):
        die("missing test file: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "warpEngine_consultsBackendIsUsableConfSeamNotStatic" not in t:
        t = replace_exact(t, TEST_ANCHOR_OLD, TEST_ANCHOR_NEW, 1,
                          "Phase E.6d-1 @Test (seam is consulted)", box)
    else:
        box.append("Phase E.6d-1 @Test [present]")
    if len(box) != EXPECTED_TEST_EDITS:
        die("test edits expected " + str(EXPECTED_TEST_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraAwgConfigParseTest.java")
    print("[patch133] test edits: " + ", ".join(box))


# --------------------------------------------------------------------------
# EDIT 4: build.gradle -- verCode 1288 -> 1289
# --------------------------------------------------------------------------
def patch_gradle(src):
    path = os.path.join(src, "TMessagesProj", "build.gradle")
    if not os.path.isfile(path):
        die("missing build.gradle: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    old = "def verCode = 1288"
    new = "def verCode = 1289"
    if new in t and old not in t:
        box.append("verCode [already 1289]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1288->1289", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")
    print("[patch133] gradle edits: " + ", ".join(box))


def main():
    if len(sys.argv) < 2:
        die("usage: 133_warp_engine_seam.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    print("[patch133] Phase E.6d-1: BackendPort.isUsableConf seam (transport-agnostic engine)")
    patch_engine(src)
    patch_masque(src)
    patch_test(src)
    patch_gradle(src)
    print("[patch133] done: BackendPort.isUsableConf seam + 1 test (29->30) + verCode 1289")


if __name__ == "__main__":
    main()
