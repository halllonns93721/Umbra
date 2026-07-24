#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
123_warp_engagement_policy.py  Phase E  slice E.1b  engagement-policy toggle (default OFF, hermetic)

WHAT
  CREATE UmbraWarpPolicy.java           (pure engagement decision logic; toggle
                                         defaults OFF; no Context/VpnService)
  EDIT   UmbraAwgConfigParseTest.java   (+2 hermetic @Test; 23 -> 25)
  EDIT   TMessagesProj/build.gradle     (verCode 1278 -> 1279)

WHY
  Phase E brings the WARP tunnel UP via the AmneziaWG backend. Before wiring the
  live backend (E.3), this slice pins the ENGAGEMENT POLICY as a pure,
  CI-testable unit: WHETHER the tunnel should come up or down, gated behind a
  user toggle that DEFAULTS OFF. The user must explicitly opt in; nothing
  auto-engages.

  The class takes the raw toggle value and the current backend state as inputs,
  so every decision is a pure function with no Android / Context /
  SharedPreferences / VpnService dependency -> fully exercised in CI. Reading the
  toggle from SharedPreferences and calling GoBackend.setState(UP/DOWN) land in
  the later on-device slice E.3; this class defines the contract they obey.

ABI NOTE
  Uses the runtime dependency com.zaneschepke:amneziawg-android:2.3.7 Tunnel.State
  enum {DOWN, UP} (no TOGGLE) -- ORIGIN-IS-TRUTH.

Pure / hermetic (no networking, no Context) -> fully CI device-testable.
Forward-only, idempotent, hard-asserted edit counts.

