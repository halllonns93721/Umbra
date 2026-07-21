# Evidence table (v8.7 E1 — generated from real build/audit data)

| Claim | Status | Evidence (path + verbatim quote / cmd+output) | Artifact identity |
|---|---|---|---|
| compile-gate ran and outcome | CONFIRMED | build.yml step id=compile-gate; steps.compile-gate.outcome = success | 50f6bb3b46bdc732d6555c3d821e0798b6e76dcc@halllonns93721/MyForkTelegram |
| build commit | CONFIRMED | git rev-parse HEAD = 50f6bb3b46bdc732d6555c3d821e0798b6e76dcc (short 50f6bb3) | 50f6bb3@halllonns93721/MyForkTelegram |
| versionCode | CONFIRMED | TMessagesProj/build.gradle: def verCode = 1265 | 50f6bb3b46bdc732d6555c3d821e0798b6e76dcc@halllonns93721/MyForkTelegram |
| versionName | CONFIRMED | gradle.properties: APP_VERSION_NAME = 12.9.0 | 50f6bb3b46bdc732d6555c3d821e0798b6e76dcc@halllonns93721/MyForkTelegram |
| APK sha256 | CONFIRMED | sha256sum TMessagesProj/build/outputs/apk/release/NagramX-v12.9.0(1265)-arm64-v8a.apk = e385b4bff8acfb72cce972f813daf75a40b23f1a79994dca1c85490ffeeada2c (size 60232844 bytes) | sha256 e385b4bff8acfb72cce972f813daf75a40b23f1a79994dca1c85490ffeeada2c |
| APK signed v2 + Umbra cert | CONFIRMED | apksigner verify --verbose $APK: Verified using v2 scheme = true; cert SHA-256 = 49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb (proof/apksigner_aapt_proof.txt) | sha256 49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb |
| evidence-gate wired (continue-on-error removed, §7-exclusion restored) | CONFIRMED | build.yml: id=evidence-gate, if: steps.compile-gate.outcome == 'success' (no continue-on-error); §7-increment if: failure() && compile-gate=='success' && evidence-gate!='failure' | 50f6bb3b46bdc732d6555c3d821e0798b6e76dcc@halllonns93721/MyForkTelegram |
