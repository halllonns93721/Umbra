# STEP 0 — Working Baseline Build

**Goal:** a clean, signed, installable APK of AyuGram4A (= exteraGram + Chaquopy)
that logs in on Android 14, with the Python Plugins Engine enabled. **No new
features yet.**

**Status:** `[UNVERIFIED]` — not yet built. Two paths to a build:

| Path | Where | Status |
|------|-------|--------|
| **A. GitHub Actions CI** (PRIMARY) | `.github/workflows/build.yml` on `ubuntu-latest` (4 core / 16 GB / 14 GB) | Ready to run; needs push to your GitHub repo |
| **B. Local build** (your machine) | `scripts/30-build-arm64-release.sh` | Cookbook ready; you run on a ≥16 GB RAM Linux box |

> ### Why CI is primary
> The authoring sandbox (4 GB RAM, no swap, 8 GB disk, no NDK/CMake, JDK 21 not
> 17) **physically cannot** host a native AyuGram4A build. This was verified by
> direct measurement, not assumed. CI was pre-authorized as the fallback. Local
> build (path B) remains available if you later want faster iteration on your
> own hardware.

---

## Fork pin (single source of truth)

`fork.meta` pins:
```
FORK_URL=https://github.com/AyuGram/AyuGram4A.git
FORK_BRANCH=rewrite
FORK_SHA=7013145676d36d82ee13c02a89f72097b7490dcd
```
Toolchain observed at that SHA:
- AGP 7.4.2 / Gradle 7.5.1
- `compileSdk 33` / `targetSdk 33` / `minSdk 21`
- `ndkVersion "21.4.7075529"` (NDK r21e)
- `sourceCompatibility VERSION_11` → builds on **JDK 17**

> ⚠️ **Stale-warning**: GitHub reports AyuGram4A `pushed_at = 2023-09-11`. This
> pin is older than the "12.8.1+ baseline" you mentioned. We build it as-is for
> STEP 0; if the resulting TG version is too old, we fork AyuGram4A into your
> account and rebase onto a newer exteraGram `main`. **Flagged, not hidden.**

---

## Signing (corrected approach — no source patches)

The fork's `TMessagesProj/build.gradle` already declares:
```groovy
signingConfigs {
    release {
        storeFile file("config/extera.jks")
        storePassword localProperties.getProperty("SIGNING_KEY_STORE_PASSWORD")
        keyAlias    localProperties.getProperty("SIGNING_KEY_ALIAS")
        keyPassword localProperties.getProperty("SIGNING_KEY_PASSWORD")
    }
}
```
and ships a 2.6 KB placeholder `TMessagesProj/config/extera.jks`.

So STEP 0 signing needs **zero source edits**:
1. `scripts/00-gen-keystore.sh` → generates `tgfork.jks` + `keystore.properties` + `local.properties.fragment`.
2. `scripts/15-install-keystore.sh <extera-src>` → copies our keystore over the placeholder `config/extera.jks`, writes fork-root `local.properties` with the `SIGNING_KEY_*` props.

No `apply from:` injection. No `signingConfig` conflicts. Clean.

---

## Path A — CI build (primary)

### A.1 Push this buildkit repo to your GitHub
```bash
cd telegram-buildkit
git remote add origin https://github.com/halllonns93721/MyForkTelegram.git
git branch -M main
git push -u origin main
```
(You paste a fine-grained PAT scoped to **this repo only** when the agent asks.)

### A.2 Trigger the build
On push to `main`, the workflow runs automatically and uploads the APK as an
Actions artifact (30-day retention).

To get a **downloadable Release APK**, push a tag:
```bash
git tag step0-arm64-1
git push origin step0-arm64-1
```
The workflow creates a GitHub Release named `step0-arm64-1` with the signed APK
attached.

### A.3 (Optional) Stable signing via repo secret
Without a secret, CI generates an **ephemeral** keystore per run — fine for a
first install, but you can't "upgrade" over a differently-signed prior install.
For stable signing, set these **repo secrets** (Settings → Secrets and variables → Actions):
| Secret | Value |
|--------|-------|
| `TG_KS_BASE64` | `base64 < tgfork.jks` (from your local `scripts/00-gen-keystore.sh` run) |
| `TG_KS_PASS` | keystore password |
| `TG_KEY_PASS` | key password |
| `TG_KS_ALIAS` | key alias (`tgfork`) |

Then every CI build is signed with your stable key. **Recommended** before any
P1 work so test installs can upgrade in place.

### A.4 Watch the run
- Actions tab → "Build" workflow. ~20–40 min for Arm64 release.
- The "Verify signing" step prints `Verified using v1/v2/v3 scheme: true`.
- Artifact download: scroll to the bottom of the run → "Artifacts".

---

## Path B — Local build (your machine, optional)

### B.0 Prereqs (Linux, ≥16 GB RAM)
| Tool | Version |
|------|---------|
| JDK | 17 (Temurin 17.0.10+). `java -version` must show 17. NOT 21. |
| Android SDK | cmd-line tools + platform-tools |
| NDK | `21.4.7075529` (the fork's pinned version — install exactly this) |
| CMake | `3.22.1` |
| Python | 3.10+ (Chaquopy host side) |

```bash
# JDK 17
curl -sLO https://github.com/adoptium/temurin17-binaries/releases/download/jdk-17.0.10%2B7/OpenJDK17U-jdk_x64_linux_hotspot_17.0.10_7.tar.gz
tar xzf OpenJDK17U-jdk_x64_linux_hotspot_17.0.10_7.tar.gz -C ~/jdk
export JAVA_HOME=~/jdk/jdk-17.0.10+7
export PATH="$JAVA_HOME/bin:$PATH"

# Android SDK
mkdir -p ~/android-sdk/cmdline-tools && cd ~/android-sdk/cmdline-tools
curl -sLO https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip
unzip -q commandlinetools-linux-11076708_latest.zip && mv cmdline-tools latest
export ANDROID_HOME=~/android-sdk
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH"
yes | sdkmanager --licenses
sdkmanager "platform-tools" "platforms;android-33" "ndk;21.4.7075529" "cmake;3.22.1"
```

### B.1 Build
```bash
cd telegram-buildkit
bash scripts/00-gen-keystore.sh
bash scripts/10-clone-base.sh ../extera-src
bash scripts/15-install-keystore.sh ../extera-src
bash scripts/30-build-arm64-release.sh ../extera-src   # smoke, ~6 min locally
bash scripts/31-build-afat-release.sh ../extera-src    # milestone APK
bash scripts/40-install-adb.sh ../extera-src           # adb install
```

---

## On-device verification (do this yourself — I cannot)

1. Open the app. Launcher label/icon must be AyuGram (NOT official Telegram) —
   installs side-by-side with the official client.
2. Log in with **your own** account.
3. Settings → **AyuGram** → enable **Python Plugins Engine** (Chaquopy). Confirm Python 3.11 visible.
4. Send + receive a test message.
5. No crash, no "bad request" loop, no SMS-code storms.

---

## Checkpoint — report back

Fill in `CHECKPOINT_STEP0.md`. I will not start P1 until you confirm:
- [ ] Arm64 release APK built (CI or local)
- [ ] `apksigner verify --verbose` shows v1/v2/v3 true
- [ ] Installed on Android 14
- [ ] Logged in with your account
- [ ] Plugin engine enabled, Python 3.11 visible
- [ ] Base commit SHA recorded (`7013145…`)

Then we begin **P1 — Unique Fork**.
