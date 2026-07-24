#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
patch 118  Phase C.2  slice 7  WARP provisioner orchestrator

WHAT
  CREATE UmbraWarpProvisioner.java   (ties slices together: key repo -> register
                                      -> config builder; fallback on any failure)
  EDIT   UmbraAwgConfigParseTest.java (+okhttp/io imports; +2 hermetic @Test;
                                      14 -> 16) via injected OkHttp Interceptor
  EDIT   TMessagesProj/build.gradle   (verCode 1273 -> 1274)

The live network path (register) is exercised only through an injected OkHttp
Interceptor in tests (no real network) -> fully CI-testable. Real Cloudflare
registration stays device/manually verified. Forward-only, idempotent,
hard-asserted edit counts.
"""
import io
import os
import sys

EXPECTED_TEST_EDITS = 2
EXPECTED_GRADLE_EDITS = 1


def die(msg):
    raise SystemExit("[patch118] FATAL: " + msg)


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
                print("[patch118] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch118] wrote " + label)


# --------------------------------------------------------------------------
# UmbraWarpProvisioner.java (new file)
# --------------------------------------------------------------------------
PROVISIONER_JAVA = r'''package org.telegram.umbra.warp;

import android.content.Context;

import org.json.JSONException;

import java.io.IOException;

import okhttp3.OkHttpClient;

/**
 * UmbraWarpProvisioner -- patch 118 (Phase C.2, slice 7).
 *
 * Orchestrates WARP provisioning end to end: reuse/generate the persisted key
 * pair (UmbraWarpKeyRepository), attempt live Cloudflare WARP self-registration
 * (WarpRegistrationClient.register) and build the .conf from the response
 * (UmbraWarpConfigBuilder). On ANY registration/transport/parse failure it falls
 * back to a default local .conf (UmbraWarpFallback) so provisioning never fails
 * hard. Never returns null.
 *
 * The OkHttpClient is injected (testability + shared config). The real network
 * call is NOT exercised in CI; tests drive both paths through an injected OkHttp
 * Interceptor. Live registration is device/manually verified.
 */
public final class UmbraWarpProvisioner {

    /** Which path produced the returned .conf. */
    public enum Source { REGISTERED, FALLBACK }

    /** Result holder: the AmneziaWG .conf plus which path produced it. */
    public static final class Result {
        public final String conf;
        public final Source source;

        public Result(final String conf, final Source source) {
            this.conf = conf;
            this.source = source;
        }
    }

    private UmbraWarpProvisioner() {}

    /**
     * Provision a .conf using the persisted (or freshly generated) key pair.
     *
     * @param ctx        any Context (application context used for the key store)
     * @param client     OkHttp client (injected)
     * @param apiVersion Cloudflare API version (null -> default)
     * @param locale     device locale label
     * @param model      device model label
     * @return Result with the .conf and its Source; never null
     * @throws IllegalStateException if no sealed key pair is available
     */
    public static Result provision(final Context ctx, final OkHttpClient client,
            final String apiVersion, final String locale, final String model) {
        final UmbraWarpKeyManager.WarpKeys keys = UmbraWarpKeyRepository.getOrCreate(ctx);
        if (keys == null) {
            throw new IllegalStateException(
                    "WARP key pair unavailable (AndroidKeyStore sealed key missing)");
        }
        return provisionWithKeys(keys, client, apiVersion, locale, model);
    }

    /**
     * Key-explicit variant used for hermetic tests (no Android Context / key store).
     * Registration failures (transport, non-2xx, malformed JSON, or any runtime
     * error) yield the emergency fallback config instead of propagating.
     */
    static Result provisionWithKeys(final UmbraWarpKeyManager.WarpKeys keys,
            final OkHttpClient client, final String apiVersion,
            final String locale, final String model) {
        if (keys == null) {
            throw new IllegalArgumentException("keys required");
        }
        if (client == null) {
            throw new IllegalArgumentException("client required");
        }
        final WarpRegistrationClient.WarpRegistration reg;
        try {
            reg = WarpRegistrationClient.register(
                    client, keys.publicKeyBase64, apiVersion, locale, model);
        } catch (final IOException | JSONException | RuntimeException e) {
            return new Result(
                    UmbraWarpFallback.buildFallbackConf(keys.privateKeyBase64),
                    Source.FALLBACK);
        }
        return new Result(
                UmbraWarpConfigBuilder.buildConf(reg, keys.privateKeyBase64),
                Source.REGISTERED);
    }
}
'''


# --------------------------------------------------------------------------
# UmbraAwgConfigParseTest.java edits
# --------------------------------------------------------------------------
IMPORT_OLD = "import org.json.JSONObject;\n"
IMPORT_NEW = (
    "import org.json.JSONObject;\n"
    "\n"
    "import java.io.IOException;\n"
    "\n"
    "import okhttp3.Interceptor;\n"
    "import okhttp3.MediaType;\n"
    "import okhttp3.OkHttpClient;\n"
    "import okhttp3.Protocol;\n"
    "import okhttp3.Response;\n"
    "import okhttp3.ResponseBody;\n"
)

NEW_TEST_METHODS = r'''    // --- patch 118 (Phase C.2, slice 7): UmbraWarpProvisioner orchestrator ---

    @Test
    public void warpProvisioner_fallsBackToDefaultConfOnRegistrationFailure() {
        final UmbraWarpKeyManager.WarpKeys keys = UmbraWarpKeyManager.generate();
        final OkHttpClient client = new OkHttpClient.Builder()
                .addInterceptor(new Interceptor() {
                    @Override
                    public Response intercept(final Interceptor.Chain chain) throws IOException {
                        throw new IOException("simulated WARP registration transport failure");
                    }
                })
                .build();
        final UmbraWarpProvisioner.Result result =
                UmbraWarpProvisioner.provisionWithKeys(keys, client, "v0a884", "en_US", "Android");
        assertEquals("registration failure must yield FALLBACK",
                UmbraWarpProvisioner.Source.FALLBACK, result.source);
        assertTrue("fallback conf uses our private key",
                result.conf.contains("PrivateKey = " + keys.privateKeyBase64));
        assertTrue("fallback conf uses constant peer key",
                result.conf.contains("PublicKey = bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo="));
        assertTrue("fallback conf uses default endpoint",
                result.conf.contains("Endpoint = 162.159.192.1:2408"));
        assertTrue("fallback conf uses default address",
                result.conf.contains("Address = 172.16.0.2/32"));
    }

    @Test
    public void warpProvisioner_buildsRegisteredConfOnSuccess() {
        final UmbraWarpKeyManager.WarpKeys keys = UmbraWarpKeyManager.generate();
        final String cannedJson = "{\"id\":\"acc-1\",\"token\":\"tok-1\",\"config\":{"
                + "\"peers\":[{\"public_key\":\"REGPEERKEYbase64=\",\"endpoint\":{"
                + "\"host\":\"engage.cloudflareclient.com:2408\",\"v4\":\"162.159.192.9:2408\","
                + "\"v6\":\"[2606:4700:d0::a29f:c009]:2408\"}}],"
                + "\"interface\":{\"addresses\":{\"v4\":\"172.16.0.55\",\"v6\":\"2606:4700:110:8949::55\"}}}}";
        final OkHttpClient client = new OkHttpClient.Builder()
                .addInterceptor(new Interceptor() {
                    @Override
                    public Response intercept(final Interceptor.Chain chain) throws IOException {
                        return new Response.Builder()
                                .request(chain.request())
                                .protocol(Protocol.HTTP_1_1)
                                .code(200)
                                .message("OK")
                                .body(ResponseBody.create(
                                        cannedJson, MediaType.get("application/json")))
                                .build();
                    }
                })
                .build();
        final UmbraWarpProvisioner.Result result =
                UmbraWarpProvisioner.provisionWithKeys(keys, client, "v0a884", "en_US", "Android");
        assertEquals("successful registration must yield REGISTERED",
                UmbraWarpProvisioner.Source.REGISTERED, result.source);
        assertTrue("registered conf uses our private key",
                result.conf.contains("PrivateKey = " + keys.privateKeyBase64));
        assertTrue("registered conf uses peer key from response",
                result.conf.contains("PublicKey = REGPEERKEYbase64="));
        assertTrue("registered conf pins endpoint from response v4",
                result.conf.contains("Endpoint = 162.159.192.9:2408"));
        assertTrue("registered conf normalizes v4 address to /32",
                result.conf.contains("172.16.0.55/32"));
        assertTrue("registered conf must not use the constant peer key",
                !result.conf.contains("bmXOC+F1FxEMF9dyiK2H5"));
    }
'''

TEST_TAIL_OLD = "    }\n}\n"
TEST_TAIL_NEW = "    }\n\n" + NEW_TEST_METHODS + "}\n"


def patch_provisioner(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp", "UmbraWarpProvisioner.java")
    write_if_changed(path, PROVISIONER_JAVA, "UmbraWarpProvisioner.java")


def patch_test(src):
    path = os.path.join(src, "TMessagesProj", "src", "androidTest", "java", "org",
                        "telegram", "umbra", "warp", "UmbraAwgConfigParseTest.java")
    if not os.path.isfile(path):
        die("missing test file: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    if "import okhttp3.OkHttpClient;" not in t:
        t = replace_exact(t, IMPORT_OLD, IMPORT_NEW, 1, "okhttp+io imports", box)
    else:
        box.append("okhttp+io imports [present]")
    if "warpProvisioner_fallsBackToDefaultConfOnRegistrationFailure" not in t:
        t = replace_exact(t, TEST_TAIL_OLD, TEST_TAIL_NEW, 1, "2 warpProvisioner @Test", box)
    else:
        box.append("warpProvisioner @Test [present]")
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
    old = "def verCode = 1273"
    new = "def verCode = 1274"
    if new in t and old not in t:
        box.append("verCode [already 1274]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1273->1274", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        die("usage: 118_warp_provisioner.py <nagramx-src-root>")
    src = sys.argv[1]
    print("[patch118] slice 7: WARP provisioner orchestrator")
    patch_provisioner(src)
    patch_test(src)
    patch_gradle(src)
    print("[patch118] done: UmbraWarpProvisioner + 2 tests (14->16) + verCode 1274")


if __name__ == "__main__":
    main()
