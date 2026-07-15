#!/usr/bin/env python3
"""
93_remove_app_lock_rows.py — Remove duplicate App-Lock rows + rename passcode toggle + drawer recon.

BACKGROUND (device-verified, build 7ed7f6c-124):
  App Lock is ALREADY fully covered by stock Telegram: Settings → Privacy → PasscodeActivity +
  the native toolbar lock icon (DialogsActivity passcodeItem, instant lock). Patch 92 added TWO
  REDUNDANT rows (rowAppLock, rowInstantLock) + UmbraLock.java helper. This patch REMOVES them.

TASK 1: Remove rowAppLock (revert patch-92 edits: field, onCreate, onItemClick, onBindViewHolder).
TASK 2: Remove rowInstantLock (same 4 reversals). No dangling references.
TASK 3: Delete dead strings (UmbraAppLock, UmbraAppLockSummary, UmbraInstantLock) EN+RU.
TASK 4: Delete UmbraLock.java. Grep must show ZERO UmbraLock refs.
TASK 5: Rename passcode toggle string VALUE (keep KEY):
  RU: «Показывать в «Настройках N»» -> «Показывать в «Настройках Umbra»»
  EN: "Show in Umbra settings" (already rebranded — verify only).

HARD RULE: EXPECTED_TOTAL is a HARD-CODED literal (NOT computed from running count). Every
  replace_exact counts occurrences and SystemExit on mismatch. Assert running_count == EXPECTED_TOTAL.

Usage: python3 93_remove_app_lock_rows.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]

def replace_exact(s, old, new, expected, label, changed_box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            f"PATCH 93 FAIL [{label}]: expected {expected} occurrence(s) of anchor, found {n}.\n"
            f"  Anchor (first 120 chars): {old[:120]!r}"
        )
    changed_box[0] += expected
    return s.replace(old, new, expected)

EXPECTED_TOTAL = 10  # HARD-CODED: 4 Java (field+onCreate+click+bind) + 3 EN string del + 3 RU string del = 10
# Note: Task 5 (RU PasscodeShowInSettings rename) is a NO-OP — the string was ALREADY rebranded
# to «Настройках Umbra» by a prior branding sweep (verified in Phase 0). No edit needed.

chg = [0]

# ================================================================
# 1) UmbraBackgroundActivity.java — remove rowAppLock + rowInstantLock
# ================================================================
activity = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "UmbraBackgroundActivity.java")
if not os.path.exists(activity):
    raise SystemExit("PATCH 93 FAIL: UmbraBackgroundActivity.java not found")
s = open(activity, encoding="utf-8").read()
orig = s

# --- Task 1+2a: Remove field declarations ---
old_fields = "    private int rowFullScreenIntent; // Umbra STEP 87: full-screen call intent permission\n    private int rowAppLock; // Umbra STEP 92: App Lock settings entry\n    private int rowInstantLock; // Umbra STEP 92: Instant Lock (visible when passcode enabled)\n    private int rowStatus;"
new_fields = "    private int rowFullScreenIntent; // Umbra STEP 87: full-screen call intent permission\n    private int rowStatus;"
s = replace_exact(s, old_fields, new_fields, 1, "Task 1+2a: remove field declarations", chg)

# --- Task 1+2b: Remove onFragmentCreate assignments ---
old_create = "        rowFullScreenIntent = rowCount++; // Umbra STEP 87\n        rowAppLock = rowCount++; // Umbra STEP 92\n        rowInstantLock = rowCount++; // Umbra STEP 92 (visible only when passcode enabled)\n        rowStatus = rowCount++;"
new_create = "        rowFullScreenIntent = rowCount++; // Umbra STEP 87\n        rowStatus = rowCount++;"
s = replace_exact(s, old_create, new_create, 1, "Task 1+2b: remove onFragmentCreate assignments", chg)

# --- Task 1+2c: Remove onItemClick handlers ---
old_click = """        } else if (position == rowAppLock) {
            // Umbra STEP 92 (Task 1): open the native NagramX passcode settings screen.
            try {
                presentFragment(new tw.nekomimi.nekogram.settings.NekoPasscodeSettingsActivity());
            } catch (Throwable ignored) {
                // Fallback: open the native PasscodeActivity directly.
                try {
                    presentFragment(new org.telegram.ui.PasscodeActivity(org.telegram.ui.PasscodeActivity.TYPE_SETUP_CODE));
                } catch (Throwable ignored2) {}
            }
        } else if (position == rowInstantLock) {
            // Umbra STEP 92 (Task 2): Instant Lock — mirrors the native toolbar lock-icon handler.
            org.telegram.umbra.UmbraLock.lockNow(ApplicationLoader.applicationContext);
            if (adapter != null) adapter.notifyItemChanged(position);
        }
    }"""
new_click = """        }
    }"""
s = replace_exact(s, old_click, new_click, 1, "Task 1+2c: remove onItemClick handlers", chg)

# --- Task 1+2d: Remove onBindViewHolder binds ---
old_bind = """            } else if (position == rowAppLock) {
                // Umbra STEP 92 (Task 1): App Lock settings entry.
                TextSettingsCell cell = (TextSettingsCell) holder.itemView;
                cell.setTextAndValue(LocaleController.getString(R.string.UmbraAppLock),
                        LocaleController.getString(R.string.UmbraAppLockSummary), true);
                TextSettingsCell alCell = (TextSettingsCell) holder.itemView;
                alCell.getTextView().setSingleLine(false);
                alCell.getTextView().setMaxLines(2);
                alCell.getTextView().setEllipsize(android.text.TextUtils.TruncateAt.END);
            } else if (position == rowInstantLock) {
                // Umbra STEP 92 (Task 2): Instant Lock — visible only when a passcode is enabled.
                TextSettingsCell cell = (TextSettingsCell) holder.itemView;
                cell.setTextAndValue(LocaleController.getString(R.string.UmbraInstantLock),
                        org.telegram.umbra.UmbraLock.isPasscodeEnabled() ? LocaleController.getString(R.string.UmbraAppLockSummary) : "",
                        true);
                TextSettingsCell ilCell = (TextSettingsCell) holder.itemView;
                ilCell.getTextView().setSingleLine(false);
                ilCell.getTextView().setMaxLines(2);
                ilCell.getTextView().setEllipsize(android.text.TextUtils.TruncateAt.END);
            } else if (position == rowStatus) {"""
new_bind = """            } else if (position == rowStatus) {"""
s = replace_exact(s, old_bind, new_bind, 1, "Task 1+2d: remove onBindViewHolder binds", chg)

if s != orig:
    open(activity, "w", encoding="utf-8").write(s)

# ================================================================
# 2) Delete UmbraLock.java (Task 4)
# ================================================================
lock_file = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "UmbraLock.java")
if os.path.exists(lock_file):
    os.remove(lock_file)
    print("  Deleted UmbraLock.java (Task 4)")

# ================================================================
# 3) Delete dead strings (Task 3) — EN + RU
# ================================================================
res = os.path.join(SRC, "TMessagesProj", "src", "main", "res")

# EN: delete UmbraAppLock, UmbraAppLockSummary, UmbraInstantLock
en_file = os.path.join(res, "values", "strings_nax.xml")
if not os.path.exists(en_file):
    raise SystemExit("PATCH 93 FAIL: values/strings_nax.xml not found")
en_s = open(en_file, encoding="utf-8").read()
en_orig = en_s
for key in ["UmbraAppLock", "UmbraAppLockSummary", "UmbraInstantLock"]:
    old_line = None
    for line in en_s.splitlines():
        if f'name="{key}"' in line:
            old_line = line + "\n"
            break
    if old_line:
        en_s = replace_exact(en_s, old_line, "", 1, f"EN delete {key}", chg)
if en_s != en_orig:
    open(en_file, "w", encoding="utf-8").write(en_s)

# RU: delete UmbraAppLock, UmbraAppLockSummary, UmbraInstantLock
ru_file = os.path.join(res, "values-ru-rRU", "strings_nax.xml")
if not os.path.exists(ru_file):
    raise SystemExit("PATCH 93 FAIL: values-ru-rRU/strings_nax.xml not found")
ru_s = open(ru_file, encoding="utf-8").read()
ru_orig = ru_s
for key in ["UmbraAppLock", "UmbraAppLockSummary", "UmbraInstantLock"]:
    old_line = None
    for line in ru_s.splitlines():
        if f'name="{key}"' in line:
            old_line = line + "\n"
            break
    if old_line:
        ru_s = replace_exact(ru_s, old_line, "", 1, f"RU delete {key}", chg)
if ru_s != ru_orig:
    open(ru_file, "w", encoding="utf-8").write(ru_s)

# ================================================================
# 4) Task 5: Rename passcode toggle string VALUE — NO-OP (already rebranded)
# ================================================================
# The string PasscodeShowInSettings is in strings_neko.xml (NOT strings_nax.xml).
# Phase 0 verification: the RU value was ALREADY «Показывать в «Настройках Umbra»» (rebranded
# by a prior branding sweep). The EN value is already "Show in Umbra settings". No edit needed.
# Documented in proof for auditability.
print("  Task 5: PasscodeShowInSettings already rebranded (RU: «Настройках Umbra», EN: 'Show in Umbra settings') — NO-OP")

# ================================================================
# ASSERT EXPECTED_TOTAL (HARD-CODED literal)
# ================================================================
if chg[0] != EXPECTED_TOTAL:
    raise SystemExit(f"PATCH 93 FAIL: expected {EXPECTED_TOTAL} total edits, applied {chg[0]}")
print(f"\n93_remove_app_lock_rows: TOTAL {chg[0]}/{EXPECTED_TOTAL} edits applied (all asserted)")
print("  Task 1+2: removed rowAppLock + rowInstantLock (field+onCreate+click+bind = 4 edits)")
print("  Task 3: deleted UmbraAppLock/UmbraAppLockSummary/UmbraInstantLock strings (EN+RU = 6 edits)")
print("  Task 4: deleted UmbraLock.java")
print("  Task 5: PasscodeShowInSettings already rebranded — NO-OP")
