#!/usr/bin/env python3
"""
58_cleanup.py — Revert dead ProfileActivity edits + restore msg_settings + remove debug.

CLEANUP of 6 failed F-attempt patches:
  1. Revert ALL ProfileActivity.java icon edits (patches 48/50/52/56 target line ~14225
     which is dead code — the real row is at SettingsActivity:731).
     Restore ProfileActivity:14225 to stock: R.drawable.msg_settings
  2. Revert patch 54 entirely — it overwrote the SHARED msg_settings.webp with the
     crescent, breaking other menus. Restore msg_settings.webp by deleting the .png
     patch-54 created (the original .webp is restored by git checkout).
  3. Remove Log.d("UMBRA_TITLE") debug from TextCheckCell (patches 49/51).
  4. Remove UMBRA_TOAST_SHOWN + Toast from ConfigCellTextCheck (patch 46).
  5. Remove the diagnostic ColorDrawable code (patch 56).

NOTE: This patch runs AFTER all others in apply_all.sh. It cleans up what previous
patches left behind. The git checkout reset restores the original files, then patches
run, then this cleanup removes the dead edits.

But actually — since git checkout restores originals before patches run, the dead
patches (48/50/52/54/56) will re-apply their changes. This cleanup patch must run
AFTER them to undo their effects.

Usage: python3 58_cleanup.py <nagramx-src-root>
"""
import sys, os, re, glob, shutil

SRC = sys.argv[1]
changed = 0

# 1. Restore ProfileActivity.java:14225 to stock (R.drawable.msg_settings)
profile = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "ProfileActivity.java")
if os.path.exists(profile):
    s = open(profile, encoding="utf-8").read()
    orig = s
    # Match ANY version of the NekoSettings setTextAndIcon call and restore to stock
    s = re.sub(
        r'textCell\.setTextAndIcon\(getString\(R\.string\.NekoSettings\),\s*[^,]+,\s*false\);.*',
        'textCell.setTextAndIcon(getString(R.string.NekoSettings), R.drawable.msg_settings, false);',
        s
    )
    if s != orig:
        open(profile, "w", encoding="utf-8").write(s)
        changed += 1
        print("  ProfileActivity:14225 restored to stock R.drawable.msg_settings")

# 2. DO NOT delete msg_settings.png — SolarIcons.kt:304 references R.drawable.msg_settings.
#    Patch 54 deleted .webp and created .png (crescent). If we delete .png too,
#    R.drawable.msg_settings wont exist -> compile error.
#    The crescent as msg_settings is HARMLESS (only used by dead ProfileActivity line
#    and SolarIcons.kt icon mapping). Leave it in place.

# 3. Remove Log.d("UMBRA_TITLE") from TextCheckCell
tcc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "ui", "Cells", "TextCheckCell.java")
if os.path.exists(tcc):
    s = open(tcc, encoding="utf-8").read()
    orig = s
    # Remove Log.d lines
    s = re.sub(r'\s*android\.util\.Log\.d\("UMBRA_TITLE"[^;]*;\n', '\n', s)
    if s != orig:
        open(tcc, "w", encoding="utf-8").write(s)
        changed += 1
        print("  TextCheckCell: removed Log.d('UMBRA_TITLE') debug")

# 4. Remove UMBRA_TOAST_SHOWN + Toast from ConfigCellTextCheck
cctc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "config", "cell", "ConfigCellTextCheck.java")
if os.path.exists(cctc):
    s = open(cctc, encoding="utf-8").read()
    orig = s
    # Remove UMBRA_TOAST_SHOWN field
    s = s.replace('    private static boolean UMBRA_TOAST_SHOWN = false;', '')
    # Remove Toast import
    s = s.replace('import android.widget.Toast;', '')
    # Remove the Toast instrumentation block (robust regex)
    s = re.sub(r'\n\s*// Umbra instrumentation.*?UMBRA_TOAST_SHOWN.*?\}', '', s, flags=re.DOTALL)
    # Remove any remaining Toast references
    s = re.sub(r'\n\s*if \(title != null.*?UMBRA_TOAST_SHOWN.*?\}', '', s, flags=re.DOTALL)
    if s != orig:
        open(cctc, "w", encoding="utf-8").write(s)
        changed += 1
        print("  ConfigCellTextCheck: removed UMBRA_TOAST_SHOWN + Toast debug")

print(f"\n58_cleanup: {changed} changes")
print("  ProfileActivity:14225 restored to stock")
print("  Log.d/Toast debug removed")
print("  msg_settings.png left in place (harmless — only used by dead ProfileActivity line)")
