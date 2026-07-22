#!/usr/bin/env python3
"""
110_warp_config_scaffold.py — Phase C.1: WARP/AmneziaWG config scaffold (build-only).

CONTEXT:
  Phase C of the Umbra Auto-Bypass epic (on-device WARP self-registration).
  This is the DETERMINISTIC, compile-safe foundation slice (C.1). It adds NO
  networking, NO key generation, NO UI toggle, NO routing — only pure, testable
  building blocks that compile against the app + the Phase-B AAR already bundled
  by patch 109. The live pieces (keygen via the AAR crypto API, OkHttp Cloudflare
  registration, the androidTest harness + Config.parse instrumented test, and the
  mandatory settings toggle) land in patch 111 (Phase C.2) where they are
  device-verified together. Rationale: src/androidTest is absent and build.gradle
  has no testInstrumentationRunner, so a real instrumented test requires standing
  up the harness first — deferred to keep C.1 first-try green.

OBFUSCATION CONTRACT (AmneziaWG, for DIRECT Cloudflare-WARP peer compatibility):
  FIXED : H1=1 H2=2 H3=3 H4=4 ; S1=0 S2=0 S3=0 S4=0 ; I1..I5 OMITTED.
  RANDOM: Jc (3..10), Jmin, Jmax per install (Jmin < Jmax).
  Cloudflare WARP peer public key: bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo=
  AllowedIPs is intentionally NOT set here (split-tunnel scope = Phase D).

CREATES (main source only; written into the checked-out tree at apply time):
  - TMessagesProj/src/main/java/org/telegram/umbra/warp/UmbraWarpConfig.java
  - TMessagesProj/src/main/java/org/telegram/umbra/warp/UmbraWarpKeyStore.java
  - TMessagesProj/src/main/assets/umbra/warp_seed.conf   (REDACTED — no real keys)

EDITS:
  - TMessagesProj/build.gradle: verCode 1265 -> 1266.

Usage: python3 110_warp_config_scaffold.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 110 FAIL: src root not found: {SRC}")

chg = [0]

def replace_exact(s, old, new, expected, label, box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(f"PATCH 110 FAIL [{label}]: expected {expected} occurrence(s), found {n}")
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
ASSETS_DIR = os.path.join(SRC, "TMessagesProj", "src", "main", "assets", "umbra")

# ============================ 1) UmbraWarpConfig.java ============================
UMBRA_WARP_CONFIG = r'''package org.telegram.umbra.warp;

import java.util.Random;

/**
 * UmbraWarpConfig — patch 110 (Phase C.1). Pure-Java assembler for an AmneziaWG
 * .conf that targets the Cloudflare WARP peer directly.
 *
 * Obfuscation contract (FIXED for direct-WARP compatibility):
 *   H1=1 H2=2 H3=3 H4=4 ; S1=0 S2=0 S3=0 S4=0 ; I1..I5 omitted.
 *   Jc/Jmin/Jmax randomized per install (see randomJunk()).
 *
 * Does NO networking and NO key generation. It receives already-known key
 * material + assigned addresses (from the seed fallback in C.1, or from live
 * registration in C.2) and returns a .conf string. It deliberately does NOT set
 * AllowedIPs routing scope (split-tunnel is Phase D).
 */
public final class UmbraWarpConfig {

    /** Cloudflare WARP peer public key (stable, public value). */
    public static final String WARP_PEER_PUBLIC_KEY = "bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo=";
    /** Default Cloudflare WARP endpoint; pin by IP to avoid DNS. */
    public static final String WARP_DEFAULT_ENDPOINT = "162.159.192.1:2408";
    /** WARP interface MTU. */
    public static final int WARP_MTU = 1280;
    /** Keepalive to hold the NAT mapping. */
    public static final int WARP_KEEPALIVE = 25;

    private UmbraWarpConfig() {}

    /** Randomized AmneziaWG junk params (Jc, Jmin, Jmax), guaranteeing Jmin < Jmax. */
    public static final class JunkParams {
        public final int jc, jmin, jmax;
        public JunkParams(int jc, int jmin, int jmax) { this.jc = jc; this.jmin = jmin; this.jmax = jmax; }
    }

    /** Generate per-install randomized junk params within safe direct-WARP bounds. */
    public static JunkParams randomJunk() {
        Random r = new Random();
        int jc = 3 + r.nextInt(8);              // 3..10 junk packets
        int jmin = 8 + r.nextInt(25);           // 8..32
        int jmax = jmin + 16 + r.nextInt(48);   // jmin+16 .. jmin+63 (ensures jmin < jmax)
        return new JunkParams(jc, jmin, jmax);
    }

    /**
     * Assemble an AmneziaWG .conf string.
     *
     * @param privateKeyBase64 our interface private key (base64); required
     * @param addressV4        assigned v4 with CIDR, e.g. "172.16.0.2/32"
     * @param addressV6        assigned v6 with CIDR, or null to omit
     * @param dnsCsv           DNS servers CSV, or null to omit
     * @param endpoint         peer endpoint host:port (pin by IP); null uses the default
     * @param junk             randomized junk params; null generates fresh ones
     */
    public static String assemble(String privateKeyBase64,
                                  String addressV4,
                                  String addressV6,
                                  String dnsCsv,
                                  String endpoint,
                                  JunkParams junk) {
        if (privateKeyBase64 == null || privateKeyBase64.isEmpty()) {
            throw new IllegalArgumentException("privateKeyBase64 required");
        }
        if (junk == null) junk = randomJunk();
        String ep = (endpoint == null || endpoint.isEmpty()) ? WARP_DEFAULT_ENDPOINT : endpoint;
        StringBuilder addr = new StringBuilder();
        addr.append((addressV4 != null && !addressV4.isEmpty()) ? addressV4 : "172.16.0.2/32");
        if (addressV6 != null && !addressV6.isEmpty()) addr.append(", ").append(addressV6);

        StringBuilder sb = new StringBuilder();
        sb.append("[Interface]\n");
        sb.append("PrivateKey = ").append(privateKeyBase64).append("\n");
        sb.append("Address = ").append(addr).append("\n");
        if (dnsCsv != null && !dnsCsv.isEmpty()) sb.append("DNS = ").append(dnsCsv).append("\n");
        sb.append("MTU = ").append(WARP_MTU).append("\n");
        // AmneziaWG obfuscation — FIXED headers/sizes for direct-WARP compatibility.
        sb.append("Jc = ").append(junk.jc).append("\n");
        sb.append("Jmin = ").append(junk.jmin).append("\n");
        sb.append("Jmax = ").append(junk.jmax).append("\n");
        sb.append("S1 = 0\n");
        sb.append("S2 = 0\n");
        sb.append("S3 = 0\n");
        sb.append("S4 = 0\n");
        sb.append("H1 = 1\n");
        sb.append("H2 = 2\n");
        sb.append("H3 = 3\n");
        sb.append("H4 = 4\n");
        // I1..I5 intentionally omitted (direct-WARP compatibility).
        sb.append("\n[Peer]\n");
        sb.append("PublicKey = ").append(WARP_PEER_PUBLIC_KEY).append("\n");
        sb.append("Endpoint = ").append(ep).append("\n");
        sb.append("PersistentKeepalive = ").append(WARP_KEEPALIVE).append("\n");
        // NOTE: AllowedIPs deliberately NOT set here (split-tunnel scope = Phase D).
        return sb.toString();
    }
}
'''
created += write_if_changed(os.path.join(WARP_DIR, "UmbraWarpConfig.java"), UMBRA_WARP_CONFIG, "UmbraWarpConfig.java")

# ============================ 2) UmbraWarpKeyStore.java ============================
UMBRA_WARP_KEYSTORE = r'''package org.telegram.umbra.warp;

import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;

import java.security.KeyStore;

import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;

/**
 * UmbraWarpKeyStore — patch 110 (Phase C.1). Manual AndroidKeyStore + AES-GCM
 * envelope for at-rest secrets (the WARP private key + registration token are
 * stored here in Phase C.2). Deliberately avoids androidx.security:security-crypto
 * (alpha) and Tink — no new dependency.
 *
 * encrypt() output layout, then Base64(NO_WRAP):
 *   [1 byte iv-length][iv][ciphertext+GCM tag]
 */
public final class UmbraWarpKeyStore {

    private static final String ANDROID_KEYSTORE = "AndroidKeyStore";
    private static final String KEY_ALIAS = "umbra_warp_secret_v1";
    private static final String TRANSFORMATION = "AES/GCM/NoPadding";
    private static final int GCM_TAG_BITS = 128;

    private UmbraWarpKeyStore() {}

    private static SecretKey getOrCreateKey() throws Exception {
        KeyStore ks = KeyStore.getInstance(ANDROID_KEYSTORE);
        ks.load(null);
        if (ks.containsAlias(KEY_ALIAS)) {
            KeyStore.Entry entry = ks.getEntry(KEY_ALIAS, null);
            if (entry instanceof KeyStore.SecretKeyEntry) {
                return ((KeyStore.SecretKeyEntry) entry).getSecretKey();
            }
        }
        KeyGenerator kg = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, ANDROID_KEYSTORE);
        KeyGenParameterSpec spec = new KeyGenParameterSpec.Builder(KEY_ALIAS,
                KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256)
                .build();
        kg.init(spec);
        return kg.generateKey();
    }

    /** Encrypt a UTF-8 string; returns a Base64(NO_WRAP) envelope, or null on failure. */
    public static String encrypt(String plaintext) {
        if (plaintext == null) return null;
        try {
            Cipher cipher = Cipher.getInstance(TRANSFORMATION);
            cipher.init(Cipher.ENCRYPT_MODE, getOrCreateKey());
            byte[] iv = cipher.getIV();
            byte[] ct = cipher.doFinal(plaintext.getBytes("UTF-8"));
            byte[] out = new byte[1 + iv.length + ct.length];
            out[0] = (byte) iv.length;
            System.arraycopy(iv, 0, out, 1, iv.length);
            System.arraycopy(ct, 0, out, 1 + iv.length, ct.length);
            return Base64.encodeToString(out, Base64.NO_WRAP);
        } catch (Throwable t) {
            return null;
        }
    }

    /** Decrypt a Base64(NO_WRAP) envelope produced by encrypt(); returns null on failure. */
    public static String decrypt(String stored) {
        if (stored == null) return null;
        try {
            byte[] in = Base64.decode(stored, Base64.NO_WRAP);
            int ivLen = in[0] & 0xFF;
            byte[] iv = new byte[ivLen];
            System.arraycopy(in, 1, iv, 0, ivLen);
            byte[] ct = new byte[in.length - 1 - ivLen];
            System.arraycopy(in, 1 + ivLen, ct, 0, ct.length);
            Cipher cipher = Cipher.getInstance(TRANSFORMATION);
            cipher.init(Cipher.DECRYPT_MODE, getOrCreateKey(), new GCMParameterSpec(GCM_TAG_BITS, iv));
            return new String(cipher.doFinal(ct), "UTF-8");
        } catch (Throwable t) {
            return null;
        }
    }
}
'''
created += write_if_changed(os.path.join(WARP_DIR, "UmbraWarpKeyStore.java"), UMBRA_WARP_KEYSTORE, "UmbraWarpKeyStore.java")

# ============================ 3) warp_seed.conf (REDACTED) ============================
WARP_SEED = (
    "# Umbra WARP seed fallback (REDACTED TEMPLATE — patch 110 / Phase C.1)\n"
    "# Contains NO real keys. Structural fallback used only if on-device WARP\n"
    "# self-registration (Phase C.2) fails. Replace REDACTED_* at runtime with\n"
    "# generated/registered material. Do NOT commit real keys.\n"
    "[Interface]\n"
    "PrivateKey = REDACTED_PRIVATE_KEY_BASE64\n"
    "Address = 172.16.0.2/32\n"
    "MTU = 1280\n"
    "Jc = 4\n"
    "Jmin = 16\n"
    "Jmax = 64\n"
    "S1 = 0\n"
    "S2 = 0\n"
    "S3 = 0\n"
    "S4 = 0\n"
    "H1 = 1\n"
    "H2 = 2\n"
    "H3 = 3\n"
    "H4 = 4\n"
    "\n"
    "[Peer]\n"
    "PublicKey = bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo=\n"
    "Endpoint = 162.159.192.1:2408\n"
    "PersistentKeepalive = 25\n"
)
created += write_if_changed(os.path.join(ASSETS_DIR, "warp_seed.conf"), WARP_SEED, "assets/umbra/warp_seed.conf")

# ============================ 4) build.gradle: verCode 1265 -> 1266 ============================
BG = os.path.join(SRC, "TMessagesProj", "build.gradle")
if not os.path.isfile(BG):
    raise SystemExit(f"PATCH 110 FAIL: build.gradle not found at {BG}")
bs = open(BG, encoding="utf-8").read()
if "def verCode = 1265" in bs:
    bs = replace_exact(bs, "def verCode = 1265", "def verCode = 1266", 1, "verCode 1265->1266", chg)
    open(BG, "w", encoding="utf-8").write(bs)
    print("  build.gradle: verCode 1265 -> 1266")
elif "def verCode = 1266" in bs:
    print("  build.gradle: verCode already 1266 (idempotent)")
else:
    raise SystemExit("PATCH 110 FAIL: verCode anchor not found (expected 'def verCode = 1265' or 1266)")

EXPECTED_GRADLE_EDITS = 1
if chg[0] not in (0, EXPECTED_GRADLE_EDITS):
    raise SystemExit(f"PATCH 110 FAIL: expected {EXPECTED_GRADLE_EDITS} gradle edit, applied {chg[0]}")

print(f"\n110_warp_config_scaffold: {created} file(s) written, {chg[0]} gradle edit(s) (EXPECTED_GRADLE_EDITS={EXPECTED_GRADLE_EDITS}).")
print("  org.telegram.umbra.warp: UmbraWarpConfig (.conf assembler) + UmbraWarpKeyStore (AndroidKeyStore AES-GCM)")
print("  assets/umbra/warp_seed.conf: REDACTED fallback")
print("  build.gradle: verCode 1266")
print("  Phase C.1 scaffold applied. Keygen/registration/toggle/device-test -> patch 111 (Phase C.2).")
