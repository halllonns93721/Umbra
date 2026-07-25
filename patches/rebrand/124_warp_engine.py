#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
124_warp_engine.py  Phase E  slice E.2  UmbraWarpEngine (provisioner -> policy -> tunnel)

WHAT
  CREATE UmbraWarpEngine.java             (single reconcile() entry point that ties
                                           UmbraWarpProvisioner (118) -> UmbraWarpPolicy
                                           (123) -> UmbraWarpTunnel (122) together via an
                                           injected BackendPort seam; pure / hermetic)
  EDIT   UmbraAwgConfigParseTest.java      (+2 hermetic @Test; 25 -> 27)
  EDIT   TMessagesProj/build.gradle        (verCode 1279 -> 1280)

WHY
  After slices E.1a (Tunnel impl) and E.1b (engagement policy) every WARP class
  exists but NOTHING calls them: the stack is complete and dead. This slice adds
  the missing caller -- the one place that decides, then acts.

  reconcile() is deliberately still hermetic: the real backend is hidden behind
  the BackendPort functional interface and the config behind ConfSupplier, so the
  whole decision+action path runs in connectedAndroidTest with a stub backend and
  NO VpnService / Context / VPN consent. That keeps the wiring logic under the CI
  device gate, where it is cheap to verify.

  Slice E.3 (separate patch) supplies the two real implementations only:
  BackendPort -> GoBackend.setState(tunnel, state, Config.parse(conf)),
  ConfSupplier -> UmbraWarpProvisioner.provision(ctx, ...), plus the VpnService
  manifest entry, the consent flow and the settings toggle row that reads
  UmbraWarpPolicy.PREF_KEY_ENGAGEMENT_ENABLED. Those need a human on the device
  (VPN consent cannot be automated in CI), so they are kept out of this slice.

SAFETY INVARIANTS ASSERTED BY THE NEW TESTS
  * unset toggle => default OFF: the backend is never touched (opt-in, HARD RULE:
    no silent VPN engagement);
  * no usable .conf => stay DOWN rather than bring up a broken tunnel;
  * provisioning failure => FAILED, never a silent engage;
  * a backend that refuses to come UP is never reported as ENGAGED;
  * reconcile() is idempotent: a second call while already UP is a no-op.

ABI NOTE
  Runtime dep is com.zaneschepke:amneziawg-android:2.3.7 (fork), whose
  Tunnel.State enum is {DOWN, UP} -- no TOGGLE. The engine only ever asks for UP
  or DOWN. The engine additionally guards the policy calls with an explicit
  current-state check, so it cannot double-engage or double-disengage even if the
  policy predicates are widened later.

Pure / hermetic (no networking, no Context) -> fully CI device-testable.
Forward-only, idempotent, hard-asserted edit counts.

