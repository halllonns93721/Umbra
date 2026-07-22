# tg-fork-buildkit (Umbra)

Companion repo for building a personal, privacy-first Telegram client fork on top
of **NagramX** (TG 12.8.1, GPL-3.0; merges AyuGram + exteraGram + Cherrygram
features: ghost mode, anti-delete/anti-recall, local premium).

> ## Verification status (READ THIS)
>
> ACTIVE fork with many green builds. Base = NagramX (TG 12.8.1) pinned via
> `fork.meta` (FORK_SHA `80c60404`), package `one.umbra.app`, versionName 12.9.0.
> Builds run on a **self-hosted** GitHub Actions runner (WSL, `umbra-builder`) —
> not `ubuntu-latest`. You still must provide your own `TELEGRAM_APP_ID` /
> `TELEGRAM_APP_HASH` repo secrets (NagramX has no safe built-in pair).
>
> Delivered so far (all forward-committed on `rebrand/umbra`): App Lock, Peer
> View History, background / keep-alive hardening, the INFRA report + evidence
> gates (v8.7), and Auto-Bypass Phase A/B/C.1 (AmneziaWG AAR engine + WARP config
> scaffold, patch 110, verCode 1266).
>
> Ground rule still holds: a feature is "done" only after it compiles AND is
> confirmed on the real device (Tecno Pova 5). CI-green alone is NOT proof —
> trust the signed bundle bytes.

## Repo layout

```
telegram-buildkit/
├── README.md
├── STEP0_BASELINE.md          ← THE cookbook (start here) — has the API-key blocker
├── CHECKPOINT_STEP0.md        ← report-back template
├── API_KEYS · keystore.properties.example · fork.meta
├── AGENTS.md                  ← repo constitution (auto-loaded every run)
├── .github/workflows/build.yml ← CI (PRIMARY build path; live-reads toolchain)
├── ci/                         ← report/evidence gates, audit + selftest, sha256 pin
├── scripts/                    ← keystore gen/install, clone, api-keys, build, adb
├── patches/  rebrand/NNN_slug.py + apply_all.sh (LAST patch wins)
└── docs/     PLAN.md · ARCHITECTURE.md
```

## Fork pin (`fork.meta`)

```
FORK_URL=https://github.com/risin42/NagramX.git
FORK_BRANCH=dev
FORK_SHA=80c60404   # PINNED — CI checks out this exact SHA (frozen versionName 12.9.0)
```

Toolchain is NOT hardcoded — CI parses AGP/compileSdk/ndkVersion/JDK/Gradle from
the cloned tree and uses exactly those. Robust to upstream bumps.

## ⛔ API keys required

NagramX has no safe built-in `api_id`/`api_hash` (the fallback id=6 is
Telegram's public sample id — ToS-violating). Provide your own:

1. Get them from https://my.telegram.org/auth → API Development Tools
2. Set as repo secrets in Settings → Secrets and variables → Actions:
   - `TELEGRAM_APP_ID` = your numeric api_id
   - `TELEGRAM_APP_HASH` = your api_hash string
3. (Optional, for stable signing) Set `TG_KS_BASE64` / `TG_KS_PASS` / `TG_KS_ALIAS` / `TG_KEY_PASS`. See `STEP0_BASELINE.md`.

The committed `API_KEYS` file is a placeholder template only (no real values);
real values go in the gitignored `API_KEYS.local` or the repo secrets above.

## Ground rules honored

- Privacy-first: no telemetry/analytics; no private data to any third-party cloud.
- License: NagramX is GPL-3.0.
- Deep features (ghost mode, deleted history, decoy, tunnel) = native patches.
- Every feature modular and independently toggleable.
- Never report done unless compiled + device-confirmed; flag anything unverified.

## Note on Chaquopy / Python plugin engine (deferred)

NagramX does NOT ship Chaquopy. P3 AI-via-plugin will need a separate
"port Chaquopy" task. **Deferred — do not act now.**
