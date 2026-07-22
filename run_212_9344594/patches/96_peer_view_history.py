#!/usr/bin/env python3
"""
96_peer_view_history.py — Umbra "Peer View History" (patch 96).

A LOCAL, CLIENT-ONLY log of peers the user has OPENED (outgoing only): users,
groups and channels shown MIXED in one list. No server sync. "Who viewed me"
is OUT OF SCOPE (impossible client-side).

WHAT THIS PATCH CREATES / EDITS:
  NEW FILE  org/telegram/umbra/UmbraViewHistoryStore.java
            SharedPreferences + SerializedData + Base64 store (reuse
            BackButtonMenuRecent pattern), keyed per account, up to 200 records.
            API: upsert / getAll / clear / logPeerOpen (shared hook helper).
  NEW FILE  org/telegram/umbra/UmbraViewHistoryActivity.java
            BaseFragment full-screen list (RecyclerListView + UserCell adapter).
            Mixed types, newest-first. Tap reopens (cache hit -> ProfileActivity;
            cache miss + username -> openByUserName network resolve; private
            no-cache -> archive card, non-navigating). "Clear History" action.
  EDIT      ProfileActivity.java  — call UmbraViewHistoryStore.logPeerOpen in onFragmentCreate.
  EDIT      ChatActivity.java     — call UmbraViewHistoryStore.logPeerOpen in onFragmentCreate.
  EDIT      NekoSettingsActivity.java — add viewHistoryRow (updateRows + onItemClick +
            onBindViewHolder + getItemViewType).
  EDIT      strings_nax.xml (EN + RU) — UmbraViewHistory + UmbraClearHistory + toast strings.
  EDIT      TMessagesProj/build.gradle — verCode 1255 -> 1256.

HARD RULES:
  - No silent `if old in s:` — every edit uses replace_exact with expected count.
  - EXPECTED_TOTAL is HARD-CODED; applied edits MUST equal it or the patch aborts.
  - New-file creations are asserted (file must exist + be non-empty after write).
  - Exclusion guards (self / Saved Messages / service accounts) BEFORE upsert.

Usage: python3 96_peer_view_history.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 96 FAIL: src root not found: {SRC}")

UMBRA_DIR = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra")
os.makedirs(UMBRA_DIR, exist_ok=True)

# ---------- replace_exact helper (counts, asserts, no silent skip) ----------
def replace_exact(s, old, new, expected, label, changed_box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            f"PATCH 96 FAIL [{label}]: expected {expected} occurrence(s) of anchor, found {n}.\n"
            f"  Anchor (first 160 chars): {old[:160]!r}"
        )
    changed_box[0] += expected
    return s.replace(old, new, expected)

# ---------- new-file helper (writes + asserts non-empty) ----------
def write_new_file(path, content, label, created_box):
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    if not os.path.exists(path) or os.path.getsize(path) < 100:
        raise SystemExit(f"PATCH 96 FAIL [{label}]: file not created or too small: {path}")
    created_box[0] += 1

chg = [0]   # edit counter (replace_exact calls)
crt = [0]   # new-file counter

# =====================================================================
# STEP 1 — UmbraViewHistoryStore.java (NEW FILE)
# =====================================================================
STORE_PATH = os.path.join(UMBRA_DIR, "UmbraViewHistoryStore.java")

STORE_CONTENT = r'''package org.telegram.umbra;

import android.content.Context;
import android.content.SharedPreferences;
import android.util.Base64;

import org.telegram.messenger.ApplicationLoader;
import org.telegram.messenger.FileLog;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.UserObject;
import org.telegram.messenger.Utilities;
import org.telegram.tgnet.SerializedData;
import org.telegram.tgnet.TLRPC;

import java.util.ArrayList;
import java.util.LinkedList;
import java.util.List;

/**
 * UmbraViewHistoryStore — LOCAL, CLIENT-ONLY log of peers the user OPENED.
 *
 * Outgoing opens only (user profile, group screen, channel screen). No server sync.
 * "Who viewed me" is impossible client-side and is OUT OF SCOPE.
 *
 * Storage: SharedPreferences ("umbra_view_history") + SerializedData + Base64,
 * keyed per currentAccount (reuse BackButtonMenuRecent pattern). Up to 200 records,
 * dedup by (type, peerId) — update + move to top on re-open.
 *
 * Record fields: type (0=user,1=group,2=channel), peerId, accessHash, name,
 * username (nullable), lastSeen (epoch ms), subtitle.
 *
 * Avatar is NOT persisted — derived at render time from the live TLRPC.User/Chat.
 *
 * Privacy: the log is sensitive. Designed so it can later be placed behind App Lock
 * (not wired now). All access is through this class.
 */
public class UmbraViewHistoryStore {

    private static final String PREFS_NAME = "umbra_view_history";
    private static final int MAX_RECORDS = 200;

    // Record type constants
    public static final int TYPE_USER = 0;
    public static final int TYPE_GROUP = 1;
    public static final int TYPE_CHANNEL = 2;

    private static SharedPreferences getPrefs(int currentAccount) {
        return ApplicationLoader.applicationContext.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
    }

    private static String key(int currentAccount) {
        return "view_history_" + currentAccount;
    }

    public static class Record {
        public int type;          // TYPE_USER / TYPE_GROUP / TYPE_CHANNEL
        public long peerId;       // user id OR chat id (always positive; sign resolved by type)
        public long accessHash;   // may be 0 for never-resolved peers
        public String name;       // display name (user full name / chat title)
        public String username;   // @username without @, or null
        public long lastSeen;     // epoch millis of last open
        public String subtitle;   // users: "last seen ..."; groups/channels: member/subscriber count

        // dialogId convention: user -> peerId (>=0); group/channel -> -peerId (<0)
        public long dialogId() {
            return type == TYPE_USER ? peerId : -peerId;
        }
    }

    // ---------- serialization (SerializedData + Base64, like BackButtonMenuRecent) ----------
    private static byte[] serialize(LinkedList<Record> records) {
        SerializedData sd = new SerializedData();
        sd.writeInt32(records.size());
        for (Record r : records) {
            sd.writeInt32(r.type);
            sd.writeInt64(r.peerId);
            sd.writeInt64(r.accessHash);
            sd.writeString(r.name != null ? r.name : "");
            sd.writeString(r.username != null ? r.username : "");
            sd.writeInt64(r.lastSeen);
            sd.writeString(r.subtitle != null ? r.subtitle : "");
        }
        byte[] bytes = sd.toByteArray();
        sd.cleanup();
        return bytes;
    }

    private static LinkedList<Record> deserialize(byte[] bytes) {
        LinkedList<Record> list = new LinkedList<>();
        if (bytes == null || bytes.length == 0) return list;
        try {
            SerializedData sd = new SerializedData(bytes);
            int count = sd.readInt32(false);
            for (int i = 0; i < count && i < MAX_RECORDS * 2; i++) {
                Record r = new Record();
                r.type = sd.readInt32(false);
                r.peerId = sd.readInt64(false);
                r.accessHash = sd.readInt64(false);
                r.name = sd.readString(false);
                r.username = sd.readString(false);
                if (r.username != null && r.username.isEmpty()) r.username = null;
                r.lastSeen = sd.readInt64(false);
                r.subtitle = sd.readString(false);
                if (r.subtitle != null && r.subtitle.isEmpty()) r.subtitle = null;
                list.add(r);
            }
            sd.cleanup();
        } catch (Exception e) {
            FileLog.e(e);
        }
        return list;
    }

    // ---------- public API ----------
    public static synchronized void upsert(int currentAccount, int type, long peerId, long accessHash,
                                           String name, String username, long lastSeen, String subtitle) {
        LinkedList<Record> records = getAll(currentAccount);
        // dedup by (type, peerId): remove existing, then addFirst
        for (int i = 0; i < records.size(); i++) {
            Record r = records.get(i);
            if (r.type == type && r.peerId == peerId) {
                records.remove(i);
                break;
            }
        }
        Record nr = new Record();
        nr.type = type;
        nr.peerId = peerId;
        nr.accessHash = accessHash;
        nr.name = name;
        nr.username = username;
        nr.lastSeen = lastSeen;
        nr.subtitle = subtitle;
        records.addFirst(nr);
        // trim oldest beyond MAX_RECORDS
        while (records.size() > MAX_RECORDS) {
            records.removeLast();
        }
        // async save (like BackButtonMenuRecent)
        final LinkedList<Record> finalRecords = new LinkedList<>(records);
        Utilities.globalQueue.postRunnable(() -> {
            try {
                byte[] bytes = serialize(finalRecords);
                String b64 = Base64.encodeToString(bytes, Base64.NO_WRAP | Base64.NO_PADDING);
                getPrefs(currentAccount).edit().putString(key(currentAccount), b64).apply();
            } catch (Exception e) {
                FileLog.e(e);
            }
        });
    }

    public static synchronized LinkedList<Record> getAll(int currentAccount) {
        String b64 = getPrefs(currentAccount).getString(key(currentAccount), "");
        if (b64 == null || b64.isEmpty()) return new LinkedList<>();
        try {
            byte[] bytes = Base64.decode(b64, Base64.NO_WRAP | Base64.NO_PADDING);
            return deserialize(bytes);
        } catch (Exception e) {
            FileLog.e(e);
            return new LinkedList<>();
        }
    }

    public static synchronized void clear(int currentAccount) {
        getPrefs(currentAccount).edit().putString(key(currentAccount), "").apply();
    }

    // ---------- shared hook helper (called from ProfileActivity + ChatActivity onFragmentCreate) ----------
    public static void logPeerOpen(int currentAccount, long userId, long chatId) {
        try {
            MessagesController mc = MessagesController.getInstance(currentAccount);
            if (mc == null) return;
            long selfId = UserConfig.getInstance(currentAccount).getClientUserId();

            if (userId != 0) {
                TLRPC.User user = mc.getUser(userId);
                if (user == null) return;
                // EXCLUSION GUARDS
                if (UserObject.isUserSelf(user)) return;                       // self / Saved Messages
                if (UserObject.isService(user.id)) return;                     // 777000 / 42777 / 333000
                if (UserObject.isReplyUser(user)) return;                      // reply bot
                String name = UserObject.getUserName(user);
                String username = user.username;
                long accessHash = user.access_hash;
                String subtitle = org.telegram.messenger.LocaleController.formatUserStatus(currentAccount, user);
                upsert(currentAccount, TYPE_USER, userId, accessHash, name, username, System.currentTimeMillis(), subtitle);
            } else if (chatId != 0) {
                TLRPC.Chat chat = mc.getChat(chatId);
                if (chat == null) return;
                int type = chat.broadcast ? TYPE_CHANNEL : TYPE_GROUP;        // broadcast -> channel; megagroup -> group
                String name = chat.title;
                String username = chat.username;
                long accessHash = chat.access_hash;
                String subtitle;
                if (chat.participants_count != 0) {
                    subtitle = chat.participants_count + (type == TYPE_CHANNEL ? " subscribers" : " members");
                } else {
                    subtitle = type == TYPE_CHANNEL ? "Channel" : "Group";
                }
                upsert(currentAccount, type, chatId, accessHash, name, username, System.currentTimeMillis(), subtitle);
            }
        } catch (Exception e) {
            FileLog.e(e);
        }
    }
}
'''
write_new_file(STORE_PATH, STORE_CONTENT, "UmbraViewHistoryStore.java", crt)

# =====================================================================
# STEP 3 — UmbraViewHistoryActivity.java (NEW FILE)
# =====================================================================
ACT_PATH = os.path.join(UMBRA_DIR, "UmbraViewHistoryActivity.java")

ACT_CONTENT = r'''package org.telegram.umbra;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.drawable.Drawable;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.annotation.NonNull;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.LocaleController;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.R;
import org.telegram.messenger.UserConfig;
import org.telegram.messenger.UserObject;
import org.telegram.tgnet.TLRPC;
import org.telegram.ui.ActionBar.ActionBar;
import org.telegram.ui.ActionBar.ActionBarMenu;
import org.telegram.ui.ActionBar.AlertDialog;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Cells.UserCell;
import org.telegram.ui.Components.AvatarDrawable;
import org.telegram.ui.Components.BackupImageView;
import org.telegram.ui.Components.BulletinFactory;
import org.telegram.ui.Components.LayoutHelper;
import org.telegram.ui.Components.RecyclerListView;
import org.telegram.ui.ProfileActivity;

import java.util.ArrayList;
import java.util.LinkedList;
import java.util.List;

/**
 * UmbraViewHistoryActivity — full-screen list of peers the user has OPENED.
 *
 * Mixed types (users + groups + channels) in one list, newest-first.
 * Tap reopens:
 *   - cache hit -> presentFragment(ProfileActivity.of(dialogId))
 *   - cache miss + username -> getMessagesController().openByUserName(username, this, 0)
 *   - private no-cache no-username -> archive card (non-navigating, brief toast)
 * "Clear History" action in the actionBar wipes the store.
 */
public class UmbraViewHistoryActivity extends BaseFragment {

    private ListAdapter adapter;
    private LinkedList<UmbraViewHistoryStore.Record> records = new LinkedList<>();
    private View emptyView;

    private final int MENU_CLEAR = 1;

    @Override
    public boolean onFragmentCreate() {
        reloadRecords();
        return super.onFragmentCreate();
    }

    @Override
    public View createView(Context context) {
        actionBar.setBackButtonImage(R.drawable.ic_ab_back);
        actionBar.setAllowOverlayTitle(true);
        actionBar.setTitle(LocaleController.getString("UmbraViewHistory", R.string.UmbraViewHistory));
        actionBar.setActionBarMenuOnItemClick(new ActionBar.ActionBarMenuOnItemClick() {
            @Override
            public void onItemClick(int id) {
                if (id == -1) {
                    finishFragment();
                }
            }
        });

        ActionBarMenu menu = actionBar.createMenu();
        org.telegram.ui.ActionBar.ActionBarMenuItem clearItem = menu.addItem(MENU_CLEAR, R.drawable.msg_clear_solar);

        fragmentView = new FrameLayout(context);
        FrameLayout frameLayout = (FrameLayout) fragmentView;
        frameLayout.setBackgroundColor(Theme.getColor(Theme.key_windowBackgroundGray));

        RecyclerListView listView = new RecyclerListView(context);
        listView.setLayoutManager(new LinearLayoutManager(context, LinearLayoutManager.VERTICAL, false));
        listView.setVerticalScrollBarEnabled(true);
        adapter = new ListAdapter(context);
        listView.setAdapter(adapter);
        listView.setOnItemClickListener((view, position) -> {
            if (position < 0 || position >= records.size()) return;
            UmbraViewHistoryStore.Record r = records.get(position);
            int currentAccount = getCurrentAccount();
            MessagesController mc = getMessagesController();
            long dialogId = r.dialogId();
            // cache hit?
            if (r.type == UmbraViewHistoryStore.TYPE_USER) {
                TLRPC.User user = mc.getUser(r.peerId);
                if (user != null) {
                    presentFragment(ProfileActivity.of(dialogId));
                    return;
                }
            } else {
                TLRPC.Chat chat = mc.getChat(r.peerId);
                if (chat != null) {
                    presentFragment(ProfileActivity.of(dialogId));
                    return;
                }
            }
            // cache miss + username -> network re-resolve (public peers ALWAYS reopen)
            if (r.username != null && !r.username.isEmpty()) {
                mc.openByUserName(r.username, this, 0);
                return;
            }
            // private no-cache no-username -> archive card, non-navigating
            BulletinFactory.of(this).createErrorBulletin(LocaleController.getString("UmbraPeerUnavailable", R.string.UmbraPeerUnavailable)).show();
        });
        frameLayout.addView(listView, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.MATCH_PARENT));

        // empty view
        emptyView = new TextView(context);
        ((TextView) emptyView).setText(LocaleController.getString("UmbraViewHistoryEmpty", R.string.UmbraViewHistoryEmpty));
        ((TextView) emptyView).setTextColor(Theme.getColor(Theme.key_windowBackgroundWhiteGrayText));
        ((TextView) emptyView).setTextSize(16);
        ((TextView) emptyView).setGravity(Gravity.CENTER);
        emptyView.setVisibility(records.isEmpty() ? View.VISIBLE : View.GONE);
        frameLayout.addView(emptyView, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.MATCH_PARENT, Gravity.CENTER));

        // clear action
        clearItem.setOnClickListener(v -> {
            if (records.isEmpty()) return;
            AlertDialog.Builder b = new AlertDialog.Builder(getParentActivity(), getResourceProvider());
            b.setTitle(LocaleController.getString("UmbraClearHistory", R.string.UmbraClearHistory));
            b.setMessage(LocaleController.getString("UmbraClearHistoryAlert", R.string.UmbraClearHistoryAlert));
            b.setPositiveButton(LocaleController.getString("ClearButton", R.string.ClearButton).toUpperCase(), (d, w) -> {
                UmbraViewHistoryStore.clear(getCurrentAccount());
                reloadRecords();
                adapter.notifyDataSetChanged();
                updateEmptyView();
            });
            b.setNegativeButton(LocaleController.getString("Cancel", R.string.Cancel), null);
            b.makeRed(AlertDialog.BUTTON_POSITIVE);
            b.show();
        });

        return fragmentView;
    }

    private void reloadRecords() {
        records = UmbraViewHistoryStore.getAll(getCurrentAccount());
    }

    private void updateEmptyView() {
        if (emptyView != null) {
            emptyView.setVisibility(records.isEmpty() ? View.VISIBLE : View.GONE);
        }
    }

    @Override
    public void onResume() {
        super.onResume();
        if (adapter != null) {
            reloadRecords();
            adapter.notifyDataSetChanged();
            updateEmptyView();
        }
    }

    // ---------- adapter ----------
    private class ListAdapter extends RecyclerListView.SelectionAdapter {

        private static final int TYPE_ROW = 0;
        private final Context context;

        ListAdapter(Context ctx) {
            context = ctx;
        }

        @Override
        public boolean isEnabled(RecyclerView.ViewHolder holder) {
            return true;
        }

        @Override
        public int getItemViewType(int position) {
            return TYPE_ROW;
        }

        @Override
        public int getItemCount() {
            return records.size();
        }

        @NonNull
        @Override
        public RecyclerView.ViewHolder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
            View v;
            UmbraViewHistoryStore.Record r = null;
            // We render a UserCell-style row. For cache-miss (archive card) we use a
            // simple ArchiveCardView (name + type + faded avatar placeholder).
            v = new UserCell(context, 0, 0, false);
            return new RecyclerView.ViewHolder(v) {};
        }

        @Override
        public void onBindViewHolder(@NonNull RecyclerView.ViewHolder holder, int position) {
            UmbraViewHistoryStore.Record r = records.get(position);
            int currentAccount = getCurrentAccount();
            MessagesController mc = MessagesController.getInstance(currentAccount);
            UserCell cell = (UserCell) holder.itemView;

            if (r.type == UmbraViewHistoryStore.TYPE_USER) {
                TLRPC.User user = mc != null ? mc.getUser(r.peerId) : null;
                if (user != null) {
                    cell.setData(user, r.name, r.subtitle, 0, true);
                    return;
                }
            } else {
                TLRPC.Chat chat = mc != null ? mc.getChat(r.peerId) : null;
                if (chat != null) {
                    cell.setData(chat, r.name, r.subtitle, 0, true);
                    return;
                }
            }
            // cache miss — archive card style (name + subtitle + faded note). We reuse UserCell
            // with a synthetic subtitle so no crash + no fake TLRPC object.
            String typeLabel = r.type == UmbraViewHistoryStore.TYPE_USER ? "User" :
                               (r.type == UmbraViewHistoryStore.TYPE_CHANNEL ? "Channel" : "Group");
            String sub = r.subtitle != null ? r.subtitle : typeLabel;
            cell.setData(null, r.name, sub + "  ·  " + LocaleController.getString("UmbraPeerUnavailable", R.string.UmbraPeerUnavailable), 0, true);
        }
    }
}
'''
write_new_file(ACT_PATH, ACT_CONTENT, "UmbraViewHistoryActivity.java", crt)

# =====================================================================
# STEP 2 — Hook ProfileActivity.onFragmentCreate (after getUser/getChat)
# =====================================================================
PA_PATH = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ProfileActivity.java")
s = open(PA_PATH, encoding="utf-8").read()
orig = s

# Hook 2a: after the user is resolved (getUser returns non-null), log the open.
# Anchor: the block right after `TLRPC.User user = getMessagesController().getUser(userId);`
# followed by `if (user == null) { return false; }`
old_pa_user = (
    '            TLRPC.User user = getMessagesController().getUser(userId);\n'
    '            if (user == null) {\n'
    '                return false;\n'
    '            }'
)
new_pa_user = (
    '            TLRPC.User user = getMessagesController().getUser(userId);\n'
    '            if (user == null) {\n'
    '                return false;\n'
    '            }\n'
    '            org.telegram.umbra.UmbraViewHistoryStore.logPeerOpen(currentAccount, userId, 0); // Umbra STEP 96'
)
s = replace_exact(s, old_pa_user, new_pa_user, 1, "ProfileActivity user hook", chg)

# Hook 2b: after the chat is resolved (getChat returns non-null), log the open.
# Anchor: `currentChat = getMessagesController().getChat(chatId);` then the null-check block.
old_pa_chat = (
    '            currentChat = getMessagesController().getChat(chatId);\n'
    '            if (currentChat == null) {\n'
    '                final CountDownLatch countDownLatch = new CountDownLatch(1);'
)
new_pa_chat = (
    '            currentChat = getMessagesController().getChat(chatId);\n'
    '            org.telegram.umbra.UmbraViewHistoryStore.logPeerOpen(currentAccount, 0, chatId); // Umbra STEP 96\n'
    '            if (currentChat == null) {\n'
    '                final CountDownLatch countDownLatch = new CountDownLatch(1);'
)
s = replace_exact(s, old_pa_chat, new_pa_chat, 1, "ProfileActivity chat hook", chg)

if s != orig:
    open(PA_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# STEP 2b — Hook ChatActivity.onFragmentCreate (after chatId/userId read)
# =====================================================================
CA_PATH = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ChatActivity.java")
s = open(CA_PATH, encoding="utf-8").read()
orig = s

# ChatActivity.onFragmentCreate reads chatId/userId as `final long` at lines 2923-2924.
# We hook right after those two lines, before the encId read. The variables are `final`
# so we can reference them directly.
old_ca = (
    '        final long chatId = arguments.getLong("chat_id", 0);\n'
    '        final long userId = arguments.getLong("user_id", 0);\n'
    '        final int encId = arguments.getInt("enc_id", 0);'
)
new_ca = (
    '        final long chatId = arguments.getLong("chat_id", 0);\n'
    '        final long userId = arguments.getLong("user_id", 0);\n'
    '        org.telegram.umbra.UmbraViewHistoryStore.logPeerOpen(currentAccount, userId, chatId); // Umbra STEP 96\n'
    '        final int encId = arguments.getInt("enc_id", 0);'
)
s = replace_exact(s, old_ca, new_ca, 1, "ChatActivity hook", chg)

if s != orig:
    open(CA_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# STEP 4 — NekoSettingsActivity: add viewHistoryRow
# =====================================================================
NESA_PATH = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "settings", "NekoSettingsActivity.java")
s = open(NESA_PATH, encoding="utf-8").read()
orig = s

# 4a: declare the field (after backgroundRow declaration)
old_decl = "    private int backgroundRow; // Umbra: Background operation"
new_decl = "    private int backgroundRow; // Umbra: Background operation\n    private int viewHistoryRow; // Umbra: Peer View History (patch 96)"
s = replace_exact(s, old_decl, new_decl, 1, "NekoSettingsActivity field decl", chg)

# 4b: updateRows — add viewHistoryRow = addRow() after backgroundRow
old_rows = "        backgroundRow = addRow(); // Umbra: Background operation\n        categoriesEndRow = addRow();"
new_rows = "        backgroundRow = addRow(); // Umbra: Background operation\n        viewHistoryRow = addRow(); // Umbra: Peer View History (patch 96)\n        categoriesEndRow = addRow();"
s = replace_exact(s, old_rows, new_rows, 1, "NekoSettingsActivity updateRows", chg)

# 4c: onItemClick — add viewHistoryRow handler after backgroundRow handler
old_click = (
    "        } else if (position == backgroundRow) {\n"
    "            presentFragment(new UmbraBackgroundActivity());\n"
    "        } else if (position == -1 /* aboutRow removed by Umbra */) {"
)
new_click = (
    "        } else if (position == backgroundRow) {\n"
    "            presentFragment(new UmbraBackgroundActivity());\n"
    "        } else if (position == viewHistoryRow) {\n"
    "            presentFragment(new org.telegram.umbra.UmbraViewHistoryActivity());\n"
    "        } else if (position == -1 /* aboutRow removed by Umbra */) {"
)
s = replace_exact(s, old_click, new_click, 1, "NekoSettingsActivity onItemClick", chg)

# 4d: onBindViewHolder — add viewHistoryRow label/icon after backgroundRow
old_bind = (
    '                    } else if (position == backgroundRow) {\n'
    '                        textCell.setTextAndIcon("Работа в фоне", R.drawable.msg_permissions_solar, true);\n'
    '                        umbraBgBound = true;'
)
new_bind = (
    '                    } else if (position == backgroundRow) {\n'
    '                        textCell.setTextAndIcon("Работа в фоне", R.drawable.msg_permissions_solar, true);\n'
    '                        umbraBgBound = true;\n'
    '                    } else if (position == viewHistoryRow) {\n'
    '                        textCell.setTextAndIcon(getString(R.string.UmbraViewHistory), R.drawable.msg_recent_solar, true);'
)
s = replace_exact(s, old_bind, new_bind, 1, "NekoSettingsActivity onBindViewHolder", chg)

# 4e: getItemViewType — add viewHistoryRow to TYPE_TEXT branch
old_vt = (
    "                    position == backgroundRow ||\n"
    "                    position == importSettingsRow || position == exportSettingsRow || position == resetSettingsRow || position == appRestartRow ||"
)
new_vt = (
    "                    position == backgroundRow ||\n"
    "                    position == viewHistoryRow ||\n"
    "                    position == importSettingsRow || position == exportSettingsRow || position == resetSettingsRow || position == appRestartRow ||"
)
s = replace_exact(s, old_vt, new_vt, 1, "NekoSettingsActivity getItemViewType", chg)

if s != orig:
    open(NESA_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# STEP 5a — Strings (EN) in strings_nax.xml
# =====================================================================
SNAX_EN = os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values", "strings_nax.xml")
s = open(SNAX_EN, encoding="utf-8").read()
orig = s
old_en_tail = (
    '    <string name="UmbraBgFullScreenOpenSettings">Open settings</string>\n'
    '    <string name="UmbraBgFullScreenClose">Close</string>\n'
    '    <string name="UmbraBgFullScreenConfigure">Configure</string>\n'
    '</resources>'
)
new_en_tail = (
    '    <string name="UmbraBgFullScreenOpenSettings">Open settings</string>\n'
    '    <string name="UmbraBgFullScreenClose">Close</string>\n'
    '    <string name="UmbraBgFullScreenConfigure">Configure</string>\n'
    '    <string name="UmbraViewHistory">View History</string>\n'
    '    <string name="UmbraClearHistory">Clear History</string>\n'
    '    <string name="UmbraClearHistoryAlert">Clear the peer view history log? This cannot be undone.</string>\n'
    '    <string name="UmbraViewHistoryEmpty">No peers viewed yet.</string>\n'
    '    <string name="UmbraPeerUnavailable">Peer unavailable</string>\n'
    '</resources>'
)
s = replace_exact(s, old_en_tail, new_en_tail, 1, "strings_nax.xml (EN)", chg)
if s != orig:
    open(SNAX_EN, "w", encoding="utf-8").write(s)

# =====================================================================
# STEP 5b — Strings (RU) in strings_nax.xml
# =====================================================================
SNAX_RU = os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values-ru-rRU", "strings_nax.xml")
s = open(SNAX_RU, encoding="utf-8").read()
orig = s
old_ru_tail = (
    '    <string name="UmbraBgFullScreenOpenSettings">Открыть настройки</string>\n'
    '    <string name="UmbraBgFullScreenClose">Закрыть</string>\n'
    '    <string name="UmbraBgFullScreenConfigure">Настроить</string>\n'
    '</resources>'
)
new_ru_tail = (
    '    <string name="UmbraBgFullScreenOpenSettings">Открыть настройки</string>\n'
    '    <string name="UmbraBgFullScreenClose">Закрыть</string>\n'
    '    <string name="UmbraBgFullScreenConfigure">Настроить</string>\n'
    '    <string name="UmbraViewHistory">История просмотров</string>\n'
    '    <string name="UmbraClearHistory">Очистить историю</string>\n'
    '    <string name="UmbraClearHistoryAlert">Очистить журнал просмотров? Это действие необратимо.</string>\n'
    '    <string name="UmbraViewHistoryEmpty">Просмотренные контакты отсутствуют.</string>\n'
    '    <string name="UmbraPeerUnavailable">Контакт недоступен</string>\n'
    '</resources>'
)
s = replace_exact(s, old_ru_tail, new_ru_tail, 1, "strings_nax.xml (RU)", chg)
if s != orig:
    open(SNAX_RU, "w", encoding="utf-8").write(s)

# =====================================================================
# STEP 5c — Bump versionCode 1255 -> 1256
# =====================================================================
BG_PATH = os.path.join(SRC, "TMessagesProj", "build.gradle")
s = open(BG_PATH, encoding="utf-8").read()
orig = s
s = replace_exact(s, "def verCode = 1255", "def verCode = 1256", 1, "build.gradle verCode 1255->1256", chg)
if s != orig:
    open(BG_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# STEP 6 — assert totals
# =====================================================================
# Edit count: 2 (ProfileActivity) + 1 (ChatActivity) + 5 (NekoSettingsActivity) + 1 (EN strings) + 1 (RU strings) + 1 (verCode) = 11
EXPECTED_EDITS = 11
# New files: 2 (UmbraViewHistoryStore.java + UmbraViewHistoryActivity.java)
EXPECTED_NEW_FILES = 2

if chg[0] != EXPECTED_EDITS:
    raise SystemExit(f"PATCH 96 FAIL: expected {EXPECTED_EDITS} edits, applied {chg[0]}")
if crt[0] != EXPECTED_NEW_FILES:
    raise SystemExit(f"PATCH 96 FAIL: expected {EXPECTED_NEW_FILES} new files, created {crt[0]}")

print(f"  UmbraViewHistoryStore.java: created ({os.path.getsize(STORE_PATH)} bytes)")
print(f"  UmbraViewHistoryActivity.java: created ({os.path.getsize(ACT_PATH)} bytes)")
print(f"  ProfileActivity.java: {2} edits (user hook + chat hook)")
print(f"  ChatActivity.java: {1} edit (chatId/userId hook)")
print(f"  NekoSettingsActivity.java: {5} edits (field + updateRows + onItemClick + onBindViewHolder + getItemViewType)")
print(f"  strings_nax.xml (EN): {1} edit (5 new strings)")
print(f"  strings_nax.xml (RU): {1} edit (5 new strings)")
print(f"  build.gradle: {1} edit (verCode 1255 -> 1256)")
print(f"  TOTAL: {chg[0]} edits + {crt[0]} new files (EXPECTED_EDITS={EXPECTED_EDITS}, EXPECTED_NEW_FILES={EXPECTED_NEW_FILES})")
print("  Patch 96 (Peer View History) applied successfully.")
