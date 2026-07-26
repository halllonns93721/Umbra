#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
patch 128  Phase F  slice 1  WARP registration diagnostics

WHY
  Device-test #2 (Build #253 / verCode 1283) proved the WARP toggle brings the
  tunnel UP but the WireGuard handshake to Cloudflare never completes: the app
  fell back to the local (unregistered) fallback conf because
  WarpRegistrationClient.register() failed and UmbraWarpProvisioner swallowed
  the exception with NO logging. This patch adds diagnostics ONLY (no behavior
  fix):
    1. register() now includes the HTTP response body in the thrown IOException
       on a non-2xx response (previously only the status code was reported; the
       body -- which carries Cloudflare's error reason -- was discarded).
    2. UmbraWarpProvisioner logs the swallowed exception via android.util.Log.w
       so it is visible in `adb logcat` on any build type (release included).

  With these two lines, toggling WARP and running
  `adb logcat | grep UmbraWarpProvisioner` reveals exactly why registration
  fails (transport error vs HTTP 4xx/5xx + body), which drives the real fix in
  the next slice.

EDITS (main source only; NO androidTest changes -> CI stays green; neither test
exercises the modified branches):
  1. WarpRegistrationClient.java  (+1 edit: non-2xx block captures body)
  2. UmbraWarpProvisioner.java     (+1 edit: log swallowed exception)
  3. TMessagesProj/build.gradle    (+1 edit: verCode 1283 -> 1284)

Forward-only, idempotent, hard-asserted edit counts.
"""
import os
import sys

EXPECTED_CLIENT_EDITS = 1
EXPECTED_PROVISIONER_EDITS = 1
EXPECTED_GRADLE_EDITS = 1


def _die(msg):
    print("  [patch128][FATAL] " + msg)
    raise SystemExit(1)


def replace_exact(text, old, new, expected, label, box):
    n = text.count(old)
    if n != expected:
        _die("anchor '%s' expected %d occurrence(s), found %d" % (label, expected, n))
    box.append(label)
    return text.replace(old, new, expected)


def write_if_changed(path, content, label):
    if not os.path.isfile(path):
        _die("missing file: " + path)
    with open(path, "r", encoding="utf-8") as f:
        cur = f.read()
    if cur == content:
        print("  [patch128] %s unchanged (idempotent)" % label)
        return
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("  [patch128] %s written" % label)


# --- WarpRegistrationClient.java: capture response body on non-2xx ---
CLIENT_OLD = (
    "            if (!response.isSuccessful()) {\n"
    '                throw new IOException("WARP registration failed: HTTP " + response.code());\n'
    "            }\n"
)
CLIENT_NEW = (
    "            if (!response.isSuccessful()) {\n"
    "                final ResponseBody errorBody = response.body();\n"
    '                final String errorText = errorBody == null ? "" : errorBody.string();\n'
    '                throw new IOException("WARP registration failed: HTTP " + response.code()\n'
    '                        + " body=" + errorText);\n'
    "            }\n"
)

# --- UmbraWarpProvisioner.java: log the swallowed exception ---
PROV_OLD = (
    "        } catch (final IOException | JSONException | RuntimeException e) {\n"
    "            return new Result(\n"
    "                    UmbraWarpFallback.buildFallbackConf(keys.privateKeyBase64),\n"
    "                    Source.FALLBACK);\n"
    "        }\n"
)
PROV_NEW = (
    "        } catch (final IOException | JSONException | RuntimeException e) {\n"
    '            android.util.Log.w("UmbraWarpProvisioner",\n'
    '                    "WARP registration failed; falling back to default conf: " + e, e);\n'
    "            return new Result(\n"
    "                    UmbraWarpFallback.buildFallbackConf(keys.privateKeyBase64),\n"
    "                    Source.FALLBACK);\n"
    "        }\n"
)


def patch_client(src):
    path = os.path.join(
        src, "TMessagesProj", "src", "main", "java", "org", "telegram",
        "umbra", "warp", "WarpRegistrationClient.java",
    )
    if not os.path.isfile(path):
        _die("missing file: " + path)
    with open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "errorText" not in t:
        t = replace_exact(t, CLIENT_OLD, CLIENT_NEW, 1, "register() body capture", box)
    else:
        box.append("register() body capture [present]")
    if len(box) != EXPECTED_CLIENT_EDITS:
        _die("client edits expected %d, got %d: %s" % (EXPECTED_CLIENT_EDITS, len(box), box))
    write_if_changed(path, t, "WarpRegistrationClient.java")


def patch_provisioner(src):
    path = os.path.join(
        src, "TMessagesProj", "src", "main", "java", "org", "telegram",
        "umbra", "warp", "UmbraWarpProvisioner.java",
    )
    if not os.path.isfile(path):
        _die("missing file: " + path)
    with open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if 'android.util.Log.w("UmbraWarpProvisioner"' not in t:
        t = replace_exact(t, PROV_OLD, PROV_NEW, 1, "provisioner catch log", box)
    else:
        box.append("provisioner catch log [present]")
    if len(box) != EXPECTED_PROVISIONER_EDITS:
        _die("provisioner edits expected %d, got %d: %s" % (EXPECTED_PROVISIONER_EDITS, len(box), box))
    write_if_changed(path, t, "UmbraWarpProvisioner.java")


def patch_gradle(src):
    path = os.path.join(src, "TMessagesProj", "build.gradle")
    if not os.path.isfile(path):
        _die("missing build.gradle: " + path)
    with open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    old = "def verCode = 1283"
    new = "def verCode = 1284"
    if new in t and old not in t:
        box.append("verCode [already 1284]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1283->1284", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        _die("gradle edits expected %d, got %d: %s" % (EXPECTED_GRADLE_EDITS, len(box), box))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        _die("usage: 128_warp_register_diagnostics.py <nagramx-src-root>")
    src = sys.argv[1]
    print("  [patch128] slice 1: WARP registration diagnostics")
    patch_client(src)
    patch_provisioner(src)
    patch_gradle(src)
    print("  [patch128] done: register() body capture + provisioner log + verCode 1284")


if __name__ == "__main__":
    main()
