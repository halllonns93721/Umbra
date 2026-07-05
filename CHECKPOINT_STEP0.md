# STEP 0 Checkpoint Report

Fill in and send back. Do not start P1 until all boxes are checked.

## Build path used
- [ ] CI (GitHub Actions) — run URL: ____
- [ ] Local build — machine: ____

## Build environment
- JDK (`java -version`): ____
- NDK version (must be `21.4.7075529`): ____
- CMake version: ____
- Runner RAM/cores (CI = 16GB/4core; local = ____): ____

## Base fork
- Repo URL: https://github.com/AyuGram/AyuGram4A.git
- Pinned SHA: 7013145676d36d82ee13c02a89f72097b7490dcd
- Branch: rewrite
- `git describe --tags` (if local): ____
- **Resulting Telegram app version** (shown in Settings → About): ____  ← flag if much older than 12.8.1

## API keys
- [ ] STEP 0 used the fork's built-in APP_ID/APP_HASH (no swap)

## Builds
- [ ] `assembleArm64Release` succeeded
  - Time: ____
  - Output APK path: ____
  - APK size: ____
- [ ] (If run) `assembleAfatRelease` succeeded — time: ____

## Signing
- [ ] `apksigner verify --verbose <apk>` prints v1/v2/v3 = true
- Signing mode: [ ] stable (repo secret) / [ ] ephemeral (CI run-local)
- Keystore alias: ____

## On-device (Android 14)
- Device model / ABI: ____
- [ ] App installs (package name is NOT `org.telegram.messenger`)
- [ ] App launches, no immediate crash
- [ ] Logged in with own account
- [ ] Send + receive a test message works
- [ ] Python Plugins Engine (Chaquopy) enabled; Python 3.11 visible

## Known issues / warnings from lint or build
- ____

## Approval
- [ ] **APPROVED — proceed to P1**
- [ ] NOT approved — blocker: ____
