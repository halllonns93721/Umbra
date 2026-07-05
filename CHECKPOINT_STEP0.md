# STEP 0 Checkpoint Report

Fill in and send back. Do not start P1 until all boxes are checked.

## Build path
- [ ] CI (GitHub Actions) — run URL: ____

## Base fork
- Repo: https://github.com/risin42/NagramX
- Branch: dev (live tip — not pinned)
- Resolved SHA: ____
- Resolved date: ____
- Commit subject: ____

## Toolchain (live-read by CI)
- TG version: ____  (expected ~12.8.1)
- AGP: ____  Gradle: ____
- compileSdk: ____  buildTools: ____  NDK: ____
- minSdk: ____  targetSdk: ____  JDK: ____

## API keys
- [ ] Used my own TELEGRAM_APP_ID / TELEGRAM_APP_HASH (repo secrets)
- [ ] Did NOT use placeholder id 6 / 4

## Build
- [ ] `TMessagesProj:assembleRelease` (NATIVE_TARGET=arm64-v8a) succeeded
  - Time: ____
  - Output APK path: ____
  - APK size: ____

## Signing
- [ ] `apksigner verify --verbose <apk>` prints v1/v2/v3 = true
- Signing mode: [ ] stable (repo secret) / [ ] ephemeral (CI run-local)
- Keystore alias: ____

## On-device (Android 14)
- Device model / ABI: ____
- [ ] App installs (package `nu.gpu.nagram` / `nu.gpu.nagramx` — NOT `org.telegram.messenger`)
- [ ] App launches, no immediate crash
- [ ] Logged in with own account
- [ ] Send + receive a test message works
- [ ] AyuGram-inherited features present:
  - [ ] Ghost mode
  - [ ] Anti-delete / anti-recall
  - [ ] Local premium (cosmetic)

## Known issues / warnings from lint or build
- ____

## Approval
- [ ] **APPROVED — proceed to P1**
- [ ] NOT approved — blocker: ____
