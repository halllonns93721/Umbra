#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
patch 114  Phase C.2  slice 4a  WarpRegistrationClient (hermetic codec)

WHAT
  CREATE  TMessagesProj/src/main/java/org/telegram/umbra/warp/WarpRegistrationClient.java
            The provider-free, network-free core of Cloudflare WARP self-
            registration. Pure functions only:
              - registrationUrl(apiVersion)  -> endpoint URL (default v0a884)
              - buildRegistrationBody(...)    -> JSON request payload
              - parseRegistrationResponse(...) -> WarpRegistration
            NO OkHttp, NO Android Context, NO persistence in this slice.
            The thin IO-only network wrapper (register) is slice 4b.

  EDIT    TMessagesProj/src/androidTest/java/org/telegram/umbra/warp/
            UmbraAwgConfigParseTest.java
            + import org.json.JSONObject;
            + 3 hermetic @Test methods (url / build-body / parse canned JSON)
            7 -> 10 device tests total.

  EDIT    TMessagesProj/build.gradle   verCode 1269 -> 1270

CONTRACT SOURCE
  wgcf (ViRb3), the canonical open-source WARP registration client:
    POST https://api.cloudflareclient.com/v0a<NNN>/reg
  Fields verified against wgcf + confirmed peer public key equals the WARP
  constant already pinned in UmbraWarpConfig.

HARD ASSERTS
  EXPECTED_TEST_EDITS   = 2
  EXPECTED_GRADLE_EDITS = 1
