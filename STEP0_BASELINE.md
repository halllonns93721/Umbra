# STEP 0 — Working Baseline Build (NagramX)

**Goal:** a clean, signed, installable APK of NagramX (TG 12.8.1, GPL-3.0) that
logs in on Android 14. **No new features yet.**

**Base:** `risin42/NagramX` @ live tip of branch `dev`. SHA recorded at build time.

**Status:** `[UNVERIFIED]` — buildkit ready locally; **NOT pushed** because NagramX
requires your own `TELEGRAM_APP_ID`/`TELEGRAM_APP_HASH` (no safe built-in pair).

---

## ⛔ Blocker: API keys required

NagramX's `TMessagesProj/build.gradle` (lines 88–94) falls back to `appId = '6'`
(Telegram's public sample api_id) if you don't supply your own. Using id 6 in
production violates Telegram ToS and gets rate-limited/banned. Your own ground
rule says "do NOT commit placeholder keys." So:

**You must provide `TELEGRAM_APP_ID` + `TELEGRAM_APP_HASH` before CI can build.**

Get them from https://my.telegram.org/auth → API Development Tools. If
my.telegram.org is failing for you (you mentioned this earlier), see
`API_KEYS` for workarounds.

Two ways to provide them (pick one):

### Option A — self-serve repo secrets (recommended; keys never touch chat)
1. Go to https://github.com/halllonns93721/MyForkTelegram/settings/secrets/actions
2. Add repo secret `TELEGRAM_APP_ID` = your numeric api_id
3. Add repo secret `TELEGRAM_APP_HASH` = your api_hash string
4. (Optional, for stable signing) Add `TG_KS_BASE64` / `TG_KS_PASS` / `TG_KS_ALIAS` / `TG_KEY_PASS` — see "Stable signing" below.
5. Tell me "secrets set" — I push the buildkit + trigger CI.

### Option B — paste keys in chat (faster; keys pass through chat)
Paste `TELEGRAM_APP_ID` + `TELEGRAM_APP_HASH`. I set them as repo secrets via
the GitHub API (using your PAT), then push + trigger. Keys end up in the same
repo secrets as Option A; they are NOT committed to the repo.

---

## Toolchain (live-read by CI — nothing hardcoded)

CI parses these from the freshly cloned tree and installs exactly them:

| Component | Value (at probe time 2026-07-05) |
|-----------|---------------------------------|
| TG version | 12.8.1 |
| AGP | 9.2.1 |
| Gradle | 9.6.0 |
| compileSdk / buildTools | 36 / 36.0.0 |
| ndkVersion | 27.2.12479018 (NDK r27b) |
| minSdk / targetSdk | 27 / 36 |
| JDK | 21 (NOT 17) |
| CMake | 3.31.6+ |
| Build cmd | `NATIVE_TARGET=arm64-v8a ./gradlew TMessagesProj:assembleRelease` |
| APK glob | `TMessagesProj/build/outputs/apk/release/*arm64-v8a*.apk` |
| Package | `nu.gpu.nagram` / `nu.gpu.nagramx` |

---

## Signing (zero source patches)

NagramX reads signing creds from `local.properties` and ships a 2726 B
placeholder `TMessagesProj/release.keystore`. STEP 0 signing needs **zero
source edits**:

| `local.properties` key | Purpose |
|------------------------|---------|
| `KEYSTORE_PASS` | keystore password |
| `ALIAS_NAME` | key alias |
| `ALIAS_PASS` | key password |
| `TELEGRAM_APP_ID` | your api_id |
| `TELEGRAM_APP_HASH` | your api_hash |
| `sdk.dir` | Android SDK path (CI sets this) |

- `scripts/00-gen-keystore.sh` → generates `tgfork.jks` + `keystore.properties` + `local.properties.fragment`.
- `scripts/15-install-keystore.sh <extera-src>` → copies our keystore over the placeholder `TMessagesProj/release.keystore`, merges `KEYSTORE_PASS`/`ALIAS_NAME`/`ALIAS_PASS` + `sdk.dir` into `local.properties`.

### Stable signing (optional, recommended before P1)
Without `TG_KS_BASE64` secret, CI generates an **ephemeral** keystore per run —
fine for a first install, but you can't "upgrade" over a differently-signed
prior install. For stable signing, generate the keystore locally once and set
these repo secrets:
```bash
# On your local machine:
cd telegram-buildkit
bash scripts/00-gen-keystore.sh
# Now set these 4 repo secrets from keystore.properties:
#   TG_KS_BASE64 = base64 < ~/.android/tg-fork-keystore/tgfork.jks
#   TG_KS_PASS   = (keystore password you entered)
#   TG_KS_ALIAS  = tgfork  (or whatever alias you chose)
#   TG_KEY_PASS  = (key password you entered)
base64 -w0 < ~/.android/tg-fork-keystore/tgfork.jks  # paste this as TG_KS_BASE64
```

---

## Build path: GitHub Actions CI (primary)

The authoring sandbox (4 GB RAM, no NDK, JDK 21 mismatch on host) physically
cannot host a native NagramX build. CI is the primary path.

### What happens when you say "go"
1. I `git remote add origin https://github.com/halllonns93721/MyForkTelegram.git`
2. `git branch -M main && git push -u origin main` — pushes buildkit + workflow.
3. Push to `main` triggers CI automatically: builds arm64-v8a release, uploads
   APK as an Actions artifact (30-day retention).
4. For a downloadable Release APK, I tag `step0-arm64-1` and push it → CI
   creates a GitHub Release with the signed APK attached.
5. I report: CI run URL, resolved NagramX SHA, build-log summary, APK link.

### Watch the run
- Actions tab → "Build" workflow. ~20–40 min for arm64-v8a release.
- "Verify signing" step prints `Verified using v1/v2/v3 scheme: true`.
- Artifact download: scroll to bottom of the run → "Artifacts".

---

## Path B — Local build (your machine, optional)

If you want to build locally (≥16 GB RAM Linux box), the scripts work the same:

```bash
cd telegram-buildkit
bash scripts/00-gen-keystore.sh
bash scripts/10-clone-base.sh ../extera-src         # clones NagramX @ live dev tip
bash scripts/15-install-keystore.sh ../extera-src
# Create API_KEYS.local with TELEGRAM_APP_ID/HASH, then:
cp API_KEYS API_KEYS.local; $EDITOR API_KEYS.local
bash scripts/20-apply-api-keys.sh ../extera-src
bash scripts/30-build-arm64-release.sh ../extera-src # arm64-v8a, ~20-40 min
```

---

## On-device verification (you do this — I cannot)

1. Open the app. Launcher label/icon = NagramX (NOT official Telegram) —
   installs side-by-side. Package: `nu.gpu.nagram` / `nu.gpu.nagramx`.
2. Log in with **your own** account.
3. Confirm AyuGram-inherited features are present (ghost mode, anti-delete,
   local premium) — NagramX merges these already.
4. Send + receive a test message.
5. No crash, no "bad request" loop, no SMS-code storms.

> **Note on Chaquopy/Python plugin engine:** NagramX does NOT ship the Chaquopy
> engine (no public repo does — the current exteraGram's engine is closed-source,
> APK-only via `@exterareleases`). P3 AI-via-plugin will need a separate
> "STEP 0.5: port Chaquopy" task before P3. **Deferred — do not act on this now.**

---

## Checkpoint — report back

Fill in `CHECKPOINT_STEP0.md`. I will not start P1 until you confirm:
- [ ] arm64-v8a release APK built (CI)
- [ ] `apksigner verify --verbose` shows v1/v2/v3 true
- [ ] Installed on Android 14
- [ ] Logged in with your account
- [ ] AyuGram-inherited features present (ghost mode, anti-delete, local premium)
- [ ] Resolved NagramX SHA recorded

Then we begin **P1 — Unique Fork** (the unique differentiators on top of the
inherited AyuGram/exteraGram/Cherrygram features NagramX already has).
