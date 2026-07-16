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
- Loop: RECON-FIRST -> STOP on anchor mismatch -> patch -> LOCAL COMPILE ->
  forward push -> CI -> verify BUNDLE BYTES -> phase log.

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
11. Budget = $0.
12. Declare AI-Skills usage every turn (Notion AI side).

---

## 4. Two-environment architecture (critical — do not confuse)

- Coding-agent sandbox (Z.AI/GLM): own ephemeral cloud. IDE root
  `/home/z/my-project/telegram-buildkit`, user `z`, temp clones `/tmp/nx-recon`
  (base 749ca56) and `/tmp/nx-applied` (base+1..N). HAS internet (clone, push,
  poll CI). Persistent git auth. NO Android SDK here. This is NOT the user's WSL;
  it cannot see `/home/nikit`.
- User WSL (`nikit@LytFer`): the self-hosted GitHub Actions runner. Android SDK
  and real builds live ONLY here. Reachable only via `push -> CI`.
- Consequence: compile errors surface as red CI one-per-push unless you run a
  local compile first (see G1).

---

## 5. Toolchain & build

- AGP 9.2.1 / Gradle 9.6.0 / NDK 27.2.12479018 / compileSdk 36 / minSdk 27 /
  targetSdk 36 / JDK 21.
- Flavored compile task: `compile<Flavor>DebugJavaWithJavac` (candidates Afat/Debug).
- verCode: was 1255 -> patch 96 bumps to 1256.
- Signing — DO NOT TOUCH: v2, alias `umbra`, cert
  `49:39:4F:F6:3D:8D:B5:24:FF:E9:82:6F:58:B7:97:48:1A:5D:C5:1D:27:20:C2:97:8F:3A:3F:BD:51:88:D7:FB`,
  RSA 4096.
- Test device: Tecno Pova 5 (Android 14). WSL desktop: `/mnt/c/Users/nikit/Desktop/`.

---

## 6. INFRA contract (active = v8.5)

Canonical spec = `ci/UMBRA_REPORT_SPEC.md`. Delta series:

- v8.2 (D1-D5), v8.3 (E1-E8), v8.4 (F1-F7): fatal audit gate, kill
  self-reference, one canonical APK name, delivery-dir only + `delivered sha ==
  summary`, §7/tip-commit amend-detector, real diff no padding, orphans wired +
  CI run_number.
- v8.5 (G1-G3, ACTIVE):
  - G1 — full flavored LOCAL compile in the agent sandbox before ANY Java push
    (`compile<Flavor>DebugJavaWithJavac`). Never push non-compiling Java.
  - G2 — CI compile-gate OUTSIDE the §7 ceiling. A compile failure is class
    `COMPILE-FAIL` (artifact + red job) but MUST NOT increment the §7 counter.
    §7 counts only post-compile build/sign/deliver reds.
  - G3 — §7 counter integrity: runner-owned `red_counter_<branch>_<PATCH>.txt`.
    The agent cannot see or reset it. Human-only reset via `umbra-reset-red.sh`
    (mandatory reason, cap 2/patch/day, audit log). Agent must never bypass or
    weaken the gate; at the ceiling -> STOP + escalate.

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

### Peer View History — ACTIVE (P1, patch 96)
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
- Last green before patch 96: #157 `6ae2e6f` (v8.4), APK
  `umbra-v12.8.1-1255-arm64-v8a.apk`
  sha `5a7f47512e70a76a54ecf4ea2b8fd8faac2a56748f8efeac27e9a966ac3459e8`.

---

## 9. Current status (16 Jul 2026)

- Patch 96 (Peer View History): 2 honest reds (#158 `92adf3b`, #159 `8aecbea`)
  -> was HARD-STOP. §7 counter reset by the user.
- 4 verified compile fixes ready:
  1. NekoSettingsActivity ~445: use static `getString(R.string.UmbraViewHistory)`
     (drop `LocaleController.` qualifier; file has the static import).
  2. UmbraViewHistoryActivity ~89: `setVerticalScrollBarEnabled(true)` (capital B).
  3. UmbraViewHistoryActivity ~172: add
     `@Override public boolean isEnabled(RecyclerView.ViewHolder holder){return true;}`.
  4. UmbraViewHistoryActivity ~198: `new UserCell(context, 0, 0, false)`.
  These edit patch 96's own generated content -> EXPECTED_TOTAL stays 11.
- Next: forward-fix red #2 + compile-gate; then verify bytes; then log Phase 38.
