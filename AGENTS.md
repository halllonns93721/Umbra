# UMBRA — AGENTS.md (repo constitution, auto-loaded every run)

> This file is the coding agent's PERMANENT memory. Read it fully at the start of
> EVERY run before touching any code. It is the single source of truth for the
> Umbra project. Its human-readable canon lives in Notion; keep this file and
> `ci/UMBRA_REPORT_SPEC.md` in sync with it. If a chat prompt ever contradicts
> this file, this file + the CI gates win. Enforcement beats memory.

---

## 0. Memory model (memory != enforcement)

- A one-shot chat prompt is EPHEMERAL. Do not rely on it as durable memory.
- Durable memory for you = repo files you auto-read every run: this `AGENTS.md`
  and `ci/UMBRA_REPORT_SPEC.md`.
- Strongest layer = machine enforcement: CI gates, the runner-owned §7 red
  counter, and `umbra-reset-red.sh`. These hold even if you "forget".
- Principle: anything critical must be encoded as a CI gate, not just prose.

---

## 1. Project identity

- Umbra = private fork of `risin42/NagramX@dev` (GPL-3.0), based on Telegram
  `12.8.1`, base SHA `749ca56dac2284c3e24c348327f5ab0fa6ec6a14`.
- App package: `one.umbra.app`.
- Branding: accent `#7A5CFF`, corona `#B9A7FF`, bg `#0E0E12`, slogan "Stay unseen".
- Dev branch: `rebrand/umbra`. CI repo: `halllonns93721/MyForkTelegram`.

---

## 2. Roles & loop

- User (kalokesis): owner, decisions, owns the WSL runner + test device.
- Notion AI (unified build agent): the SINGLE agent. Writes patches directly to
  origin via the GitHub API (push_files / create_or_update_file), monitors CI +
  reads the runner tree/logs/artifacts via the Umbra Local Gateway MCP, and does
  docs/analysis, English prompts/reports, and phase logging. (Historical note: a
  separate Z.AI/GLM sandbox agent used to write patches in its own cloud; that
  role is RETIRED — Notion AI now performs it end-to-end. There is no separate
  coding-agent sandbox.)
- Loop: RECON-FIRST (read origin via the GitHub API) -> STOP on anchor mismatch
  -> patch (forward commit to origin) -> CI compile-gate -> verify BUNDLE BYTES
  via the gateway -> phase log to Notion.

---

## 3. HARD RULES (non-negotiable)

1. Agent prompts: ENGLISH. Reports: ENGLISH.
2. Branch: `rebrand/umbra`. NO git tag ever.
3. DO NOT touch: signing config, already-green patches, base VoIP notification code.
4. Each patch = a NEW numbered file + `apply_all.sh` consolidating it as the LAST patch. `clean:true`.
5. CI-green is NOT proof of a deliverable. Trust BUNDLE BYTES: sha256 + apksigner verify + aapt badging.
6. Forward commits only. No `--amend`, no force-push.
7. PAT is never echoed (`set +x` around token usage). Leaked tokens are revoked.
8. RECON-FIRST: verify anchors against the apply-time tree; STOP + escalate on any mismatch.
9. Hard-assert edit counts (EXPECTED_TOTAL) after every patch.
10. §7 red-counter ceiling = 2 honest reds -> STOP + escalate. Never bypass or weaken a gate.
11. Budget = \$0.
12. Declare AI-Skills usage every turn (Notion AI side).
13. **EVIDENCE-FIRST.** Every factual claim in any report/recon/verification is tagged
    `CONFIRMED` / `INFERRED` / `UNVERIFIED`. `CONFIRMED` requires a PRIMARY source:
    bytes, disassembly, file+quoted lines, or a pinned artifact by sha256. Primary >
    secondary; guesses are NEVER presented as fact. Artifact identity is MANDATORY for
    any binary: coordinate+URL is NOT enough — a sha256 (or `repo@commit` for source)
    is required to call an artifact `CONFIRMED`. Line numbers are volatile and are NOT
    facts; cite by symbol/anchor and quote the current line. No single-source flip:
    do not overturn a prior `CONFIRMED` on one weak source — downgrade to `UNVERIFIED`
    and re-recon. Scope binds BOTH AI roles (coding agent AND Notion AI). Honest status
    over confident status. The `ci/umbra_report_audit.sh` evidence-gate (checkE1/checkE2)
    machine-enforces this on every packed report; an evidence-table violation is class
    `AUDIT-MISCONFIG` (outside the §7 ceiling, like `COMPILE-FAIL`).