Usage: python3 123_warp_engagement_policy.py <nagramx-src-root>
"""
import io
import os
import sys

EXPECTED_TEST_EDITS = 1
EXPECTED_GRADLE_EDITS = 1


def die(msg):
    raise SystemExit("[patch123] FATAL: " + msg)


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
                print("[patch123] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch123] wrote " + label)


# --------------------------------------------------------------------------
# UmbraWarpPolicy.java (new file)
# --------------------------------------------------------------------------
POLICY_JAVA = r'''package org.telegram.umbra.warp;

import org.amnezia.awg.backend.Tunnel;

/**
 * UmbraWarpPolicy -- patch 123 (Phase E, slice E.1b). Pure, hermetic engagement
 * policy for the Umbra WARP tunnel: it decides WHETHER the tunnel should be
 * brought up or torn down, gated behind a user toggle that DEFAULTS OFF.
 *
 * No Android / Context / SharedPreferences / VpnService dependencies -- the raw
 * toggle value and the current backend state are passed in, so every decision
 * is a pure function and fully exercised in CI. Reading the toggle from
 * SharedPreferences and invoking GoBackend.setState(...) land in the later
 * on-device slice E.3; this class defines the decision they must obey.
 *
 * ABI: uses the fork Tunnel.State enum {DOWN, UP} (no TOGGLE).
 */
public final class UmbraWarpPolicy {

    private UmbraWarpPolicy() {
    }

    /** Auto-engagement is OFF until the user explicitly opts in. */
    public static final boolean DEFAULT_ENGAGEMENT_ENABLED = false;

    /** SharedPreferences key for the engagement toggle (read at the edge in E.3). */
    public static final String PREF_KEY_ENGAGEMENT_ENABLED = "umbra_warp_engagement_enabled";

    /**
     * Resolve the effective toggle value, defaulting OFF when unset.
     *
     * @param userSetting the stored toggle, or null when the user never set it
     * @return the effective enabled flag ({@link #DEFAULT_ENGAGEMENT_ENABLED} when null)
     */
    public static boolean isEngagementEnabled(final Boolean userSetting) {
        return userSetting != null ? userSetting : DEFAULT_ENGAGEMENT_ENABLED;
    }

    /**
     * Whether the Umbra WARP tunnel should be engaged (brought UP): only when the
     * user enabled it, a usable config exists, and it is not already UP.
     *
     * @param engagementEnabled effective toggle (see {@link #isEngagementEnabled})
     * @param hasUsableConfig   whether a registered/fallback config is available
     * @param currentState      the last backend state (defaults to DOWN)
     * @return true iff the tunnel should be brought up now
     */
    public static boolean shouldEngage(final boolean engagementEnabled,
                                       final boolean hasUsableConfig,
                                       final Tunnel.State currentState) {
        if (!engagementEnabled) {
            return false;
        }
        if (!hasUsableConfig) {
            return false;
        }
        return currentState != Tunnel.State.UP;
    }

    /**
     * Whether a running tunnel should be disengaged (brought DOWN): when the
     * toggle is OFF while the tunnel is currently UP.
     *
     * @param engagementEnabled effective toggle (see {@link #isEngagementEnabled})
     * @param currentState      the last backend state
     * @return true iff the tunnel should be torn down now
     */
    public static boolean shouldDisengage(final boolean engagementEnabled,
                                          final Tunnel.State currentState) {
        return !engagementEnabled && currentState == Tunnel.State.UP;
    }
}
'''


# --------------------------------------------------------------------------
# UmbraAwgConfigParseTest.java: append 2 @Test before class close
# --------------------------------------------------------------------------
TEST_TAIL_OLD = '''    }
}
'''

NEW_TEST_METHODS = '''    // --- patch 123 (Phase E, slice E.1b): engagement policy toggle (default OFF) ---

    @Test
    public void warpPolicy_defaultsOffAndRespectsToggle() {
        // Auto-engagement must be OFF until the user opts in.
        assertTrue("engagement must default OFF",
                !UmbraWarpPolicy.DEFAULT_ENGAGEMENT_ENABLED);
        assertTrue("unset toggle (null) resolves to OFF",
                !UmbraWarpPolicy.isEngagementEnabled(null));

        // An explicit user setting is respected.
        assertTrue("explicit true resolves ON",
                UmbraWarpPolicy.isEngagementEnabled(Boolean.TRUE));
        assertTrue("explicit false resolves OFF",
                !UmbraWarpPolicy.isEngagementEnabled(Boolean.FALSE));
    }

    @Test
    public void warpPolicy_engageAndDisengageDecisions() {
        // shouldEngage requires enabled AND a usable config AND not already UP.
        assertTrue("disabled must never engage (even with config, DOWN)",
                !UmbraWarpPolicy.shouldEngage(false, true, Tunnel.State.DOWN));
        assertTrue("enabled but no config must not engage",
                !UmbraWarpPolicy.shouldEngage(true, false, Tunnel.State.DOWN));
        assertTrue("enabled + config + DOWN must engage",
                UmbraWarpPolicy.shouldEngage(true, true, Tunnel.State.DOWN));
        assertTrue("enabled + config + already UP must not re-engage",
                !UmbraWarpPolicy.shouldEngage(true, true, Tunnel.State.UP));

        // shouldDisengage tears down only when toggled OFF while UP.
        assertTrue("disabled while UP must disengage",
                UmbraWarpPolicy.shouldDisengage(false, Tunnel.State.UP));
        assertTrue("enabled while UP must not disengage",
                !UmbraWarpPolicy.shouldDisengage(true, Tunnel.State.UP));
        assertTrue("disabled while DOWN is a no-op",
                !UmbraWarpPolicy.shouldDisengage(false, Tunnel.State.DOWN));
    }
'''

TEST_TAIL_NEW = '''    }

''' + NEW_TEST_METHODS + '''}
'''


def patch_policy(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp", "UmbraWarpPolicy.java")
    write_if_changed(path, POLICY_JAVA, "UmbraWarpPolicy.java")


def patch_test(src):
    path = os.path.join(src, "TMessagesProj", "src", "androidTest", "java", "org",
                        "telegram", "umbra", "warp", "UmbraAwgConfigParseTest.java")
    if not os.path.isfile(path):
        die("missing test file: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "warpPolicy_defaultsOffAndRespectsToggle" not in t:
        t = replace_exact(t, TEST_TAIL_OLD, TEST_TAIL_NEW, 1, "2 Phase E.1b @Test", box)
    else:
        box.append("Phase E.1b @Test [present]")
    if len(box) != EXPECTED_TEST_EDITS:
        die("test edits expected " + str(EXPECTED_TEST_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "UmbraAwgConfigParseTest.java")
    print("[patch123] test edits: " + ", ".join(box))


def patch_gradle(src):
    path = os.path.join(src, "TMessagesProj", "build.gradle")
    if not os.path.isfile(path):
        die("missing build.gradle: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    old = "def verCode = 1278"
    new = "def verCode = 1279"
    if new in t and old not in t:
        box.append("verCode [already 1279]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1278->1279", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        die("usage: 123_warp_engagement_policy.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    print("[patch123] Phase E.1b: UmbraWarpPolicy engagement toggle (default OFF)")
    patch_policy(src)
    patch_test(src)
    patch_gradle(src)
    print("[patch123] done: UmbraWarpPolicy + 2 tests (23->25) + verCode 1279")


if __name__ == "__main__":
    main()
