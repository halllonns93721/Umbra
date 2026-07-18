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
- Notion AI: docs, analysis, English prompts/reports, phase logging.
- Coding agent (Z.AI/GLM): writes patches in its own sandbox, pushes, runs CI.
- Loop: RECON-FIRST -> STOP on anchor mismatch -> patch -> static sanity hint ->
  forward push -> CI compile-gate -> verify BUNDLE BYTES -> phase log.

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
    branch `rebrand/umbra` is the single source of truth. The coding-agent sandbox can
    drift, roll back, or lose its git auth — local absence of a canon file is NEVER
    proof the file does not exist; it is a signal to re-sync (see §10 SANDBOX DRIFT
    GUARD). Never greenfield AGENTS.md / ci/ / build.yml canon from a stale local tree;
    always re-sync to origin tip first, then ADD on top. Forward commits only.

---

## 4. Two-environment architecture (critical — do not confuse)

- Coding-agent sandbox (Z.AI/GLM): own ephemeral cloud. IDE root
  `/home/z/my-project/telegram-buildkit`, user `z`, temp clones `/tmp/nx-recon`
  (base 749ca56) and `/tmp/nx-applied` (base+1..N). HAS internet (clone, push,
  poll CI). Persistent git auth. NO Android SDK here. This is NOT the user's WSL;
  it cannot see `/home/nikit`.
- User WSL (`nikit@LytFer`): the self-hosted GitHub Actions runner. Android SDK
  and real builds live ONLY here. Reachable only via `push -> CI`.
- Consequence: there is NO local Android compile (no SDK in the agent sandbox).
  Compilation is verified ONLY by the CI compile-gate on the runner (see §6 H2).
  A cheap static grep sanity check before a Java push is a HINT, not a compile.

---

## 5. Toolchain & build

- AGP 9.2.1 / Gradle 9.6.0 / NDK 27.2.12479018 / compileSdk 36 / minSdk 27 /
  targetSdk 36 / JDK 21.
- Flavored compile task: `compile<Flavor>DebugJavaWithJavac` (candidates Afat/Debug).
- verCode: patch 96 bumped 1255 -> 1256 (delivered).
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
  - COMPILE IS RUNNER-ONLY. There is NO local Android compile (agent sandbox has
    no SDK). v8.5 G1 (local compile before push) is RETIRED by v8.6 H1. Before a
    Java push you MAY run a cheap static grep sanity hint — it is NOT a compile
    and NOT a gate.
  - G2/H2 — the CI compile-gate is the SOLE compilation authority, OUTSIDE the
    §7 ceiling. A compile failure is class `COMPILE-FAIL` (javac artifact + red
    job) but MUST NOT increment the §7 counter; §7 counts only post-compile
    build/sign/deliver reds. The compile-gate MUST NOT hang: step
    `timeout-minutes: 30`, shell `timeout 25m ./gradlew ... --no-daemon`,
    `-Dorg.gradle.daemon=false`, job `timeout-minutes: 60`. A timeout is a
    COMPILE-FAIL (fails fast, does NOT burn §7).
  - G3 — §7 counter integrity: runner-owned `red_counter_<branch>_<PATCH>.txt`.
    The agent cannot see or reset it. Human-only reset via `umbra-reset-red.sh`
    (mandatory reason, cap 2/patch/day, audit log). Agent must never bypass or
    weaken the gate; at the ceiling -> STOP + escalate.
  - H3 — `01_summary.json` phase + tasks[] MUST describe THIS commit's actual
    work (never a copied task-list from a previous phase).
  - H4 — regression greps must distinguish a DANGLING ref (bad) from a symbol
    legitimately defined AND used (fine); no "MUST be EMPTY" proof section that
    is routinely non-empty on green.
  - H5 — pack `proof/ci_gate_proof.txt` with the compile-gate step block
    (`id: compile-gate`, its `timeout-minutes`, the `--no-daemon` command, and
    both `steps.compile-gate.outcome == 'success'` guards) so the wiring is
    byte-provable.