14. **ORIGIN-IS-TRUTH (anti-rollback).** The GitHub origin of `halllonns93721/MyForkTelegram`
    branch `rebrand/umbra` is the single source of truth. Local absence of a canon file is
    NEVER proof the file does not exist; it is a signal to re-read origin. Never greenfield
    AGENTS.md / ci/ / build.yml canon; always read origin first, then ADD on top. Forward
    commits only. (See §10.)
15. **CI COST-GATING — device-test diff-path gate (Notion Constitution HR-19).** On a
    `push`, the `Umbra device test` step SKIPs (`exit 0`, non-fatal) when the pushed diff
    (`${{github.event.before}}..${{github.sha}}`) touches NEITHER `patches/rebrand/**` NOR
    `fork.meta` — the applied APP tree is byte-identical, so device-test coverage is
    unchanged. RUN conservatively on any unknown diff (new branch / force-push / empty
    `before` / non-`push` event) and ALWAYS RUN when `patches/rebrand/**` or `fork.meta`
    changed. This NEVER weakens a gate (§3.10): a skipped run == the same zero coverage
    delta as an unchanged tree; it only stops paying ~3–4 min for CI/docs/script-only
    pushes. Landed in `build.yml` as commit `cd03d49` (Build #259: device-test SKIPPED,
    green). Spec: `ci/UMBRA_REPORT_SPEC.md` v9.6 delta.
