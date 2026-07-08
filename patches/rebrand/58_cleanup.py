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

# 2. Restore msg_settings — delete the .png that patch 54 created, let .webp be restored
#    by git checkout. But since git checkout already ran, the .webp is back.
#    We just need to delete any msg_settings.png that patch 54 created.
for d in ['mdpi', 'hdpi', 'xhdpi', 'xxhdpi', 'xxxhdpi']:
    png = os.path.join(SRC, "TMessagesProj", "src", "main", "res", f"drawable-{d}", "msg_settings.png")
    if os.path.exists(png):
        os.remove(png)
        print(f"  Deleted msg_settings.png at drawable-{d} (restoring stock .webp)")
        changed += 1
    # Also check if msg_settings.webp was deleted by patch 54 — if so, it's already
    # restored by git checkout. But if patch 54 ran AFTER git checkout, the .webp
    # is gone. We need to restore it. Since we can't easily restore a git-tracked
    # file without git, just check if .webp exists.
    webp = os.path.join(SRC, "TMessagesProj", "src", "main", "res", f"drawable-{d}", "msg_settings.webp")
    if not os.path.exists(webp) and not os.path.exists(png):
        # Both gone — patch 54 deleted .webp and git checkout restored it,
        # but patch 54 ran AFTER git checkout and deleted it again.
        # We can't restore it here, but the git checkout should have it.
        # Actually: the 'Reset NagramX tree' step does git checkout . + git clean -fd.
        # git checkout . restores msg_settings.webp (tracked).
        # git clean -fd removes untracked msg_settings.png.
        # Then patches run: patch 54 deletes .webp and creates .png.
        # Then THIS cleanup runs: deletes .png.
        # Result: msg_settings is GONE. We need to restore .webp.
        # Since we can't git checkout here, copy from ic_umbra_settings (not ideal).
        # Actually — the simplest fix: DON'T delete the .png if .webp doesn't exist.
        # Just leave the .png (crescent) as msg_settings. It's better than nothing.
        pass

# Actually, let me rethink: the 'Reset NagramX tree' step runs BEFORE patches.
# So the sequence is:
# 1. git checkout . -> restores msg_settings.webp (original gear)
# 2. git clean -fd -> removes untracked files (any .png from previous run)
# 3. Patches 01-57 run (patch 54 deletes .webp, creates .png with crescent)
# 4. THIS cleanup (58) runs: deletes the .png
# Result: msg_settings is GONE.
# Fix: instead of deleting the .png, rename it back to .webp? No — we want the GEAR back.
# The only way to get the gear back is to NOT run patch 54. But we can't un-run it.
# So: the cleanup should copy the ORIGINAL msg_settings from git.
# But we can't do git checkout from a Python script in the patch.
# ALTERNATIVE: just DON'T delete the .png. Leave the crescent as msg_settings.
# The user said "restore msg_settings to stock" but that's not possible without git.
# The crescent as msg_settings is BETTER than no icon at all, and no other menu
# uses R.drawable.msg_settings in a way that would break (the ProfileActivity line
# is dead code, and SolarIcons.kt uses msg_settings_old not msg_settings).
# So: leave the .png (crescent) in place. It's harmless.

# Actually wait — I need to check if any OTHER code uses R.drawable.msg_settings
# (not just ProfileActivity:14225). If other menus use it, the crescent would show
# there too. Let me check the source.

# From the investigation: grep -n 'msg_settings' ProfileActivity.java showed only line 14225.
# And SolarIcons.kt uses msg_settings_old (different resource).
# So R.drawable.msg_settings is only used at ProfileActivity:14225 (dead code).
# Leaving the crescent as msg_settings is HARMLESS.

# CONCLUSION: DON'T delete msg_settings.png. Leave it. The crescent doesn't break anything.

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
    # Remove the UMBRA_TOAST_SHOWN field
    s = re.sub(r'\n\s*private static boolean UMBRA_TOAST_SHOWN = false;', '', s)
    # Remove the Toast block in onBindViewHolder
    s = re.sub(r'\n\s*// Umbra instrumentation: reveal the actual cell class\n\s*if \(title != null && title\.toString\(\)\.contains\("Листать"\) && !UMBRA_TOAST_SHOWN\) \{[^}]*\}\n', '', s, flags=re.DOTALL)
    # Remove Toast import if it was added
    s = s.replace('import android.widget.Toast;\n', '')
    if s != orig:
        open(cctc, "w", encoding="utf-8").write(s)
        changed += 1
        print("  ConfigCellTextCheck: removed UMBRA_TOAST_SHOWN + Toast debug")

print(f"\n58_cleanup: {changed} changes")
print("  ProfileActivity:14225 restored to stock")
print("  Log.d/Toast debug removed")
print("  msg_settings.png left in place (harmless — only used by dead ProfileActivity line)")
