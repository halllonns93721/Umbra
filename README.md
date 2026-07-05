# tg-fork-buildkit

Companion repo for building a personal, privacy-first Telegram client fork on top
of **AyuGram4A** (= exteraGram + Chaquopy Python Plugins Engine).

> ## Verification status (READ THIS)
>
> Nothing here has been compiled by the author yet. STEP 0 is delivered as a
> **CI cookbook + patch scaffolding**. Builds run on GitHub Actions
> (`ubuntu-latest`: 4 core / 16 GB / 14 GB) — the authoring sandbox physically
> cannot host a native Android build (4 GB RAM, no NDK, JDK 21 not 17). This
> was measured, not assumed.
>
> Per the ground rules: a feature is "done" only after it compiles and you
> confirm install + login on device. Everything is `[UNVERIFIED]` until then.

## Repo layout

```
telegram-buildkit/
├── README.md
├── STEP0_BASELINE.md          ← THE cookbook (start here)
├── CHECKPOINT_STEP0.md        ← report-back template
├── API_KEYS · keystore.properties.example · fork.meta
├── .github/workflows/build.yml ← CI (PRIMARY build path)
├── scripts/
│   ├── 00-gen-keystore.sh         ← local + CI keystore gen (interactive / env)
│   ├── 10-clone-base.sh           ← clones AyuGram4A at fork.meta pin
│   ├── 15-install-keystore.sh     ← drops keystore + local.properties (NO source patch)
│   ├── 20-apply-api-keys.sh       ← swap APP_ID/APP_HASH (later)
│   ├── 30-build-arm64-release.sh  ← local smoke build
│   ├── 31-build-afat-release.sh   ← local milestone build
│   └── 40-install-adb.sh          ← adb install
├── patches/  step0 p1 p2 p3 (stubs) + README (L0–L6 layering)
└── docs/     PLAN.md · ARCHITECTURE.md
```

## Fork pin (`fork.meta`)

```
FORK_URL=https://github.com/AyuGram/AyuGram4A.git
FORK_BRANCH=rewrite
FORK_SHA=7013145676d36d82ee13c02a89f72097b7490dcd
```
Toolchain at that SHA: AGP 7.4.2 / Gradle 7.5.1 / compileSdk 33 / NDK 21.4.7075529 / JDK 17.

> ⚠️ AyuGram4A `pushed_at = 2023-09-11` on GitHub. Pin is older than the
> "12.8.1+" baseline mentioned in the plan. We build as-is for STEP 0 and
> rebase forward if needed. Flagged, not hidden.

## Quickstart (STEP 0, CI path)

1. Push this repo to `https://github.com/halllonns93721/MyForkTelegram.git`.
2. (Optional, recommended) Set repo secrets `TG_KS_BASE64` / `TG_KS_PASS` /
   `TG_KEY_PASS` / `TG_KS_ALIAS` for stable signing.
3. Push tag `step0-arm64-1` → CI builds + publishes a signed Arm64 release APK
   as a GitHub Release.
4. Download APK, install on Android 14, log in with your account, enable the
   AyuGram Python Plugins Engine.
5. Fill `CHECKPOINT_STEP0.md`, send back.

See `STEP0_BASELINE.md` for the full cookbook (CI + local paths).

## Ground rules honored

- Privacy-first: no telemetry/analytics; no private data to any third-party cloud.
- GPLv2: no proprietary components.
- Deep features (ghost mode, deleted history, decoy, tunnel) = native patches.
- Every feature modular and independently toggleable.
- Never report done unless compiled; flag anything unverified.