- v8.7 (E1-E2 + drift guard, **BLESSED** — byte+device verified, patch 108, #193 `5975b31`):
  - E1 — EVIDENCE-FIRST gate. Every recon/verification report MUST include an
    evidence table `Claim | Status | Evidence (path + verbatim quote / cmd+output)
    | Artifact identity`. `ci/umbra_report_audit.sh` checkE1/checkE2 machine-enforce:
    a `CONFIRMED` row with no inline evidence (no quote AND no cmd+output) =>
    `AUDIT-MISCONFIG`; an artifact claim with no identity (`repo@commit` or sha256)
    => `AUDIT-MISCONFIG`. A report declaring `CONFIRMED` in prose with NO evidence
    table => `AUDIT-MISCONFIG`.
  - E2 — sha256 pinning for binary artifacts. `ci/umbra_pin_sha256.sh` computes the
    sha256 of a file or URL and prints `sha256  <identity>`. First real consumer:
    the `com.zaneschepke:amneziawg-android:2.3.7` AAR in Auto-Bypass Phase B.
  - Evidence-gate in `build.yml`: step `id: evidence-gate`, `if: steps.compile-gate.outcome
    == 'success'`, **NO `continue-on-error`** (real AUDIT-MISCONFIG FAILS the job = teeth).
    Runs AFTER generate-evidence, BEFORE Pack. `ci/umbra_generate_evidence_table.sh`
    generates `proof/evidence_table.md` from real build data (commit, verCode,
    versionName, apk sha256, cert, compile-gate outcome). The gate calls
    `ci/umbra_report_audit.sh --evidence-gate` (single source of truth).
  - §7 exclusion RESTORED: §7-increment `if: failure() && steps.compile-gate.outcome
    == 'success' && steps.evidence-gate.outcome != 'failure'`. AUDIT-MISCONFIG is
    excluded from §7 (like COMPILE-FAIL) but STILL FAILS the job.
  - **Audit blind spots CLOSED (patch 108):**
    (1) `proof/evidence_table.md` + `proof/evidence_gate_proof.txt` MUST be physically
    present + non-empty in the DELIVERED bundle (checkE3a/E3b). The Pack step
    (`ci/umbra_pack_report.sh`) hard-FAILs if either is missing/empty (no `|| true`).
    (2) Memo freshness (checkH3memo): `00_REPORT.txt` / `00_CHAT_REPLY.txt` /
    `worklog.md` verCode + patch number MUST match `01_summary.json`. The enrich step
    (`ci/umbra_report/enrich_summary.py`) FULLY OVERWRITES the narratives with THIS
    commit's data (no stale body from a prior patch).
  - Base pinned: `fork.meta` `FORK_SHA=80c60404` (frozen APP_VERSION_NAME=12.9.0,
    NOT live tip of dev). verCode 1264 (patch 106 bumped 1263→1264 to kill the
    verCode collision with dir 018). Pack step extracted to `ci/umbra_pack_report.sh`
    (patch 107) to stay under GitHub's 21000-char expression limit (run: block scalars
    measured RAW with YAML indentation by `ci/umbra_check_expr_length.sh`).
  - Self-test: 36 fixtures (32 original + 4 new: E3a missing evidence_table, E3b empty
    evidence_gate_proof, H3memo verCode mismatch, H3memo patch mismatch).
  - SANDBOX DRIFT GUARD — see §10 (origin is source of truth; per-session preflight;
    never greenfield from local absence; re-sync preserves commits).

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

### Peer View History — ACTIVE (P1, patch 96) — GREEN #160, pending device test
Umbra-only local log. Users + groups + channels in ONE mixed list
(participant-cell style: avatar + title + subtitle).
- OUTGOING opens only ("who viewed me" is out of scope).
- Hooks: user profile (ProfileActivity), group profile/screen, channel
  profile/screen (BOTH hooks — user decision).
- Record: `type` (user/group/channel); `peerId` + `access_hash` (critical for
  reopen); name, `@username`; avatar cache; open time; subtitle (people ->
  "last seen recently"; groups/channels -> member/subscriber count).
- Screen: new menu item near `passcodeRow` (App Lock cluster); newest-first;
  tap -> full open (re-resolve by `@username` over network if cache is gone);
  optional v2 filter tabs All/People/Groups/Channels.
- Behavior: dedup (update time + bump to top); limit ~200; "Clear history"
  button; NEVER log self / Saved Messages / Telegram service accounts.
- Public (with `@username`) always reopens; private without cache -> a
  non-crashing archive card.
- Storage: SharedPreferences (user decision; not expanding for now). Strings in
  `strings_nax.xml`: `UmbraViewHistory`, `UmbraClearHistory`.

Key recon anchors (verified vs apply-time tree base 749ca56 + patches 1..94):
- ProfileActivity.java: onFragmentCreate ~2139; `userId=getLong("user_id",0)`
  2140; `chatId` 2141; getUser 2176; getChat 2211; `ProfileActivity.of(long)` 916.
- ChatActivity.java: onFragmentCreate 2922; `ChatActivity.of(long)` 1442.
- Storage analog: `BackButtonMenuRecent.java` (SharedPreferences
  `nekorecentdialogs` + SerializedData + Base64; addToRecentDialogs 260;
  save 277; clearRecentDialogs 288).
- UserCell.java: setData 355; update 530 (User 536 / Chat 542);
  `LocaleController.formatUserStatus` 744.
- New screens use RecyclerListView + ActionBar; open via
  `presentFragment(new UmbraBackgroundActivity())`.
- NekoSettingsActivity.java: updateRows 89, onItemClick 333, onBindViewHolder
  386, getItemViewType ~426; add `viewHistoryRow` near `passcodeRow`.
- MessagesController.java: getUser 6738, getChat 6776, getUserOrChat(long) 6745,
  getUserOrChat(String) 6754, `openByUserName(String,BaseFragment,int)` 22277
  (type 0=profile, 1=chat; network resolve).
- UserObject.java: isUserSelf 39, isReplyUser 43, isService 188
  (777000/42777/333000); Saved Messages = dialogId == clientUserId.
