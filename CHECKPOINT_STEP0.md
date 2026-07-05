# STEP 0 Checkpoint Report

Fill in and send back. Do not start P1 until all boxes are checked.

## Build environment
- Build machine OS / RAM: ____
- JDK (`java -version`): ____
- Android NDK version installed (must match fork's `ndkVersion`): ____
- CMake version: ____

## Base fork
- Repo URL used: ____
- HEAD commit SHA: ____
- `git describe --tags`: ____

## API keys
- [ ] STEP 0 used the fork's built-in APP_ID/APP_HASH (no swap)
- Location confirmed: `TMessagesProj/src/main/java/org/telegram/messenger/BuildVars.java` lines: ____

## Builds
- [ ] `assembleArm64Release` succeeded (smoke)
  - Time: ____
- [ ] `assembleAfatRelease` succeeded (milestone)
  - Time: ____
  - Output APK path: ____
  - APK size: ____

## Signing
- [ ] `apksigner verify --verbose <apk>` prints `Verified using v1 scheme: true` / `v2: true` / `v3: true`
- Keystore alias used: ____

## On-device (Android 14)
- Device model / ABI: ____
- [ ] App installs (package name is NOT `org.telegram.messenger` — side-by-side OK)
- [ ] App launches, no immediate crash
- [ ] Logged in with own account
- [ ] Send + receive a test message works
- [ ] Python Plugins Engine (Chaquopy) enabled; Python 3.11 visible

## Known issues / warnings from lint or build
- ____

## Approval
- [ ] **APPROVED — proceed to P1**
- [ ] NOT approved — blocker: ____
