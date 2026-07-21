# Evidence table (v8.7 E1 — generated from real build/audit data)

| Claim | Status | Evidence (path + verbatim quote / cmd+output) | Artifact identity |
|---|---|---|---|
| compile-gate ran and outcome | CONFIRMED | build.yml step id=compile-gate; steps.compile-gate.outcome = success | fd86bcb3ba462a4b9359acaf10f356dee4f9ce14@halllonns93721/MyForkTelegram |
| build commit | CONFIRMED | git rev-parse HEAD = fd86bcb3ba462a4b9359acaf10f356dee4f9ce14 (short fd86bcb) | fd86bcb@halllonns93721/MyForkTelegram |
| versionCode | CONFIRMED | TMessagesProj/build.gradle: def verCode = 1265 | fd86bcb3ba462a4b9359acaf10f356dee4f9ce14@halllonns93721/MyForkTelegram |
| versionName | CONFIRMED | gradle.properties: APP_VERSION_NAME = 12.9.0 | fd86bcb3ba462a4b9359acaf10f356dee4f9ce14@halllonns93721/MyForkTelegram |
| APK sha256 | CONFIRMED | sha256sum TMessagesProj/build/outputs/apk/release/NagramX-v12.9.0(1265)-arm64-v8a.apk = 6d51127317f0e0aac36140fa4ff3b11cdce90554765b310c6b3d82214a9cb00e (size 60232940 bytes) | sha256 6d51127317f0e0aac36140fa4ff3b11cdce90554765b310c6b3d82214a9cb00e |
| APK signed v2 + Umbra cert | CONFIRMED | apksigner verify --verbose $APK: Verified using v2 scheme = true; cert SHA-256 = 49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb (proof/apksigner_aapt_proof.txt) | sha256 49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb |
| evidence-gate wired (continue-on-error removed, §7-exclusion restored) | CONFIRMED | build.yml: id=evidence-gate, if: steps.compile-gate.outcome == 'success' (no continue-on-error); §7-increment if: failure() && compile-gate=='success' && evidence-gate!='failure' | fd86bcb3ba462a4b9359acaf10f356dee4f9ce14@halllonns93721/MyForkTelegram |
| AWG AAR (amneziawg-android-2.3.7.aar) sha256 pin | CONFIRMED | ci/umbra_verify_awg_aar.sh gate: sha256sum $AAR = b08c96190d34244626cad1db79618f1658481974a829a2c42527d7a6989c3429 (size 13107807 bytes) == pinned value; PIN_OK | sha256 b08c96190d34244626cad1db79618f1658481974a829a2c42527d7a6989c3429 |