- `TMessagesProj/build.gradle`: `def verCode = 1255` -> 1256.
- Patch 96 = 2 new files (`UmbraViewHistoryStore.java`,
  `UmbraViewHistoryActivity.java`) + 11 edits total; apply_all.sh has 96 LAST.

### Phase 2 — AmneziaWG tunnel — PLAN ONLY (later)
Full GitHub repo-page rebrand is deferred.

---

## 8. Delivery & verification

- One canonical APK name: `umbra-v12.8.1-<verCode>-arm64-v8a.apk`.
- Report MUST include: sha256, apksigner verify (v2, alias umbra, fingerprint
  from §5), aapt badging (versionCode, package=one.umbra.app).
- `delivered sha256 == summary sha256`. APK is NOT placed inside the report zip.
  Delivery dir only: `/home/nikit/umbra_deliverables/<NNN>/`.
- Patch 96 GREEN: #160 `6c78a4b`, APK `umbra-v12.8.1-1256-arm64-v8a.apk`
  sha `2d3ed2b4462d9cf869cb41eed376d5168634855f5ef653c4b782afdb7bf91e63`
  (delivery dir 002; verified 4x in report + runner .bat VERIFY OK).

---

## 9. Current status (18 Jul 2026)

- **INFRA v8.7 BLESSED** — byte-verified + device-verified on patch 108, run #193,
  commit `5975b31`. dir 024: APK `umbra-v12.9.0-1264-arm64-v8a.apk` (sha256
  `e0163de5…d949e`, 56951704 bytes), cert `49394ff6…5188d7fb` (v2 RSA-4096),
  package `one.umbra.app`, verCode 1264, versionName 12.9.0. Bundle contains
  non-empty `evidence_table.md` (1729B) + `evidence_gate_proof.txt` (2901B) in
  `proof/`. Audit REPORT_AUDIT_OK + selftest 36/36. §7 counter = 0. Device: Tecno
  Pova 5 (Android 14/HiOS) — App Lock / View History / VoIP notification all working.
- Patches 104-108 (evidence-gate teeth + order + §7-mask + generator + fresh memo +
  bundle evidence + audit blind spots + Pack extract + base pin + verCode 1264)
  landed forward-only on `rebrand/umbra`. Base pinned to NagramX `80c60404`
  (frozen 12.9.0). verCode collision (1263) killed.
- Next: Auto-Bypass Phase B (AWG AAR engine bundle) — first real consumer of the
  sha256-pin helper (com.zaneschepke:amneziawg-android:2.3.7).

---

## 10. SANDBOX DRIFT GUARD (mirror of canon — origin is source of truth)

The coding-agent sandbox (`/home/z/my-project/telegram-buildkit`) is EPHEMERAL and can
drift from origin (lost git auth, rolled-back snapshot, stale cached remote-tracking
ref). This block is the per-session preflight that catches drift BEFORE any edit.

**Per-session preflight (mandatory before touching canon files):**
1. Restore git auth masked (`set +x`, PAT from user out-of-band, never echoed, never
   persisted to disk/tracked files). If no fresh PAT → STOP (BLOCKED); do NOT guess
   remote state.
2. `git fetch --all --prune` — get the TRUE origin tip (the cached
   `origin/rebrand/umbra` ref may be stale by hours/days).
3. Compare local HEAD vs true tip: `git rev-list --left-right --count
   origin/rebrand/umbra...HEAD`. If local is behind → fast-forward (`git merge --ff-only`).
   If local is ahead with genuinely local-only commits (`git cherry` shows `+` lines) →
   rebase or cherry-pick (NEVER `git reset --hard`, NEVER `git clean` on unpushed work).
4. §12 tree verify on the synced tree: AGENTS.md present (sha256 must byte-match the
   canon pin `2d274f81…`), `ci/UMBRA_REPORT_SPEC.md` present, `ci/umbra_report_audit.sh`
   present, compile-gate present in `build.yml` (`id: compile-gate`), patch ceiling
   matches origin.
5. Create a safety backup branch of HEAD before editing:
   `git branch -f umbra/pre-<phase>-backup HEAD` (local only, never pushed).

**Hard rules during re-sync:**
- NEVER greenfield canon from local absence. If AGENTS.md / ci/ / build.yml is missing
  locally, that is a DRIFT signal — re-sync to origin, do NOT recreate the file.
- Re-sync preserves commits: rebase or cherry-pick ONLY. ABSOLUTELY NO `git reset --hard`,
  NO `git clean` on unpushed work, NO `--amend`, NO force-push.
- On ANY drift/rollback signal that cannot be resolved by fast-forward → STOP + escalate.
- Token hygiene: shred the PAT file after the session (`shred -u`, never `cat` it);
  user revokes the token on GitHub and issues a fresh one next session.

*(This block is mirrored here from the canon so a fresh sandbox session reads it
without needing origin access first. The authoritative copy lives in this file on
origin; updates go to origin first, then re-sync here.)*