Usage: python3 124_warp_engine.py <nagramx-src-root>
"""
import io
import os
import sys

EXPECTED_TEST_EDITS = 1
EXPECTED_GRADLE_EDITS = 1

REQUIRED_SIBLINGS = [
    "UmbraWarpTunnel.java",
    "UmbraWarpPolicy.java",
    "UmbraWarpProvisioner.java",
    "UmbraWarpFallback.java",
]


def die(msg):
    raise SystemExit("[patch124] FATAL: " + msg)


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
                print("[patch124] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch124] wrote " + label)


def warp_dir(src):
    return os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp")


def check_prereqs(src):
    d = warp_dir(src)
    for name in REQUIRED_SIBLINGS:
        p = os.path.join(d, name)
        if not os.path.isfile(p):
            die("missing prerequisite from an earlier slice: " + p)
    print("[patch124] prereqs present: " + ", ".join(REQUIRED_SIBLINGS))


# --------------------------------------------------------------------------
# UmbraWarpEngine.java (new file)
# --------------------------------------------------------------------------
ENGINE_JAVA = r'''package org.telegram.umbra.warp;

import org.amnezia.awg.backend.Tunnel;

/**
 * UmbraWarpEngine -- patch 124 (Phase E, slice E.2).
 *
 * The single place that turns "should WARP be on?" into "make it so". It ties the
 * earlier slices together: a config source (UmbraWarpProvisioner, patch 118), the
 * pure decision logic (UmbraWarpPolicy, patch 123) and the tunnel object the
 * backend drives (UmbraWarpTunnel, patch 122).
 *
 * Deliberately hermetic: the real AmneziaWG backend is injected through
 * {@link BackendPort} and the .conf through {@link ConfSupplier}. No Context, no
 * VpnService, no networking -- so the whole decide-then-act path is exercised in
 * connectedAndroidTest with a stub backend and no VPN consent dialog.
 *
 * Slice E.3 supplies the real implementations only: BackendPort delegating to
 * GoBackend.setState(tunnel, state, Config.parse(conf)), ConfSupplier delegating
 * to UmbraWarpProvisioner.provision(ctx, ...), plus the VpnService manifest entry,
 * the consent flow and the settings toggle backed by
 * {@link UmbraWarpPolicy#PREF_KEY_ENGAGEMENT_ENABLED}.
 *
 * Safety: engagement is strictly opt-in. An unset toggle means OFF, an unusable
 * config means stay DOWN, and any failure is reported as {@link Outcome#FAILED}
 * rather than silently treated as success.
 */
public final class UmbraWarpEngine {

    /**
     * Seam over the AmneziaWG backend. Implemented in slice E.3 by delegating to
     * GoBackend.setState(tunnel, state, Config.parse(conf)).
     *
     * @return the state actually reported by the backend; never null on success
     */
    public interface BackendPort {
        Tunnel.State setState(UmbraWarpTunnel tunnel, Tunnel.State desired, String conf)
                throws Exception;
    }

    /** Seam over config provisioning; may fail, may return null. */
    public interface ConfSupplier {
        String get() throws Exception;
    }

    /** What reconcile() actually did. */
    public enum Outcome { ENGAGED, DISENGAGED, IDLE, FAILED }

    /** Immutable report of a single reconcile() pass. */
    public static final class Decision {
        public final Outcome outcome;
        public final Tunnel.State state;
        public final String detail;

        Decision(final Outcome outcome, final Tunnel.State state, final String detail) {
            this.outcome = outcome;
            this.state = state;
            this.detail = detail;
        }

        @Override
        public String toString() {
            return "UmbraWarpEngine.Decision{" + outcome + ", " + state + ", " + detail + "}";
        }
    }

    private UmbraWarpEngine() {}

    /** Bridges a provisioner result (patch 118) into a {@link ConfSupplier}. */
    public static ConfSupplier confOf(final UmbraWarpProvisioner.Result result) {
        return () -> result == null ? null : result.conf;
    }

    /**
     * A .conf is usable only if it is non-blank and structurally complete. Bringing
     * a tunnel up on a half-built config would black-hole the app's traffic.
     */
    public static boolean isUsableConf(final String conf) {
        return conf != null
                && conf.trim().length() != 0
                && conf.contains("[Interface]")
                && conf.contains("[Peer]");
    }

    /**
     * Bring the tunnel in line with the user's engagement setting exactly once.
     * Safe to call repeatedly: when nothing needs to change the result is
     * {@link Outcome#IDLE} and the backend is never touched.
     *
     * @param engagementEnabled raw toggle value; null means "unset" -> default OFF
     * @param tunnel            the Umbra WARP tunnel object (required)
     * @param confSupplier      config source, only consulted when engagement is on
     * @param backend           backend seam (required)
     * @return what happened; never null
     */
    public static Decision reconcile(final Boolean engagementEnabled,
            final UmbraWarpTunnel tunnel,
            final ConfSupplier confSupplier,
            final BackendPort backend) {
        if (tunnel == null) {
            throw new IllegalArgumentException("tunnel required");
        }
        if (backend == null) {
            throw new IllegalArgumentException("backend required");
        }

        final boolean enabled = UmbraWarpPolicy.isEngagementEnabled(engagementEnabled);
        final Tunnel.State current = tunnel.getLastState();

        String conf = null;
        if (enabled) {
            if (confSupplier == null) {
                return new Decision(Outcome.IDLE, current, "no conf supplier");
            }
            try {
                conf = confSupplier.get();
            } catch (final Exception e) {
                return new Decision(Outcome.FAILED, current,
                        "conf supply failed: " + e);
            }
        }
        final boolean usable = isUsableConf(conf);

        // The explicit current-state guards keep the engine correct even if the
        // policy predicates are widened later: never double-engage, never
        // double-disengage.
        if (current != Tunnel.State.UP
                && UmbraWarpPolicy.shouldEngage(enabled, usable, current)) {
            return apply(tunnel, backend, Tunnel.State.UP, conf, Outcome.ENGAGED);
        }
        if (current == Tunnel.State.UP
                && UmbraWarpPolicy.shouldDisengage(enabled, current)) {
            return apply(tunnel, backend, Tunnel.State.DOWN, null, Outcome.DISENGAGED);
        }
        if (enabled && !usable && current != Tunnel.State.UP) {
            return new Decision(Outcome.IDLE, current, "no usable WARP config");
        }
        return new Decision(Outcome.IDLE, current, "already reconciled");
    }

    private static Decision apply(final UmbraWarpTunnel tunnel, final BackendPort backend,
            final Tunnel.State desired, final String conf, final Outcome success) {
        final Tunnel.State reported;
        try {
            reported = backend.setState(tunnel, desired, conf);
        } catch (final Exception e) {
            return new Decision(Outcome.FAILED, tunnel.getLastState(),
                    "backend setState(" + desired + ") failed: " + e);
        }
        if (reported == null) {
            return new Decision(Outcome.FAILED, tunnel.getLastState(),
                    "backend reported no state for " + desired);
        }
        tunnel.onStateChange(reported);
        if (reported != desired) {
            return new Decision(Outcome.FAILED, reported,
                    "backend refused " + desired + ", reported " + reported);
        }
        return new Decision(success, reported, "ok");
    }
}
'''


# --------------------------------------------------------------------------
# UmbraAwgConfigParseTest.java anchors
# --------------------------------------------------------------------------
TEST_TAIL_OLD = '''    }
}
'''

NEW_TEST_METHODS = r'''    // --- patch 124 (Phase E, slice E.2): UmbraWarpEngine reconcile ---

    @Test
    public void warpEngine_engagesOnceThenDisengagesOnToggleOff() throws Exception {
        final String priv = new KeyPair().getPrivateKey().toBase64();
        final String conf = UmbraWarpFallback.buildFallbackConf(priv);
        final UmbraWarpTunnel tunnel = new UmbraWarpTunnel();

        final int[] calls = new int[1];
        final String[] seenConf = new String[1];
        final Tunnel.State[] seenDesired = new Tunnel.State[1];
        final UmbraWarpEngine.BackendPort backend = (t, desired, c) -> {
            calls[0]++;
            seenConf[0] = c;
            seenDesired[0] = desired;
            return desired;
        };

        final UmbraWarpEngine.Decision first =
                UmbraWarpEngine.reconcile(Boolean.TRUE, tunnel, () -> conf, backend);
        assertEquals("enabled + usable conf must engage",
                UmbraWarpEngine.Outcome.ENGAGED, first.outcome);
        assertEquals("backend called exactly once", 1, calls[0]);
        assertEquals("backend asked to come UP", Tunnel.State.UP, seenDesired[0]);
        assertEquals("backend received the provisioned conf", conf, seenConf[0]);
        assertTrue("tunnel tracks UP after engaging", tunnel.isUp());

        // Idempotence: nothing left to do, so the backend must not be touched again.
        final UmbraWarpEngine.Decision second =
                UmbraWarpEngine.reconcile(Boolean.TRUE, tunnel, () -> conf, backend);
        assertEquals("second reconcile is a no-op",
                UmbraWarpEngine.Outcome.IDLE, second.outcome);
        assertEquals("backend must not be called again", 1, calls[0]);
        assertTrue("tunnel stays UP", tunnel.isUp());

        final UmbraWarpEngine.Decision off =
                UmbraWarpEngine.reconcile(Boolean.FALSE, tunnel, () -> conf, backend);
        assertEquals("toggle off must disengage",
                UmbraWarpEngine.Outcome.DISENGAGED, off.outcome);
        assertEquals("backend called again to go DOWN", 2, calls[0]);
        assertEquals("backend asked to go DOWN", Tunnel.State.DOWN, seenDesired[0]);
        assertTrue("tunnel is down after disengaging", !tunnel.isUp());
    }

    @Test
    public void warpEngine_neverEngagesWhenToggleUnsetOrConfUnusable() throws Exception {
        final UmbraWarpTunnel tunnel = new UmbraWarpTunnel();
        final int[] calls = new int[1];
        final UmbraWarpEngine.BackendPort backend = (t, desired, c) -> {
            calls[0]++;
            return desired;
        };
        final String priv = new KeyPair().getPrivateKey().toBase64();
        final String conf = UmbraWarpFallback.buildFallbackConf(priv);

        // Unset toggle => default OFF. WARP is strictly opt-in: never auto-engage.
        final UmbraWarpEngine.Decision unset =
                UmbraWarpEngine.reconcile(null, tunnel, () -> conf, backend);
        assertEquals("unset toggle defaults to OFF",
                UmbraWarpEngine.Outcome.IDLE, unset.outcome);
        assertEquals("backend untouched while disengaged", 0, calls[0]);
        assertTrue("tunnel stays down", !tunnel.isUp());

        // Enabled but no usable config: stay down rather than route into a broken tunnel.
        final UmbraWarpEngine.Decision blank =
                UmbraWarpEngine.reconcile(Boolean.TRUE, tunnel, () -> "   ", backend);
        assertEquals("blank conf must not engage",
                UmbraWarpEngine.Outcome.IDLE, blank.outcome);
        assertEquals("backend untouched with blank conf", 0, calls[0]);
        assertTrue("a blank conf is not usable", !UmbraWarpEngine.isUsableConf("   "));
        assertTrue("a real fallback conf is usable", UmbraWarpEngine.isUsableConf(conf));

        // Provisioning failure surfaces as FAILED, never as a silent engage.
        final UmbraWarpEngine.Decision boom =
                UmbraWarpEngine.reconcile(Boolean.TRUE, tunnel, () -> {
                    throw new IllegalStateException("simulated provisioning failure");
                }, backend);
        assertEquals("supplier failure must be FAILED",
                UmbraWarpEngine.Outcome.FAILED, boom.outcome);
        assertEquals("backend untouched on supplier failure", 0, calls[0]);
        assertTrue("tunnel stays down on failure", !tunnel.isUp());

        // A backend that refuses to come up must never be reported as engaged.
        final UmbraWarpEngine.Decision refused =
                UmbraWarpEngine.reconcile(Boolean.TRUE, tunnel, () -> conf,
                        (t, desired, c) -> Tunnel.State.DOWN);
        assertEquals("refused bring-up must be FAILED",
                UmbraWarpEngine.Outcome.FAILED, refused.outcome);
        assertTrue("tunnel stays down when the backend refuses", !tunnel.isUp());

        // confOf() bridges a provisioner result (patch 118) straight into the engine.
        final UmbraWarpProvisioner.Result provisioned = new UmbraWarpProvisioner.Result(
                conf, UmbraWarpProvisioner.Source.FALLBACK);
        final UmbraWarpEngine.Decision viaProvisioner = UmbraWarpEngine.reconcile(
                Boolean.TRUE, new UmbraWarpTunnel(),
                UmbraWarpEngine.confOf(provisioned), backend);
        assertEquals("a provisioner result feeds the engine",
                UmbraWarpEngine.Outcome.ENGAGED, viaProvisioner.outcome);
        assertEquals("backend engaged once via the provisioner", 1, calls[0]);
    }
'''

TEST_TAIL_NEW = '''    }

''' + NEW_TEST_METHODS + '''}
'''


def patch_engine(src):
    path = os.path.join(warp_dir(src), "UmbraWarpEngine.java")
    write_if_changed(path, ENGINE_JAVA, "UmbraWarpEngine.java")


def patch_test(src):
    path = os.path.join(src, "TMessagesProj", "src", "androidTest", "java", "org",
                        "telegram", "umbra", "warp", "UmbraAwgConfigParseTest.java")
    if not os.path.isfile(path):
        die("missing test file: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    # Tunnel + KeyPair imports already landed with patches 122 and earlier.
    if "import org.amnezia.awg.backend.Tunnel;" not in t:
        die("expected Tunnel import from patch 122 to be present")
    box = []
    if "warpEngine_engagesOnceThenDisengagesOnToggleOff" not in t:
        t = replace_exact(t, TEST_TAIL_OLD, TEST_TAIL_NEW, 1, "2 Phase E.2 @Test", box)
    else:
        box.append("Phase E.2 @Test [present]")
    if len(box) != EXPECTED_TEST_EDITS:
        die("test edits expected " + str(EXPECTED_TEST_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraAwgConfigParseTest.java")
    print("[patch124] test edits: " + ", ".join(box))


def patch_gradle(src):
    path = os.path.join(src, "TMessagesProj", "build.gradle")
    if not os.path.isfile(path):
        die("missing build.gradle: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    old = "def verCode = 1279"
    new = "def verCode = 1280"
    if new in t and old not in t:
        box.append("verCode [already 1280]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1279->1280", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        die("usage: 124_warp_engine.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    print("[patch124] Phase E.2: UmbraWarpEngine (provisioner -> policy -> tunnel)")
    check_prereqs(src)
    patch_engine(src)
    patch_test(src)
    patch_gradle(src)
    print("[patch124] done: UmbraWarpEngine + 2 tests (25->27) + verCode 1280")


if __name__ == "__main__":
    main()
