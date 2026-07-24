#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
patch 115  Phase C.2  slice 4b
WarpRegistrationClient.register(...) -- live OkHttp 5.4.0 network wrapper.

Edits (main source only; NO androidTest changes -- register() does real network
and is device/manually verified, not CI-tested):
  1. WarpRegistrationClient.java  (+3 edits: imports, JSON_MEDIA_TYPE, register())
  2. TMessagesProj/build.gradle   (+1 edit: verCode 1270 -> 1271)

Forward-only, idempotent, hard-asserted edit counts.
"""
import os
import sys

EXPECTED_CLIENT_EDITS = 3
EXPECTED_GRADLE_EDITS = 1


def _die(msg):
    print("  [patch115][FATAL] " + msg)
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
        print("  [patch115] %s unchanged (idempotent)" % label)
        return
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("  [patch115] %s written" % label)


# ---------------------------------------------------------------------------
# WarpRegistrationClient.java edits
# ---------------------------------------------------------------------------
IMPORT_OLD = (
    "import java.text.SimpleDateFormat;\n"
    "import java.util.Date;\n"
    "import java.util.Locale;\n"
    "import java.util.TimeZone;\n"
)
IMPORT_NEW = (
    "import java.io.IOException;\n"
    "import java.text.SimpleDateFormat;\n"
    "import java.util.Date;\n"
    "import java.util.Locale;\n"
    "import java.util.TimeZone;\n"
    "\n"
    "import okhttp3.MediaType;\n"
    "import okhttp3.OkHttpClient;\n"
    "import okhttp3.Request;\n"
    "import okhttp3.RequestBody;\n"
    "import okhttp3.Response;\n"
    "import okhttp3.ResponseBody;\n"
)

CONST_OLD = (
    '    private static final String API_HOST = "https://api.cloudflareclient.com";\n'
    "\n"
    "    private WarpRegistrationClient() {}\n"
)
CONST_NEW = (
    '    private static final String API_HOST = "https://api.cloudflareclient.com";\n'
    "\n"
    "    private static final MediaType JSON_MEDIA_TYPE =\n"
    '            MediaType.get("application/json; charset=utf-8");\n'
    "\n"
    "    private WarpRegistrationClient() {}\n"
)

METHOD_OLD = (
    "        return new WarpRegistration(peerPublicKey, endpointHost, endpointV4, endpointV6,\n"
    "                clientV4, clientV6, accountId, token);\n"
    "    }\n"
    "}\n"
)
REGISTER = (
    "    /**\n"
    "     * Perform live WARP self-registration over the network.\n"
    "     * NOT exercised in CI (real network); device/manually verified. Its building\n"
    "     * blocks (registrationUrl / buildRegistrationBody / parseRegistrationResponse)\n"
    "     * are covered by hermetic device tests from patch 114.\n"
    "     *\n"
    "     * @param client OkHttp client (injected for testability / shared config)\n"
    "     * @param publicKeyBase64 our device public key (from UmbraWarpKeyManager)\n"
    '     * @param apiVersion Cloudflare API version, e.g. "v0a884" (null -> default)\n'
    "     * @param locale device locale label, e.g. \"en_US\"\n"
    "     * @param model device model label\n"
    "     * @return parsed WarpRegistration\n"
    "     * @throws IOException on transport failure or non-2xx response\n"
    "     * @throws JSONException if the response body is malformed\n"
    "     */\n"
    "    public static WarpRegistration register(final OkHttpClient client,\n"
    "            final String publicKeyBase64, final String apiVersion,\n"
    "            final String locale, final String model) throws IOException, JSONException {\n"
    "        final String url = registrationUrl(apiVersion);\n"
    "        final String bodyJson =\n"
    "                buildRegistrationBody(publicKeyBase64, nowTosTimestamp(), locale, model);\n"
    "        final Request request = new Request.Builder()\n"
    "                .url(url)\n"
    '                .header("Content-Type", "application/json")\n'
    '                .header("User-Agent", "okhttp/5.4.0")\n'
    "                .post(RequestBody.create(bodyJson, JSON_MEDIA_TYPE))\n"
    "                .build();\n"
    "        try (Response response = client.newCall(request).execute()) {\n"
    "            if (!response.isSuccessful()) {\n"
    '                throw new IOException("WARP registration failed: HTTP " + response.code());\n'
    "            }\n"
    "            final ResponseBody responseBody = response.body();\n"
    '            return parseRegistrationResponse(responseBody == null ? "" : responseBody.string());\n'
    "        }\n"
    "    }\n"
)
METHOD_NEW = (
    "        return new WarpRegistration(peerPublicKey, endpointHost, endpointV4, endpointV6,\n"
    "                clientV4, clientV6, accountId, token);\n"
    "    }\n"
    "\n"
    + REGISTER +
    "}\n"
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

    if "import okhttp3.OkHttpClient;" not in t:
        t = replace_exact(t, IMPORT_OLD, IMPORT_NEW, 1, "imports(okhttp+io)", box)
    else:
        box.append("imports(okhttp+io) [present]")

    if "JSON_MEDIA_TYPE" not in t:
        t = replace_exact(t, CONST_OLD, CONST_NEW, 1, "JSON_MEDIA_TYPE", box)
    else:
        box.append("JSON_MEDIA_TYPE [present]")

    if "public static WarpRegistration register(" not in t:
        t = replace_exact(t, METHOD_OLD, METHOD_NEW, 1, "register()", box)
    else:
        box.append("register() [present]")

    if len(box) != EXPECTED_CLIENT_EDITS:
        _die("client edits expected %d, got %d: %s"
             % (EXPECTED_CLIENT_EDITS, len(box), box))
    write_if_changed(path, t, "WarpRegistrationClient.java")
    print("  [patch115] client edits: " + ", ".join(box))


def patch_gradle(src):
    path = os.path.join(src, "TMessagesProj", "build.gradle")
    if not os.path.isfile(path):
        _die("missing file: " + path)
    with open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    old = "def verCode = 1270"
    new = "def verCode = 1271"
    if new in t and old not in t:
        box.append("verCode [already 1271]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1270->1271", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        _die("gradle edits expected %d, got %d: %s"
             % (EXPECTED_GRADLE_EDITS, len(box), box))
    write_if_changed(path, t, "build.gradle")
    print("  [patch115] gradle edits: " + ", ".join(box))


def main():
    if len(sys.argv) < 2:
        _die("usage: 115_warp_register.py <nagramx-src-root>")
    src = sys.argv[1]
    print("  [patch115] slice 4b: WarpRegistrationClient.register(...) OkHttp wrapper")
    patch_client(src)
    patch_gradle(src)
    print("  [patch115] done.")


if __name__ == "__main__":
    main()
