#!/usr/bin/env python3
"""
113_warp_key_repository.py — Phase C.2 (slice 3): WARP key at-rest persistence.

CONTEXT:
  Phase C of the Umbra Auto-Bypass epic. Slice 2 (patch 112) added the keygen
  wrapper (UmbraWarpKeyManager). This slice adds the persistence layer so the
  generated WARP private key survives restarts: it is stored ONLY as the AES-GCM
  envelope produced by UmbraWarpKeyStore (patch 110), inside a dedicated
  SharedPreferences file. The raw private key is never written to disk.

  Scope stays narrow: local persistence only. NO networking. Cloudflare WARP
  registration (OkHttp -> api.cloudflareclient.com) and the mandatory settings
  toggle land in later C.2 slices.

AAR/Platform API used (all already available; no new gradle dependency):
  - org.telegram.umbra.warp.UmbraWarpKeyManager (patch 112): generate(),
        fromPrivateKeyBase64(String) throws KeyFormatException, WarpKeys holder
  - org.telegram.umbra.warp.UmbraWarpKeyStore (patch 110): encrypt()/decrypt()
        (AndroidKeyStore AES-GCM; returns null on failure)
  - org.amnezia.awg.crypto.KeyFormatException (checked)
  - android.content.Context / SharedPreferences
  - androidx.test.platform.app.InstrumentationRegistry (test only; via runner)

CREATES:
  - TMessagesProj/src/main/java/org/telegram/umbra/warp/UmbraWarpKeyRepository.java

EDITS:
  - TMessagesProj/src/androidTest/.../UmbraAwgConfigParseTest.java (patch 111/112 file):
        + android.content.Context / InstrumentationRegistry imports
        + 1 UmbraWarpKeyRepository device test (persist / reload-same / clear)
  - TMessagesProj/build.gradle: verCode 1268 -> 1269

No release-APK behavior change (androidTest artifacts are not shipped).

Usage: python3 113_warp_key_repository.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 113 FAIL: src root not found: {SRC}")

chg = [0]

def replace_exact(s, old, new, expected, label, box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(f"PATCH 113 FAIL [{label}]: expected {expected} occurrence(s), found {n}")
    box[0] += n
    return s.replace(old, new)

def write_if_changed(path, content, label):
    if os.path.exists(path) and open(path, encoding="utf-8").read() == content:
        print(f"  {label}: unchanged (idempotent)")
        return 0
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(content)
    print(f"  {label}: written")
    return 1

created = 0
WARP_DIR = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "warp")
TEST_DIR = os.path.join(SRC, "TMessagesProj", "src", "androidTest", "java", "org", "telegram", "umbra", "warp")

# ============================ 1) UmbraWarpKeyRepository.java ============================
UMBRA_KEY_REPO = r'''package org.telegram.umbra.warp;

import android.content.Context;
import android.content.SharedPreferences;

import org.amnezia.awg.crypto.KeyFormatException;

/**
 * UmbraWarpKeyRepository — patch 113 (Phase C.2, slice 3). Persists the WARP
 * interface private key at rest and reloads it, deriving the public key on read.
 *
 * Storage: a dedicated SharedPreferences file that holds ONLY the AES-GCM envelope
 * produced by UmbraWarpKeyStore (never the raw private key). On first use the
 * key pair is generated (UmbraWarpKeyManager), the private key encrypted and
 * stored; subsequent calls decrypt the envelope and re-derive the public key.
 *
 * No networking. Stored values are opaque without the AndroidKeyStore-held master
 * key. If a stored envelope cannot be opened (KeyStore reset / corruption) it is
 * transparently discarded and a fresh key pair is generated.
 */
public final class UmbraWarpKeyRepository {

    private static final String PREFS = "umbra_warp_keys";
    private static final String KEY_PRIVATE_ENVELOPE = "warp_priv_envelope_v1";

    private UmbraWarpKeyRepository() {}

    private static SharedPreferences prefs(final Context ctx) {
        return ctx.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    /** True if a stored private-key envelope exists. */
    public static boolean hasKeys(final Context ctx) {
        return prefs(ctx).contains(KEY_PRIVATE_ENVELOPE);
    }

    /**
     * Return the persisted key pair, generating and persisting a fresh one on
     * first use (or if the stored envelope is unreadable). Returns null only if a
     * fresh private key cannot be sealed by the AndroidKeyStore, in which case the
     * caller decides on a fallback.
     *
     * @param ctx any Context (application context is used internally)
     * @return the persisted or freshly generated {@link UmbraWarpKeyManager.WarpKeys}
     */
    public static UmbraWarpKeyManager.WarpKeys getOrCreate(final Context ctx) {
        final SharedPreferences p = prefs(ctx);
        final String stored = p.getString(KEY_PRIVATE_ENVELOPE, null);
        if (stored != null) {
            final String priv = UmbraWarpKeyStore.decrypt(stored);
            if (priv != null) {
                try {
                    return UmbraWarpKeyManager.fromPrivateKeyBase64(priv);
                } catch (final KeyFormatException e) {
                    // stored value corrupt -> fall through to regenerate
                }
            }
            // decrypt/parse failed -> drop the bad entry and regenerate below
        }
        final UmbraWarpKeyManager.WarpKeys keys = UmbraWarpKeyManager.generate();
        final String envelope = UmbraWarpKeyStore.encrypt(keys.privateKeyBase64);
        if (envelope == null) {
            return null; // AndroidKeyStore unavailable; caller decides fallback
        }
        p.edit().putString(KEY_PRIVATE_ENVELOPE, envelope).apply();
        return keys;
    }

    /** Delete any stored key material (e.g. on user reset). */
    public static void clear(final Context ctx) {
        prefs(ctx).edit().remove(KEY_PRIVATE_ENVELOPE).apply();
    }
}
'''
created += write_if_changed(os.path.join(WARP_DIR, "UmbraWarpKeyRepository.java"), UMBRA_KEY_REPO, "UmbraWarpKeyRepository.java")

# ============================ 2) extend the androidTest (patch 111/112 file) ============================
TEST_FILE = os.path.join(TEST_DIR, "UmbraAwgConfigParseTest.java")
if not os.path.isfile(TEST_FILE):
    raise SystemExit(f"PATCH 113 FAIL: expected androidTest file missing: {TEST_FILE}")
ts = open(TEST_FILE, encoding="utf-8").read()
tchg = [0]

# 2a) Context + InstrumentationRegistry imports
if "import androidx.test.platform.app.InstrumentationRegistry;" not in ts:
    ts = replace_exact(
        ts,
        "import androidx.test.ext.junit.runners.AndroidJUnit4;\n",
        "import android.content.Context;\n\n"
        "import androidx.test.ext.junit.runners.AndroidJUnit4;\n"
        "import androidx.test.platform.app.InstrumentationRegistry;\n",
        1, "context imports", tchg)
    print("  test: Context + InstrumentationRegistry imports added")
else:
    print("  test: Context imports already present (idempotent)")

# 2b) append UmbraWarpKeyRepository test before the class closing brace
if "keyRepository_getOrCreate_persistsReloadsAndClears" not in ts:
    OLD_TAIL = (
        '        assertFalse("null must not validate",\n'
        '                UmbraWarpKeyManager.isValidBase64Key(null));\n'
        '    }\n'
        '}\n'
    )
    NEW_TAIL = (
        '        assertFalse("null must not validate",\n'
        '                UmbraWarpKeyManager.isValidBase64Key(null));\n'
        '    }\n'
        '\n'
        '    // --- patch 113 (Phase C.2, slice 3): UmbraWarpKeyRepository on-device persistence ---\n'
        '\n'
        '    @Test\n'
        '    public void keyRepository_getOrCreate_persistsReloadsAndClears() {\n'
        '        final Context ctx = InstrumentationRegistry.getInstrumentation().getTargetContext();\n'
        '        UmbraWarpKeyRepository.clear(ctx);\n'
        '        final UmbraWarpKeyManager.WarpKeys first = UmbraWarpKeyRepository.getOrCreate(ctx);\n'
        '        assertNotNull("first getOrCreate must return keys (AndroidKeyStore available on device)", first);\n'
        '        assertTrue("keys must be persisted after first getOrCreate", UmbraWarpKeyRepository.hasKeys(ctx));\n'
        '        final UmbraWarpKeyManager.WarpKeys second = UmbraWarpKeyRepository.getOrCreate(ctx);\n'
        '        assertNotNull("reload must return keys", second);\n'
        '        assertEquals("reload must yield the same private key", first.privateKeyBase64, second.privateKeyBase64);\n'
        '        assertEquals("reload must yield the same public key", first.publicKeyBase64, second.publicKeyBase64);\n'
        '        UmbraWarpKeyRepository.clear(ctx);\n'
        '        assertFalse("clear must remove stored keys", UmbraWarpKeyRepository.hasKeys(ctx));\n'
        '    }\n'
        '}\n'
    )
    ts = replace_exact(ts, OLD_TAIL, NEW_TAIL, 1, "keyRepository test", tchg)
    print("  test: UmbraWarpKeyRepository test added")
else:
    print("  test: UmbraWarpKeyRepository test already present (idempotent)")

open(TEST_FILE, "w", encoding="utf-8").write(ts)

EXPECTED_TEST_EDITS = 2
if tchg[0] not in (0, EXPECTED_TEST_EDITS):
    raise SystemExit(f"PATCH 113 FAIL: expected {EXPECTED_TEST_EDITS} test edit(s), applied {tchg[0]}")

# ============================ 3) build.gradle: verCode 1268 -> 1269 ============================
BG = os.path.join(SRC, "TMessagesProj", "build.gradle")
if not os.path.isfile(BG):
    raise SystemExit(f"PATCH 113 FAIL: build.gradle not found at {BG}")
bs = open(BG, encoding="utf-8").read()
if "def verCode = 1268" in bs:
    bs = replace_exact(bs, "def verCode = 1268", "def verCode = 1269", 1, "verCode 1268->1269", chg)
    open(BG, "w", encoding="utf-8").write(bs)
    print("  build.gradle: verCode 1268 -> 1269")
elif "def verCode = 1269" in bs:
    print("  build.gradle: verCode already 1269 (idempotent)")
else:
    raise SystemExit("PATCH 113 FAIL: verCode anchor not found (expected 'def verCode = 1268' or 1269)")

EXPECTED_GRADLE_EDITS = 1
if chg[0] not in (0, EXPECTED_GRADLE_EDITS):
    raise SystemExit(f"PATCH 113 FAIL: expected {EXPECTED_GRADLE_EDITS} gradle edit, applied {chg[0]}")

print(f"\n113_warp_key_repository: {created} file(s) written, {tchg[0]} test edit(s), {chg[0]} gradle edit(s).")
print("  org.telegram.umbra.warp: UmbraWarpKeyRepository (SharedPreferences + AES-GCM envelope; getOrCreate/hasKeys/clear).")
print("  androidTest: +1 UmbraWarpKeyRepository device test (persist/reload/clear under the active v9.0 gate).")
print("  build.gradle: verCode 1269.")
