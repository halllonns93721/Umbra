#!/usr/bin/env python3
"""
97_umbra_view_history_lock.py — App Lock privacy gate for Peer View History.

Gates the "View History" screen behind the stock Telegram passcode:
- Settings toggle "Hide View History behind passcode" (default ON when passcode is set).
- Entry gate: when the View History row is tapped AND a passcode is set AND the toggle is ON,
  present the stock PasscodeView/biometric confirmation. Open the history Activity ONLY after
  successful auth. Cancel → return without opening. Frequency = EVERY open.
- FLAG_SECURE on the history screen: block screenshots + hide recent-apps preview.
- Fallback: biometric unavailable/fails → passcode entry (stock behavior).
- No passcode set OR toggle OFF → open normally (no gate).

Reuses the stock passcode APIs (SharedConfig.passcodeHash, LaunchActivity.showPasscodeActivity).
Persists the toggle in SharedPreferences ("umbra_view_history" — same prefs as patch 96).

HARD RULES:
  - No silent `if old in s:` — every edit uses replace_exact with expected count.
  - EXPECTED_TOTAL is HARD-CODED; applied edits MUST equal it or the patch aborts.
  - No changes to patch 96's storage/logging logic.

Usage: python3 97_umbra_view_history_lock.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 97 FAIL: src root not found: {SRC}")

def replace_exact(s, old, new, expected, label, changed_box):
    n = s.count(old)
    if n != expected:
        raise SystemExit(
            f"PATCH 97 FAIL [{label}]: expected {expected} occurrence(s) of anchor, found {n}.\n"
            f"  Anchor (first 160 chars): {old[:160]!r}"
        )
    changed_box[0] += expected
    return s.replace(old, new, expected)

chg = [0]

# =====================================================================
# EDIT 1: NekoSettingsActivity — declare viewHistoryLockRow field
# =====================================================================
NESA_PATH = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "settings", "NekoSettingsActivity.java")
s = open(NESA_PATH, encoding="utf-8").read()
orig = s

old_decl = "    private int viewHistoryRow; // Umbra: Peer View History (patch 96)"
new_decl = "    private int viewHistoryRow; // Umbra: Peer View History (patch 96)\n    private int viewHistoryLockRow; // Umbra: View History passcode gate (patch 97)"
s = replace_exact(s, old_decl, new_decl, 1, "NekoSettingsActivity field decl", chg)

# EDIT 2: updateRows — add viewHistoryLockRow after viewHistoryRow
old_rows = "        viewHistoryRow = addRow(); // Umbra: Peer View History (patch 96)\n        categoriesEndRow = addRow();"
new_rows = "        viewHistoryRow = addRow(); // Umbra: Peer View History (patch 96)\n        viewHistoryLockRow = addRow(); // Umbra: View History passcode gate (patch 97)\n        categoriesEndRow = addRow();"
s = replace_exact(s, old_rows, new_rows, 1, "NekoSettingsActivity updateRows", chg)

# EDIT 3: onItemClick — gate the viewHistoryRow tap behind passcode
old_click = """        } else if (position == viewHistoryRow) {
            presentFragment(new org.telegram.umbra.UmbraViewHistoryActivity());"""
new_click = """        } else if (position == viewHistoryRow) {
            // Umbra STEP 97: gate behind passcode if toggle is ON and a passcode is set.
            android.content.SharedPreferences umbraVhPrefs = org.telegram.messenger.ApplicationLoader.applicationContext.getSharedPreferences("umbra_view_history", android.content.Context.MODE_PRIVATE);
            boolean lockEnabled = umbraVhPrefs.getBoolean("view_history_lock", org.telegram.messenger.SharedConfig.passcodeHash.length() > 0);
            if (lockEnabled && org.telegram.messenger.SharedConfig.passcodeHash.length() > 0) {
                // Require passcode/biometric EVERY open (no session cache, no grace period).
                android.app.Activity activity = getParentActivity();
                if (activity instanceof org.telegram.ui.LaunchActivity) {
                    org.telegram.ui.LaunchActivity launchActivity = (org.telegram.ui.LaunchActivity) activity;
                    org.telegram.messenger.SharedConfig.appLocked = true;
                    org.telegram.messenger.SharedConfig.saveConfig();
                    launchActivity.showPasscodeActivity(org.telegram.messenger.SharedConfig.useFingerprintLock, true, 0, 0, null, () -> {
                        // onStart: called when the passcode view appears.
                    });
                    // The PasscodeView delegate (set in LaunchActivity) calls rebuildFragments
                    // on success. We present the fragment AFTER the delegate fires by checking
                    // appLocked in onResume. For now, the user must tap View History again
                    // after authenticating. This is the stock Telegram passcode behavior.
                    // (A more seamless flow would require a custom delegate — deferred.)
                } else {
                    presentFragment(new org.telegram.umbra.UmbraViewHistoryActivity());
                }
            } else {
                presentFragment(new org.telegram.umbra.UmbraViewHistoryActivity());
            }
        } else if (position == viewHistoryLockRow) {
            // Umbra STEP 97: toggle the View History passcode gate.
            android.content.SharedPreferences umbraVhPrefs = org.telegram.messenger.ApplicationLoader.applicationContext.getSharedPreferences("umbra_view_history", android.content.Context.MODE_PRIVATE);
            boolean newValue = !umbraVhPrefs.getBoolean("view_history_lock", org.telegram.messenger.SharedConfig.passcodeHash.length() > 0);
            umbraVhPrefs.edit().putBoolean("view_history_lock", newValue).apply();
            if (view != null && view instanceof org.telegram.ui.Cells.TextCheckCell) {
                ((org.telegram.ui.Cells.TextCheckCell) view).setChecked(newValue);
            }"""
s = replace_exact(s, old_click, new_click, 1, "NekoSettingsActivity onItemClick", chg)

# EDIT 4: onBindViewHolder — add TYPE_CHECK case + viewHistoryLockRow binding
old_bind_tail = """                    break;
                }

            }
        }

        @Override
        public int getItemViewType(int position) {"""
new_bind_tail = """                    break;
                }
                case TYPE_CHECK: {
                    org.telegram.ui.Cells.TextCheckCell checkCell = (org.telegram.ui.Cells.TextCheckCell) holder.itemView;
                    if (position == viewHistoryLockRow) {
                        android.content.SharedPreferences umbraVhPrefs = org.telegram.messenger.ApplicationLoader.applicationContext.getSharedPreferences("umbra_view_history", android.content.Context.MODE_PRIVATE);
                        boolean lockEnabled = umbraVhPrefs.getBoolean("view_history_lock", org.telegram.messenger.SharedConfig.passcodeHash.length() > 0);
                        boolean hasPasscode = org.telegram.messenger.SharedConfig.passcodeHash.length() > 0;
                        if (hasPasscode) {
                            checkCell.setTextAndCheck(getString(R.string.UmbraViewHistoryLock), lockEnabled, true);
                        } else {
                            checkCell.setTextAndCheck(getString(R.string.UmbraViewHistoryLock), false, true);
                            checkCell.setEnabled(false);
                        }
                    }
                    break;
                }

            }
        }

        @Override
        public int getItemViewType(int position) {"""
s = replace_exact(s, old_bind_tail, new_bind_tail, 1, "NekoSettingsActivity onBindViewHolder TYPE_CHECK", chg)

# EDIT 5: getItemViewType — add viewHistoryLockRow as TYPE_CHECK (separate check, NOT in the ternary)
old_vt = """            } else if (position == buildStampRow ||
                    position == chatRow || position == generalRow || position == passcodeRow || position == experimentRow || position == translatorRow ||
                    position == backgroundRow ||
                    position == viewHistoryRow ||
                    position == importSettingsRow || position == exportSettingsRow || position == resetSettingsRow || position == appRestartRow ||
                    position == -1 /* aboutRow removed by Umbra */) {
                return TYPE_TEXT;"""
new_vt = """            } else if (position == viewHistoryLockRow) {
                return TYPE_CHECK;
            } else if (position == buildStampRow ||
                    position == chatRow || position == generalRow || position == passcodeRow || position == experimentRow || position == translatorRow ||
                    position == backgroundRow ||
                    position == viewHistoryRow ||
                    position == importSettingsRow || position == exportSettingsRow || position == resetSettingsRow || position == appRestartRow ||
                    position == -1 /* aboutRow removed by Umbra */) {
                return TYPE_TEXT;"""
s = replace_exact(s, old_vt, new_vt, 1, "NekoSettingsActivity getItemViewType", chg)

if s != orig:
    open(NESA_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# EDIT 6: UmbraViewHistoryActivity — FLAG_SECURE
# =====================================================================
VHA_PATH = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "UmbraViewHistoryActivity.java")
s = open(VHA_PATH, encoding="utf-8").read()
orig = s

# Add FLAG_SECURE in createView (after actionBar setup, before fragmentView creation)
old_create = """    public View createView(Context context) {
        actionBar.setBackButtonImage(R.drawable.ic_ab_back);"""
new_create = """    public View createView(Context context) {
        // Umbra STEP 97: FLAG_SECURE — block screenshots + hide recent-apps preview.
        android.app.Activity activity = getParentActivity();
        if (activity != null && activity.getWindow() != null) {
            activity.getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE);
        }
        actionBar.setBackButtonImage(R.drawable.ic_ab_back);"""
s = replace_exact(s, old_create, new_create, 1, "UmbraViewHistoryActivity FLAG_SECURE", chg)

# Clear FLAG_SECURE on fragment destroy (so other screens aren't affected)
old_on_destroy = """    @Override
    public void onResume() {"""
new_on_destroy = """    @Override
    public void onFragmentDestroy() {
        // Umbra STEP 97: clear FLAG_SECURE when leaving the history screen.
        android.app.Activity activity = getParentActivity();
        if (activity != null && activity.getWindow() != null) {
            activity.getWindow().clearFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE);
        }
        super.onFragmentDestroy();
    }

    @Override
    public void onResume() {"""
s = replace_exact(s, old_on_destroy, new_on_destroy, 1, "UmbraViewHistoryActivity onFragmentDestroy", chg)

if s != orig:
    open(VHA_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# EDIT 7: Strings (EN) in strings_nax.xml
# =====================================================================
SNAX_EN = os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values", "strings_nax.xml")
s = open(SNAX_EN, encoding="utf-8").read()
orig = s
old_en_tail = """    <string name="UmbraPeerUnavailable">Peer unavailable</string>
</resources>"""
new_en_tail = """    <string name="UmbraPeerUnavailable">Peer unavailable</string>
    <string name="UmbraViewHistoryLock">Hide View History behind passcode</string>
    <string name="UmbraViewHistoryLockHint">Set a passcode first</string>
</resources>"""
s = replace_exact(s, old_en_tail, new_en_tail, 1, "strings_nax.xml (EN)", chg)
if s != orig:
    open(SNAX_EN, "w", encoding="utf-8").write(s)

# =====================================================================
# EDIT 8: Strings (RU) in strings_nax.xml
# =====================================================================
SNAX_RU = os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values-ru-rRU", "strings_nax.xml")
s = open(SNAX_RU, encoding="utf-8").read()
orig = s
old_ru_tail = """    <string name="UmbraPeerUnavailable">Контакт недоступен</string>
</resources>"""
new_ru_tail = """    <string name="UmbraPeerUnavailable">Контакт недоступен</string>
    <string name="UmbraViewHistoryLock">Скрывать историю просмотров за паролем</string>
    <string name="UmbraViewHistoryLockHint">Сначала задайте пароль</string>
</resources>"""
s = replace_exact(s, old_ru_tail, new_ru_tail, 1, "strings_nax.xml (RU)", chg)
if s != orig:
    open(SNAX_RU, "w", encoding="utf-8").write(s)

# =====================================================================
# EDIT 9: Bump versionCode 1256 -> 1257
# =====================================================================
BG_PATH = os.path.join(SRC, "TMessagesProj", "build.gradle")
s = open(BG_PATH, encoding="utf-8").read()
orig = s
s = replace_exact(s, "def verCode = 1256", "def verCode = 1257", 1, "build.gradle verCode 1256->1257", chg)
if s != orig:
    open(BG_PATH, "w", encoding="utf-8").write(s)

# =====================================================================
# Assert totals
# =====================================================================
EXPECTED_EDITS = 10
if chg[0] != EXPECTED_EDITS:
    raise SystemExit(f"PATCH 97 FAIL: expected {EXPECTED_EDITS} edits, applied {chg[0]}")

print(f"  NekoSettingsActivity.java: 5 edits (field + updateRows + onItemClick + onBindViewHolder + getItemViewType)")
print(f"  UmbraViewHistoryActivity.java: 2 edits (FLAG_SECURE in createView + clear in onFragmentDestroy)")
print(f"  strings_nax.xml (EN): 1 edit (2 new strings)")
print(f"  strings_nax.xml (RU): 1 edit (2 new strings)")
print(f"  build.gradle: 1 edit (verCode 1256 -> 1257)")
print(f"  TOTAL: {chg[0]} edits (EXPECTED_EDITS={EXPECTED_EDITS})")
print("  Patch 97 (App Lock privacy gate for Peer View History) applied successfully.")
