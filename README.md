# tg-fork-buildkit

Companion repo for building a personal, privacy-first Telegram client fork on top
of **NagramX** (TG 12.8.1, GPL-3.0; merges AyuGram + exteraGram + Cherrygram
features: ghost mode, anti-delete/anti-recall, local premium).

> ## Verification status (READ THIS)
>
> Nothing here has been compiled yet. STEP 0 buildkit is ready locally but
> **NOT pushed** — NagramX requires your own `TELEGRAM_APP_ID`/`TELEGRAM_APP_HASH`
> (no safe built-in pair). Builds run on GitHub Actions (`ubuntu-latest`).
> The authoring sandbox physically cannot host a native Android build
> (4 GB RAM, no NDK). This was measured, not assumed.
>
> Per the ground rules: a feature is "done" only after it compiles and you
> confirm install + login on device. Everything is `[UNVERIFIED]` until then.

## Repo layout

```
telegram-buildkit/
├── README.md
├── STEP0_BASELINE.md          ← THE cookbook (start here) — has the API-key blocker
├── CHECKPOINT_STEP0.md        ← report-back template
├── API_KEYS · keystore.properties.example · fork.meta
├── .github/workflows/build.yml ← CI (PRIMARY build path; live-reads toolchain)
├── scripts/
│   ├── 00-gen-keystore.sh         ← local + CI keystore gen
│   ├── 10-clone-base.sh           ← clones NagramX @ live dev tip (no hardcoded SHA)
│   ├── 15-install-keystore.sh     ← drops keystore + signing props (NO source patch)
│   ├── 20-apply-api-keys.sh       ← writes TELEGRAM_APP_ID/HASH to local.properties
│   ├── 30-build-arm64-release.sh  ← NATIVE_TARGET=arm64-v8a assembleRelease
│   ├── 31-build-afat-release.sh   ← all-ABIs assembleRelease
│   └── 40-install-adb.sh          ← adb install
├── patches/  step0 p1 p2 p3 (stubs) + README (L0–L6 layering)
└── docs/     PLAN.md · ARCHITECTURE.md
```

## Fork pin (`fork.meta`)

```
FORK_URL=https://github.com/risin42/NagramX.git
FORK_BRANCH=dev    # LIVE tip — not pinned to a SHA; CI records the resolved SHA
```

Toolchain is NOT hardcoded — CI parses AGP/compileSdk/ndkVersion/JDK/Gradle from
the freshly cloned tree and installs exactly those. Robust to upstream bumps.

## ⛔ STEP 0 blocker: API keys required

NagramX has no safe built-in `api_id`/`api_hash` (the fallback id=6 is
Telegram's public sample id — ToS-violating). You must provide your own:

1. Get them from https://my.telegram.org/auth → API Development Tools
2. Set as repo secrets in https://github.com/halllonns93721/MyForkTelegram/settings/secrets/actions:
   - `TELEGRAM_APP_ID` = your numeric api_id
   - `TELEGRAM_APP_HASH` = your api_hash string
3. (Optional, for stable signing) Set `TG_KS_BASE64` / `TG_KS_PASS` / `TG_KS_ALIAS` / `TG_KEY_PASS`. See `STEP0_BASELINE.md`.
4. Tell me "secrets set" — I push + trigger CI.

See `STEP0_BASELINE.md` for the full cookbook.

## Ground rules honored

- Privacy-first: no telemetry/analytics; no private data to any third-party cloud.
- License: NagramX is GPL-3.0 (your plan said GPLv2; NagramX is the closest
  actively-maintained open base with the features you want. If GPLv2 is a hard
  requirement, we'd have to drop to Cherrygram (GPL-2.0, TG 12.5.1) — say so).
- Deep features (ghost mode, deleted history, decoy, tunnel) = native patches.
- Every feature modular and independently toggleable.
- Never report done unless compiled; flag anything unverified.

## Note on Chaquopy / Python plugin engine (deferred)

NagramX does NOT ship Chaquopy. No public repo does — the current exteraGram's
engine is closed-source (APK-only via `@exterareleases`). P3 AI-via-plugin will
need a separate "STEP 0.5: port Chaquopy" task. **Deferred — do not act now.**
