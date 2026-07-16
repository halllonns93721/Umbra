# Umbra — worklog

---
Task ID: patch96-peer-view-history-phase2
Agent: Z.ai Code (main session)
Task: PATCH 96 — Peer View History. Phase 2 implementation (Phase 1 recon approved).

Work Log:
- STEP 0: re-verified all Phase 1 anchors against the apply-time tree (base + patches 1..94). All confirmed:
  - ProfileActivity.onFragmentCreate:2140-2141 (user_id/chat_id), getUser:2176, getChat:2211, ProfileActivity.of:916.
  - ChatActivity.onFragmentCreate:2922-2924, ChatActivity.of:1442.
  - BackButtonMenuRecent: SharedPreferences "nekorecentdialogs" + SerializedData + Base64, addToRecentDialogs:260, save:277, clear:288.
  - UserCell.setData:355 (Object accepts User+Chat), update:530 handles both.
  - NekoSettingsActivity: backgroundRow at 78/106 (patch 80), buildStampRow at 79/96 (patch 89), updateRows:93, onItemClick:350, onBindViewHolder:425, getItemViewType:450.
  - MessagesController.getUser:6738, getChat:6776, getUserOrChat(long):6745, getUserOrChat(String):6754.
  - UserObject.isUserSelf:39, isService(long):187, isReplyUser(TLRPC.User):43.
  - build.gradle verCode = 1255 (patch 94).
- STEP 0 NEW ITEM: network username-resolve util = MessagesController.openByUserName(String username, BaseFragment fragment, int type) at line 22277. It checks cache, on miss calls getUserNameResolver().resolve(username, callback) (TL_contacts_resolvePeer API), then opens profile/chat. type=0 -> profile, type=1 -> chat. Confirmed used by ChatActivity:37853, ProfileActivity:15618, etc.
- STEP 1: created UmbraViewHistoryStore.java — SharedPreferences "umbra_view_history" + SerializedData + Base64, keyed per account. Record: type/peerId/accessHash/name/username/lastSeen/subtitle. API: upsert (dedup by type+peerId, cap 200, async save), getAll, clear, logPeerOpen (shared hook helper with exclusion guards).
- STEP 2: hooked ProfileActivity.onFragmentCreate (2 edits: after getUser + after getChat) + ChatActivity.onFragmentCreate (1 edit: after chatId/userId read). logPeerOpen resolves the peer, applies exclusion guards (isUserSelf/isService/isReplyUser), then upserts.
- STEP 3: created UmbraViewHistoryActivity.java — BaseFragment + RecyclerListView + UserCell adapter. Mixed types, newest-first. Tap: cache hit -> ProfileActivity.of(dialogId); cache miss + username -> openByUserName(username, this, 0); private no-cache -> archive card (non-navigating, toast). "Clear History" action with confirm dialog. Empty view.
- STEP 4: added viewHistoryRow to NekoSettingsActivity (5 edits: field decl + updateRows + onItemClick + onBindViewHolder + getItemViewType). Row placed after backgroundRow, before categoriesEndRow. Icon = R.drawable.msg_recent_solar. Label = "View History" / "История просмотров".
- STEP 5: added 5 strings (EN + RU) to strings_nax.xml: UmbraViewHistory, UmbraClearHistory, UmbraClearHistoryAlert, UmbraViewHistoryEmpty, UmbraPeerUnavailable. Bumped verCode 1255 -> 1256.
- STEP 6: wrote 96_peer_view_history.py with EXPECTED_EDITS=11, EXPECTED_NEW_FILES=2 (both hard-asserted). Updated apply_all.sh to add 96 as the last step. Re-authored incoming/ narrative for patch 96 (F5 anti-stale).
- Pre-flight: applied patches 1..96 to a fresh clone — ALL applied cleanly (11 edits + 2 new files asserted). Verified all hooks/strings/rows present in the apply-time tree.

Stage Summary:
- Patch 96 ready to commit. Forward commit only (D3). Awaiting commit + push + CI.
- Acceptance: all 11 criteria designed in. Signing/package/verCode will be verified from the bundle (CI green is NOT proof).
