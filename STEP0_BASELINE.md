# STEP 0 — Working Baseline Build

**Goal:** a clean, signed, installable APK of AyuGram4A (= exteraGram + Chaquopy)
that logs in on Android 14, with the Python Plugins Engine enabled. **No new
features yet.**

**Status:** `[UNVERIFIED]` — cookbook only. You compile.

---

## 0. Prerequisites (your build machine)

| Tool | Version | Notes |
|------|---------|-------|
| OS | Linux x86_64 recommended (macOS arm64 works; WSL2 ok but slower) | |
| RAM | ≥ 16 GB | Telegram native build is memory-heavy |
| Disk | ≥ 40 GB free | repo + build outputs |
| JDK | **17** (Temurin 17.0.10+) | NOT 11, NOT 21. `java -version` must show 17 |
| Android SDK | cmd-line tools + platform-tools | via `sdkmanager` |
| Android NDK | **the exact version pinned in the fork's `TMessagesProj/build.gradle` `ndkVersion`** — read it after clone, install that one | |
| CMake | version pinned by the fork (usually 3.22.1) | `sdkmanager --install "cmake;3.22.1"` |
| Git | any recent, with LFS not required | |
| Python | 3.10+ (for Chaquopy host-side build) | |

Install JDK 17 (example, Linux):
```bash
# Temurin 17
curl -sLO https://github.com/adoptium/temurin17-binaries/releases/download/jdk-17.0.10%2B7/OpenJDK17U-jdk_x64_linux_hotspot_17.0.10_7.tar.gz
tar xzf OpenJDK17U-jdk_x64_linux_hotspot_17.0.10_7.tar.gz -C ~/jdk
export JAVA_HOME=~/jdk/jdk-17.0.10+7
export PATH="$JAVA_HOME/bin:$PATH"
java -version   # must print 17.x
```

Android command-line tools:
```bash
mkdir -p ~/android-sdk/cmdline-tools
cd ~/android-sdk/cmdline-tools
curl -sLO https://dl.google.com/android/repository/commandlinetools-linux-11076708_latest.zip
unzip -q commandlinetools-linux-11076708_latest.zip
mv cmdline-tools latest
export ANDROID_HOME=~/android-sdk
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$PATH"
yes | sdkmanager --licenses
sdkmanager "platform-tools" "platforms;android-34"
```

> NDK + CMake are installed **after clone**, using the version the fork pins.

---

## 1. Generate your signing keystore (once, ever)

```bash
cd telegram-buildkit
bash scripts/00-gen-keystore.sh
```
- Creates `~/.android/tg-fork-keystore/tgfork.keystore` (PKCS12, RSA-4096, 10000-day validity).
- Writes `telegram-buildkit/keystore.properties` (gitignored, chmod 600).
- You choose the passwords; I never see them.

---

## 2. Clone the base fork

```bash
bash scripts/10-clone-base.sh ../extera-src
```
- Defaults to **AyuGram4A** (decision D1). Override with
  `TG_FORK_BASE=https://github.com/exteraSquad/exteraGram.git` if you insist on
  plain exteraGram (then you must port Chaquopy yourself — not covered in STEP 0).
- Initializes all submodules recursively.
- Prints the pinned HEAD commit + tag — **record this** for the checkpoint.

After clone, read the pinned tool versions and install them:
```bash
cd ../extera-src
# NDK version the fork wants:
NDK_VER=$(grep -E 'ndkVersion' TMessagesProj/build.gradle | head -1 | sed -E 's/.*"([^"]+)".*/\1/')
echo "NDK: $NDK_VER"
yes | sdkmanager "ndk;$NDK_VER"

# CMake version (usually 3.22.1):
yes | sdkmanager "cmake;3.22.1"
```

---

## 3. Wire up signing (minimal, non-invasive)

```bash
cd ../telegram-buildkit
bash scripts/15-apply-signing-patch.sh ../extera-src
```
- Copies `build/signing.gradle` into `<extera-src>/signing.gradle`.
- Idempotently inserts `apply from: rootProject.file('signing.gradle')` near the
  top of `TMessagesProj/build.gradle` (before `android {`).
- Does **not** touch any other upstream file. `[UNVERIFIED — verify the insertion
  landed before `android {` and that no other signingConfig conflicts.]`

Sanity check:
```bash
grep -n "signing.gradle" ../extera-src/TMessagesProj/build.gradle
```

---

## 4. API keys — STEP 0 uses the fork's built-in keys (your plan)

Per your plan, STEP 0 does **not** swap API keys. The fork's built-in
`APP_ID`/`APP_HASH` (in `TMessagesProj/src/main/java/org/telegram/messenger/BuildVars.java`)
are used as-is. You will swap to your own keys **later** via
`scripts/20-apply-api-keys.sh` once `my.telegram.org` works for you.

Confirm where the fork currently keeps them:
```bash
grep -nE 'APP_ID|APP_HASH' ../extera-src/TMessagesProj/src/main/java/org/telegram/messenger/BuildVars.java
```

---

## 5. Smoke build — Arm64, fast (~6 min)

```bash
bash scripts/30-build-arm64-release.sh ../extera-src
```
- Runs `./gradlew :TMessagesProject:assembleArm64Release --no-daemon`.
- Locates and prints the output APK path.
- If lint blocks the release build, the script re-runs with `-x lint` and warns
  you (lint failures on forks are usually missing-translation noise; investigate
  later, not a STEP 0 blocker).

If this fails, **stop and send me the last ~80 lines of output** before trying
Afat. Do not proceed to STEP 6 on a broken build.

---

## 6. Milestone build — Afat (your exact command)

```bash
bash scripts/31-build-afat-release.sh ../extera-src
```
- Runs `./gradlew assembleAfatRelease --no-daemon`.
- Output: `TMessagesProj/build/outputs/apk/Afat/release/*.apk` (path printed).

---

## 7. Install on Android 14 device

```bash
bash scripts/40-install-adb.sh ../extera-src
```
- `adb install -r <apk>` (uses the most recently built release APK found).
- On Android 14 you may need to allow "Install unknown apps" for your file
  manager/adb source. No `--bypass-low-target-sdk-block` needed (fork targets
  SDK 34).

---

## 8. On-device verification (you do this)

1. Open the app. **It must NOT be the official Telegram package name** — confirm
   the launcher icon/label is the fork's (AyuGram), so it installs side-by-side
   with official Telegram.
2. Log in with **your own** account (I cannot).
3. Settings → **AyuGram** (or the fork's plugins menu) → enable the **Python
   Plugins Engine** (Chaquopy). Confirm it shows Python 3.11 available.
4. Send a test message; confirm send/receive works.
5. Confirm **no crash**, **no "bad request" loop**, **no SMS-code storms**.

---

## 9. Checkpoint — report back

Fill in `CHECKPOINT_STEP0.md` and send it. I will not start P1 until you confirm:
- [ ] Arm64 smoke build succeeded
- [ ] Afat milestone build succeeded
- [ ] APK signed (verify with `apksigner verify --verbose <apk>`)
- [ ] Installed on Android 14
- [ ] Logged in with your account
- [ ] Plugin engine enabled, Python 3.11 visible
- [ ] Base commit SHA recorded

Then we begin **P1 — Unique Fork**.