16. **CI COST-GATING — publish/artifact delivery gate (Notion Constitution HR-20).** A
    `delivery-gate` step (`id: delivery-gate`, `if: always()`) computes `deliver=0/1`:
    `1` ONLY when the ref is a tag (`startsWith(github.ref,'refs/tags/')`) OR a manual
    `workflow_dispatch` run with the declared boolean input `publish=true`; otherwise `0`.
    The `Publish APK to DRAFT release` and `Upload proof artifact` steps each carry
    `&& steps.delivery-gate.outputs.deliver == '1'`, so ordinary iteration pushes skip
    both. This NEVER weakens a gate (§3.10): `Pack Umbra report to runner deliverables`
    stays UNCONDITIONAL (the runner/WSL deliverables copy is the delivery source, so the
    built APK is always retrievable), while compile-gate, evidence-gate, and failure-only
    uploads are untouched — build correctness is proven independently of delivery uploads.
    It only stops paying for a GitHub DRAFT release + proof-artifact upload (+ Actions
    storage quota) on every CI/docs/tweak push. Landed in `build.yml` as commit `7e4e47e`
    (Build #261: Publish + proof `[skipped]`, Pack `[success]`, green). Spec:
    `ci/UMBRA_REPORT_SPEC.md` v9.7 delta.

---

## 4. Execution architecture (critical — do not confuse)

- Build agent (Notion AI): has NO local filesystem sandbox and NO local git
  clone. It READS origin via the GitHub API (get_file_contents at a
  branch/commit) and WRITES via the GitHub API (push_files /
  create_or_update_file) as forward commits straight onto origin. Because writes
  go through the Git Data API against the current origin tip, there is no local
  tree that can drift or roll back (this obsoletes the old sandbox drift guard —
  see §10). NO Android SDK is reachable to the agent.
- User WSL (`nikit@LytFer`): the self-hosted GitHub Actions runner. Android SDK
  and real builds live ONLY here. The agent observes it READ-ONLY via the Umbra
  Local Gateway MCP (`wsl_*` for the checkout tree/logs/artifacts, `gh_*` for
  workflow runs/jobs/logs/checks). The agent never writes to the runner.
- Consequence: there is NO local Android compile. Compilation is verified ONLY
  by the CI compile-gate on the runner (see §6 H2). A cheap static grep sanity
  check before a push is a HINT, not a compile.

---

## 5. Toolchain & build

- AGP 9.2.1 / Gradle 9.6.0 / NDK 27.2.12479018 / compileSdk 36 / minSdk 27 /
  targetSdk 36 / JDK 21.
- Flavored compile task: `compile<Flavor>DebugJavaWithJavac` (candidates Afat/Debug).
- verCode: patch 96 bumped 1255 -> 1256 (delivered). Current = 1290 (patch 134, E.6d-2, CI pending); last CONFIRMED = 1289 (patch 133, Build #265 green). See §9.
- Signing — DO NOT TOUCH: v2, alias `umbra`, cert
  `49:39:4F:F6:3D:8D:B5:24:FF:E9:82:6F:58:B7:97:48:1A:5D:C5:1D:27:20:C2:97:8F:3A:3F:BD:51:88:D7:FB`,
  RSA 4096.
- Test device: Tecno Pova 5 (Android 14). WSL desktop: `/mnt/c/Users/nikit/Desktop/`.

---

## 6. INFRA contract (active = v8.7)

Canonical spec = `ci/UMBRA_REPORT_SPEC.md`. Delta series:

- v8.2 (D1-D5), v8.3 (E1-E8), v8.4 (F1-F7): fatal audit gate, kill
  self-reference, one canonical APK name, delivery-dir only + `delivered sha ==
  summary`, §7/tip-commit amend-detector, real diff no padding, orphans wired +
  CI run_number.
- v8.5 (G2-G3) + v8.6 (H1-H5, ACTIVE):
  - COMPILE IS RUNNER-ONLY. There is NO local Android compile. Before a Java push
    you MAY run a cheap static grep sanity hint — it is NOT a compile and NOT a gate.
  - G2/H2 — the CI compile-gate is the SOLE compilation authority, OUTSIDE the
    §7 ceiling. A compile failure is class `COMPILE-FAIL` and MUST NOT increment
    the §7 counter; §7 counts only post-compile build/sign/deliver reds. Anti-hang:
    step `timeout-minutes: 30`, `timeout 25m ./gradlew ... --no-daemon`, job
    `timeout-minutes: 60`.
  - G3 — §7 counter integrity: runner-owned `red_counter_<branch>_<PATCH>.txt`.
    Human-only reset via `umbra-reset-red.sh`. Agent must never bypass or weaken
    the gate; at the ceiling -> STOP + escalate.
  - H3 — `01_summary.json` phase + tasks[] MUST describe THIS commit's actual work.
  - H4 — regression greps must distinguish a DANGLING ref (bad) from a symbol
    legitimately defined AND used (fine).
  - H5 — pack `proof/ci_gate_proof.txt` with the compile-gate step block so the
    wiring is byte-provable.
- v8.7 (E1-E2 + drift guard, **BLESSED** — byte+device verified, patch 108, #193 `5975b31`):
  - E1 — EVIDENCE-FIRST gate. Every recon/verification report MUST include an
    evidence table `Claim | Status | Evidence (path + verbatim quote / cmd+output)
    | Artifact identity`. `ci/umbra_report_audit.sh` checkE1/checkE2 machine-enforce.
  - E2 — sha256 pinning for binary artifacts (`ci/umbra_pin_sha256.sh`); first real
    consumer: the `com.zaneschepke:amneziawg-android:2.3.7` AAR.
  - Evidence-gate in `build.yml`: `id: evidence-gate`, runs AFTER generate-evidence,
    BEFORE Pack, NO `continue-on-error` (a real AUDIT-MISCONFIG FAILS the job = teeth).
  - §7 exclusion RESTORED: AUDIT-MISCONFIG is excluded from §7 (like COMPILE-FAIL)
    but STILL FAILS the job.
  - Audit blind spots CLOSED (patch 108): evidence_table.md + evidence_gate_proof.txt
    MUST be present + non-empty in the DELIVERED bundle; memo freshness (checkH3memo).
  - Base pinned: `fork.meta` `FORK_SHA=80c60404` (frozen APP_VERSION_NAME=12.9.0).
    Pack step extracted to `ci/umbra_pack_report.sh` (patch 107).
  - ORIGIN-IS-TRUTH — see §10.

### §7 red-counter reset (human only, on WSL)
```bash
# manual:
echo 0 > /home/nikit/umbra_deliverables/red_counter_rebrand_umbra_<PATCH>.txt
# guardrailed (reason + daily cap + audit log):
./umbra-reset-red.sh <PATCH> "reason"
```
`umbra-reset-red.sh` lives in `/home/nikit/umbra_deliverables/` (MAX_PER_DAY=2,
audit -> `red_counter_reset.log`).

---

## 7. Features & roadmap

### App Lock — CLOSED (Phase 37)
Patches 92-94 closed; patch 95 CANCELLED (device-verified). Peer View History
privacy will later hide behind App Lock.

### Peer View History — DELIVERED (P1, patch 96) — GREEN, device-verified
Umbra-only local log. Users + groups + channels in ONE mixed list
(participant-cell style: avatar + title + subtitle).
- OUTGOING opens only ("who viewed me" is out of scope).
- Hooks: user profile (ProfileActivity), group profile/screen, channel
  profile/screen (BOTH hooks — user decision).
- Record: `type` (user/group/channel); `peerId` + `access_hash`; name,
  `@username`; avatar cache; open time; subtitle.
- Screen: new menu item near `passcodeRow` (App Lock cluster); newest-first;
  tap -> full open (re-resolve by `@username` over network if cache is gone).
- Behavior: dedup; limit ~200; "Clear history"; NEVER log self / Saved Messages /
  Telegram service accounts.
- Storage: SharedPreferences. Strings in `strings_nax.xml`: `UmbraViewHistory`,
  `UmbraClearHistory`.

### Auto-Bypass — SUPERSEDED BY MASQUE (see §9 + Phase E.6)
> **NOTE (30 Jul 2026):** the shipping transport is now **MASQUE-over-QUIC (usque)** — AWG
> provisioning is unreachable behind DPI in the target env (device-test #3). The AmneziaWG
> engine below stays in-tree behind the `UmbraWarpEngine.BackendPort` seam (compile +
> fallback), but the live device path is MASQUE (patches 130-134). The AWG history below is
> retained for context only.

Engine = the `com.zaneschepke:amneziawg-android:2.3.7` AAR (pkg `org.amnezia.awg.*`,
Apache-2.0, `VpnService`-based) — NOT the old "in-process wireguard-go netstack +
local SOCKS5" idea (superseded; see `docs/ARCHITECTURE.md`). Phases:
- A / B-0 / B (AAR bundle + sha256 pin + gradle wiring) — DONE, merged green.
- **C.1 = patch 110 — LANDED GREEN (verCode 1266).** `org.telegram.umbra.warp.UmbraWarpConfig`
  (pure-Java `.conf` assembler; obfuscation contract H1..H4=1/2/3/4, S1..S4=0, no
  I1..I5, random Jc/Jmin/Jmax; Cloudflare peer pinned; NO AllowedIPs) +
  `UmbraWarpKeyStore` (AndroidKeyStore AES-GCM) + REDACTED `assets/umbra/warp_seed.conf`.
- C.2 = patch 111 — on-device WARP self-registration: AAR keygen
  (`org.amnezia.awg.crypto.*`) + OkHttp registration client (`api.cloudflareclient.com`)
  + androidTest harness + `org.telegram.umbra.warp.UmbraAwgConfigParseTest` + mandatory
  settings toggle (default OFF). Device-verify on Tecno Pova 5.
- D = split-tunnel (`IncludedApplications=one.umbra.app` + TG DC CIDRs, never `0.0.0.0/0`).
- E = auto-engage. F = resilience / fallback.
Full GitHub repo-page rebrand is still deferred.

---

## 8. Delivery & verification

- One canonical APK name: `umbra-v12.8.1-<verCode>-arm64-v8a.apk`.
- Report MUST include: sha256, apksigner verify (v2, alias umbra, fingerprint
  from §5), aapt badging (versionCode, package=one.umbra.app).
- `delivered sha256 == summary sha256`. APK is NOT placed inside the report zip.
  Delivery dir only: `/home/nikit/umbra_deliverables/<NNN>/`.
- Patch 96 GREEN: #160 `6c78a4b`, APK `umbra-v12.8.1-1256-arm64-v8a.apk`
  sha `2d3ed2b4462d9cf869cb41eed376d5168634855f5ef653c4b782afdb7bf91e63`.

---

## 9. Current status (30 Jul 2026)

- **Operating model / CANON:** the single unified build agent is **Notion AI** (owner
  decision, 30 Jul 2026) — see §2/§4. The Z.AI/GLM sandbox is retired. Notion AI authors
  patches, forward-commits to origin, and observes CI/runner via the Umbra Local Gateway
  MCP. The Notion-side dev logs (MASQUE dev-log + chat canon) are authoritative; the Z.AI
  session-log is reference-only.
- **INFRA v8.7 BLESSED** — byte+device-verified on patch 108 (run #193, `5975b31`).
- **TRANSPORT PIVOT — MASQUE, not AmneziaWG (see §7).** WARP/AWG provisioning is
  unreachable behind DPI in the target environment (register() SocketTimeout to
  api.cloudflareclient.com, device-test #3), so the shipping engine is MASQUE-over-QUIC
  (usque / Connect-IP, RFC 9484) with SNI-fronting (`www.cloudflare.com:443`). The
  AmneziaWG code stays in-tree behind the `UmbraWarpEngine.BackendPort` seam (compile +
  fallback), but the live device path is MASQUE.
- **Phase E.6 (MASQUE bring-up):** E.6a usque .aar ✅ · E.6b UmbraMasqueVpnService ✅ (#258)
  · CI-1/HR-19/HR-20 gates ✅ (#259-#262) · E.6c-1 flatDir bundle ✅ (#263) · E.6c-2
  UmbraMasqueBackend compile-only ✅ (#264) · **E.6d-1 BackendPort.isUsableConf seam ✅
  CONFIRMED (patch 133, `86565be`, Build #265, verCode 1289)** · **E.6d-2 select MASQUE +
  own the VpnService lifecycle (patch 134, `874008e`, verCode 1290) — pushed, CI
  #30568421180 pending.**
- Prior: App Lock CLOSED; Peer View History delivered; INFRA v8.7 patches 104-108;
  Auto-Bypass A/B/C.1 (AWG) landed then superseded by the MASQUE pivot.
- Next: E.6d-3 (foregroundServiceType/FGS for Android 14+), then device-test the live
  MASQUE tunnel on Tecno Pova 5.

---

## 10. ORIGIN-IS-TRUTH (writes via the GitHub API — no sandbox to drift)

The old "SANDBOX DRIFT GUARD" (protecting against a drifting/rolled-back
`/home/z` coding-agent sandbox) is RETIRED: the unified build agent has no local
clone. It writes forward commits directly onto origin
`halllonns93721/MyForkTelegram` branch `rebrand/umbra` via the GitHub Git Data
API (push_files / create_or_update_file), which always applies against the
current origin tip. There is no local working tree that can drift, so the old
per-session fetch/rebase preflight is no longer needed.

**Rules that still bind:**
- ORIGIN is the single source of truth. RECON-FIRST = read the exact file at the
  target branch/commit via the GitHub API before editing; never edit from memory.
- Forward commits only. NO `--amend`, NO force-push, NO git tags (§3.2 / §3.6).
- Never greenfield canon (AGENTS.md / ci/ / build.yml): read origin first, then
  ADD on top. If a needed file appears missing, re-read origin — do not recreate.
- Keep this file and `ci/UMBRA_REPORT_SPEC.md` in sync with the Notion canon
  (Constitution page): update origin first, then mirror to Notion.
- Token hygiene: the PAT is never echoed and never persisted to tracked files
  (§3.7); leaked tokens are revoked + reissued.