"""
import io
import os
import sys

EXPECTED_TEST_EDITS = 2
EXPECTED_GRADLE_EDITS = 1


def _box(title):
    print("\n" + "-" * 60)
    print("  " + title)
    print("-" * 60)


def replace_exact(s, old, new, expected, label, box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            "[patch114] FAIL %s: expected %d occurrence(s) of anchor, found %d"
            % (label, expected, n)
        )
    box.append(label)
    return s.replace(old, new)


def write_if_changed(path, content, label):
    if os.path.exists(path):
        with io.open(path, "r", encoding="utf-8") as f:
            if f.read() == content:
                print("[patch114] %s already up to date: %s" % (label, path))
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch114] wrote %s: %s" % (label, path))


def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: 114_warp_registration_client.py <nagramx-src-root>")
    src = sys.argv[1]

    main_dir = os.path.join(
        src, "TMessagesProj", "src", "main", "java",
        "org", "telegram", "umbra", "warp",
    )
    client_path = os.path.join(main_dir, "WarpRegistrationClient.java")
    test_path = os.path.join(
        src, "TMessagesProj", "src", "androidTest", "java",
        "org", "telegram", "umbra", "warp", "UmbraAwgConfigParseTest.java",
    )
    gradle_path = os.path.join(src, "TMessagesProj", "build.gradle")

    # ---------------------------------------------------------------
    # 1) CREATE WarpRegistrationClient.java (main source)
    # ---------------------------------------------------------------
    _box("1) WarpRegistrationClient.java (main)")
    write_if_changed(client_path, CLIENT_JAVA, "WarpRegistrationClient.java")

    # ---------------------------------------------------------------
    # 2) EDIT the gated device test
    # ---------------------------------------------------------------
    _box("2) UmbraAwgConfigParseTest.java (androidTest)")
    if not os.path.exists(test_path):
        raise SystemExit("[patch114] FAIL: test file missing (patch 111 not applied?): " + test_path)
    with io.open(test_path, "r", encoding="utf-8") as f:
        ts = f.read()
    test_box = []

    IMPORT_OLD = "import androidx.test.platform.app.InstrumentationRegistry;\n"
    IMPORT_NEW = (
        "import androidx.test.platform.app.InstrumentationRegistry;\n"
        "\n"
        "import org.json.JSONObject;\n"
    )
    if "import org.json.JSONObject;" not in ts:
        ts = replace_exact(ts, IMPORT_OLD, IMPORT_NEW, 1, "test import org.json.JSONObject", test_box)
    else:
        test_box.append("test import org.json.JSONObject (already present)")

    TAIL_OLD = "    }\n}\n"
    TAIL_NEW = "    }\n\n" + NEW_METHODS + "}\n"
    if "warpRegistration_parseResponse_extractsPeerAndAddresses" not in ts:
        ts = replace_exact(ts, TAIL_OLD, TAIL_NEW, 1, "test 3 warpRegistration @Test methods", test_box)
    else:
        test_box.append("warpRegistration @Test methods (already present)")

    if len(test_box) != EXPECTED_TEST_EDITS:
        raise SystemExit(
            "[patch114] FAIL test edit count: expected %d, made %d (%s)"
            % (EXPECTED_TEST_EDITS, len(test_box), test_box)
        )
    write_if_changed(test_path, ts, "UmbraAwgConfigParseTest.java")

    # ---------------------------------------------------------------
    # 3) EDIT build.gradle verCode 1269 -> 1270
    # ---------------------------------------------------------------
    _box("3) build.gradle verCode 1269 -> 1270")
    if not os.path.exists(gradle_path):
        raise SystemExit("[patch114] FAIL: build.gradle missing: " + gradle_path)
    with io.open(gradle_path, "r", encoding="utf-8") as f:
        gs = f.read()
    gradle_box = []
    G_OLD = "def verCode = 1269"
    G_NEW = "def verCode = 1270"
    if G_NEW in gs and G_OLD not in gs:
        gradle_box.append("verCode already 1270")
    else:
        gs = replace_exact(gs, G_OLD, G_NEW, 1, "verCode 1269->1270", gradle_box)
    if len(gradle_box) != EXPECTED_GRADLE_EDITS:
        raise SystemExit(
            "[patch114] FAIL gradle edit count: expected %d, made %d (%s)"
            % (EXPECTED_GRADLE_EDITS, len(gradle_box), gradle_box)
        )
    write_if_changed(gradle_path, gs, "build.gradle")

    _box("patch 114 applied OK")
    print("  main   : WarpRegistrationClient.java")
    print("  test   : +import +3 @Test methods (7 -> 10)")
    print("  gradle : verCode 1270")


CLIENT_JAVA = r'''package org.telegram.umbra.warp;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.TimeZone;

/**
 * WarpRegistrationClient -- patch 114 (Phase C.2, slice 4a).
 *
 * The provider-free, network-free CORE of Cloudflare WARP self-registration:
 * it builds the registration request body and parses the registration
 * response. The actual network call (a thin OkHttp wrapper) is added in a
 * following slice (4b) so this testable core can be device-verified on its own.
 *
 * Contract source: wgcf (ViRb3), the canonical open-source WARP registration
 * client -- POST https://api.cloudflareclient.com/v0a<NNN>/reg .
 *
 * No networking, no persistence, no Android Context in this class.
 */
public final class WarpRegistrationClient {

    /** Default Cloudflare WARP API version. Overridable; matches wgcf's pin. */
    public static final String DEFAULT_API_VERSION = "v0a884";

    private static final String API_HOST = "https://api.cloudflareclient.com";

    private WarpRegistrationClient() {}

    /** Parsed subset of the WARP registration response needed to build a conf. */
    public static final class WarpRegistration {
        public final String peerPublicKey;
        public final String endpointHost;
        public final String endpointV4;
        public final String endpointV6;
        public final String clientAddressV4;
        public final String clientAddressV6;
        public final String accountId;
        public final String token;

        public WarpRegistration(final String peerPublicKey, final String endpointHost,
                final String endpointV4, final String endpointV6,
                final String clientAddressV4, final String clientAddressV6,
                final String accountId, final String token) {
            this.peerPublicKey = peerPublicKey;
            this.endpointHost = endpointHost;
            this.endpointV4 = endpointV4;
            this.endpointV6 = endpointV6;
            this.clientAddressV4 = clientAddressV4;
            this.clientAddressV6 = clientAddressV6;
            this.accountId = accountId;
            this.token = token;
        }
    }

    /** Build the registration endpoint URL for the given API version. */
    public static String registrationUrl(final String apiVersion) {
        final String v = (apiVersion == null || apiVersion.trim().isEmpty())
                ? DEFAULT_API_VERSION : apiVersion.trim();
        return API_HOST + "/" + v + "/reg";
    }

    /** ISO-8601 UTC timestamp for the tos field, e.g. 2026-07-24T07:00:00.000Z. */
    public static String nowTosTimestamp() {
        final SimpleDateFormat fmt =
                new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss.SSS'Z'", Locale.US);
        fmt.setTimeZone(TimeZone.getTimeZone("UTC"));
        return fmt.format(new Date());
    }

    /**
     * Build the JSON registration request body.
     *
     * @param publicKeyBase64 our device public key (from UmbraWarpKeyManager)
     * @param tosIso          ISO-8601 acceptance timestamp (see nowTosTimestamp)
     * @param locale          e.g. "en_US"
     * @param model           device model label
     * @return compact JSON string
     */
    public static String buildRegistrationBody(final String publicKeyBase64,
            final String tosIso, final String locale, final String model) {
        try {
            final JSONObject o = new JSONObject();
            o.put("key", publicKeyBase64 == null ? "" : publicKeyBase64);
            o.put("install_id", "");
            o.put("fcm_token", "");
            o.put("tos", tosIso == null ? "" : tosIso);
            o.put("model", model == null ? "Android" : model);
            o.put("type", "Android");
            o.put("locale", locale == null ? "en_US" : locale);
            return o.toString();
        } catch (final JSONException e) {
            // JSONObject.put only throws on a null key, which never happens here.
            throw new IllegalStateException("failed to build WARP registration body", e);
        }
    }

    /**
     * Parse the WARP registration response JSON into a WarpRegistration.
     *
     * @param json raw response body
     * @return parsed registration
     * @throws JSONException if required fields are missing or malformed
     */
    public static WarpRegistration parseRegistrationResponse(final String json)
            throws JSONException {
        final JSONObject root = new JSONObject(json);
        final JSONObject config = root.getJSONObject("config");

        final JSONArray peers = config.getJSONArray("peers");
        if (peers.length() == 0) {
            throw new JSONException("WARP response has no peers");
        }
        final JSONObject peer = peers.getJSONObject(0);
        final String peerPublicKey = peer.getString("public_key");

        final JSONObject endpoint = peer.getJSONObject("endpoint");
        final String endpointHost = endpoint.optString("host", "");
        final String endpointV4 = endpoint.optString("v4", "");
        final String endpointV6 = endpoint.optString("v6", "");

        final JSONObject iface = config.getJSONObject("interface");
        final JSONObject addresses = iface.getJSONObject("addresses");
        final String clientV4 = addresses.optString("v4", "");
        final String clientV6 = addresses.optString("v6", "");

        final String accountId = root.optString("id", "");
        final String token = root.optString("token", "");

        return new WarpRegistration(peerPublicKey, endpointHost, endpointV4, endpointV6,
                clientV4, clientV6, accountId, token);
    }
}
'''


NEW_METHODS = r'''    // --- patch 114 (Phase C.2, slice 4a): WarpRegistrationClient hermetic codec ---

    @Test
    public void warpRegistration_registrationUrl_usesVersionWithDefault() {
        assertEquals("https://api.cloudflareclient.com/v0a884/reg",
                WarpRegistrationClient.registrationUrl("v0a884"));
        assertEquals("https://api.cloudflareclient.com/" + WarpRegistrationClient.DEFAULT_API_VERSION + "/reg",
                WarpRegistrationClient.registrationUrl(null));
    }

    @Test
    public void warpRegistration_buildBody_hasRequiredFields() throws Exception {
        final String body = WarpRegistrationClient.buildRegistrationBody(
                "PUBKEYbase64==", "2026-07-24T00:00:00.000Z", "en_US", "Android");
        final JSONObject o = new JSONObject(body);
        assertEquals("PUBKEYbase64==", o.getString("key"));
        assertEquals("Android", o.getString("type"));
        assertEquals("en_US", o.getString("locale"));
        assertEquals("2026-07-24T00:00:00.000Z", o.getString("tos"));
        assertTrue("install_id must be present", o.has("install_id"));
        assertTrue("fcm_token must be present", o.has("fcm_token"));
    }

    @Test
    public void warpRegistration_parseResponse_extractsPeerAndAddresses() throws Exception {
        final JSONObject endpoint = new JSONObject();
        endpoint.put("host", "engage.cloudflareclient.com:2408");
        endpoint.put("v4", "162.159.192.1:2408");
        endpoint.put("v6", "[2606:4700:d0::a29f:c001]:2408");
        final JSONObject peer = new JSONObject();
        peer.put("public_key", "bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo=");
        peer.put("endpoint", endpoint);
        final JSONObject addresses = new JSONObject();
        addresses.put("v4", "172.16.0.2");
        addresses.put("v6", "2606:4700:110:8949::1");
        final JSONObject iface = new JSONObject();
        iface.put("addresses", addresses);
        final JSONObject config = new JSONObject();
        config.put("peers", new org.json.JSONArray().put(peer));
        config.put("interface", iface);
        final JSONObject root = new JSONObject();
        root.put("id", "acc-123");
        root.put("token", "tok-456");
        root.put("config", config);

        final WarpRegistrationClient.WarpRegistration reg =
                WarpRegistrationClient.parseRegistrationResponse(root.toString());
        assertEquals("bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo=", reg.peerPublicKey);
        assertEquals("engage.cloudflareclient.com:2408", reg.endpointHost);
        assertEquals("162.159.192.1:2408", reg.endpointV4);
        assertEquals("172.16.0.2", reg.clientAddressV4);
        assertEquals("2606:4700:110:8949::1", reg.clientAddressV6);
        assertEquals("acc-123", reg.accountId);
        assertEquals("tok-456", reg.token);
    }
'''


if __name__ == "__main__":
    main()
