# tg-fork-buildkit

Companion repo for building a personal, privacy-first Telegram client fork on top
of **AyuGram4A** (= exteraGram + Chaquopy Python Plugins Engine).

> ## Verification status (READ THIS)
>
> **Nothing in this repository has been compiled by the author.** This is a
> build *cookbook* + patch set + server/plugin scaffolding. You run the actual
> `./gradlew assembleAfatRelease` on **your** build machine and install the APK
> on **your** Android 14 device. Every file that has not been compile-verified
> is tagged `[UNVERIFIED]` where relevant.
>
> Per the project ground rules: a feature is "done" only after it compiles and
> you confirm install + login on device.

## What this repo contains

```
telegram-buildkit/
├── README.md                  ← you are here
├── STEP0_BASELINE.md          ← THE cookbook for STEP 0 (start here)
├── CHECKPOINT_STEP0.md        ← what to verify + report back at the checkpoint
├── API_KEYS                   ← template; real values gitignored
├── keystore.properties.example
├── .gitignore
├── build/
│   └── signing.gradle         ← minimal signing config, apply-from'd into fork [UNVERIFIED]
├── scripts/
│   ├── 00-gen-keystore.sh
│   ├── 10-clone-base.sh
│   ├── 15-apply-signing-patch.sh
│   ├── 20-apply-api-keys.sh   ← use LATER when you get your own keys
│   ├── 30-build-arm64-release.sh   ← fast smoke build
│   ├── 31-build-afat-release.sh    ← milestone APK (your exact command)
│   └── 40-install-adb.sh
├── patches/
│   ├── README.md              ← patch naming + layer order
│   ├── step0/                 ← STEP 0 patches (signing only)
│   └── p1/ p2/ p3/            ← future milestones (stubs)
└── docs/
    ├── PLAN.md                ← confirmed milestone plan + corrections
    └── ARCHITECTURE.md        ← patch layering, P2 tunnel design, P3 AI design
```

## Quickstart (STEP 0 only)

1. Read `STEP0_BASELINE.md` end to end.
2. `scripts/00-gen-keystore.sh`
3. `scripts/10-clone-base.sh ../extera-src`
4. `scripts/15-apply-signing-patch.sh ../extera-src`
5. `scripts/30-build-arm64-release.sh ../extera-src`  (smoke test, ~6 min)
6. `scripts/31-build-afat-release.sh ../extera-src`   (milestone APK)
7. `scripts/40-install-adb.sh ../extera-src`           (install on device)
8. Log in with your own account. Confirm plugin engine enabled.
9. Fill in `CHECKPOINT_STEP0.md` and report back.

## Ground rules honored

- Privacy-first: no telemetry/analytics; no private data to any third-party cloud.
- GPLv2: no proprietary components.
- Deep features (ghost mode, deleted history, decoy, tunnel) = native patches,
  not Python plugins.
- Every feature modular and independently toggleable.
