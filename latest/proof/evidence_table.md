# Evidence table (v8.7 E1 — generated from real build/audit data)

| Claim | Status | Evidence (path + verbatim quote / cmd+output) | Artifact identity |
|---|---|---|---|
| compile-gate ran and outcome | CONFIRMED | build.yml step id=compile-gate; steps.compile-gate.outcome = success | 5df672c8c1b691a320bb94d68389ccf37f996be0@halllonns93721/MyForkTelegram |
| build commit | CONFIRMED | git rev-parse HEAD = 5df672c8c1b691a320bb94d68389ccf37f996be0 (short 5df672c) | 5df672c@halllonns93721/MyForkTelegram |
| versionCode | CONFIRMED | TMessagesProj/build.gradle: def verCode = 1266 | 5df672c8c1b691a320bb94d68389ccf37f996be0@halllonns93721/MyForkTelegram |
| versionName | CONFIRMED | gradle.properties: APP_VERSION_NAME = 12.9.0 | 5df672c8c1b691a320bb94d68389ccf37f996be0@halllonns93721/MyForkTelegram |
| APK sha256 | CONFIRMED | sha256sum TMessagesProj/build/outputs/apk/release/NagramX-v12.9.0(1266)-arm64-v8a.apk = b6c9387bdca530c62160877cfad4b631c9edf899363c6ec9bcf4b8af87a88bf7 (size 60233385 bytes) | sha256 b6c9387bdca530c62160877cfad4b631c9edf899363c6ec9bcf4b8af87a88bf7 |
| APK signed v2 + Umbra cert | CONFIRMED | apksigner verify --verbose $APK: Verified using v2 scheme = true; cert SHA-256 = 49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb (proof/apksigner_aapt_proof.txt) | sha256 49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb |
| evidence-gate wired (continue-on-error removed, §7-exclusion restored) | CONFIRMED | build.yml: id=evidence-gate, if: steps.compile-gate.outcome == 'success' (no continue-on-error); §7-increment if: failure() && compile-gate=='success' && evidence-gate!='failure' | 5df672c8c1b691a320bb94d68389ccf37f996be0@halllonns93721/MyForkTelegram |
| AWG AAR (amneziawg-android-2.3.7.aar) sha256 pin | CONFIRMED | ci/umbra_verify_awg_aar.sh gate: sha256sum $AAR = b08c96190d34244626cad1db79618f1658481974a829a2c42527d7a6989c3429 (size 13107807 bytes) == pinned value; PIN_OK | sha256 b08c96190d34244626cad1db79618f1658481974a829a2c42527d7a6989c3429 |
| AWG VpnService in merged manifest | CONFIRMED | aapt2 dump xmltree AndroidManifest.xml grep = org.amnezia.awg.backend.AbstractBackend VpnService + BIND_VPN_SERVICE (proof/awg_bytes_manifest.txt) | 5df672c8c1b691a320bb94d68389ccf37f996be0@halllonns93721/MyForkTelegram |
| AWG native .so present (libam-go/libam/libam-quick, arm64-v8a) | CONFIRMED | unzip -l grep lib = libam-go.so + libam.so + libam-quick.so under lib/arm64-v8a (proof/awg_bytes_so.txt) | sha256 b6c9387bdca530c62160877cfad4b631c9edf899363c6ec9bcf4b8af87a88bf7 |
| AWG .so 16KB-aligned (LOAD align=0x4000) | UNVERIFIED | llvm-readelf unavailable or APK missing; alignment not checked | sha256 b6c9387bdca530c62160877cfad4b631c9edf899363c6ec9bcf4b8af87a88bf7 |
| org.amnezia classes present in dex | CONFIRMED | apkanalyzer dex packages grep = org.amnezia package present in classes.dex (proof/awg_bytes_dex.txt) | 5df672c8c1b691a320bb94d68389ccf37f996be0@halllonns93721/MyForkTelegram |
