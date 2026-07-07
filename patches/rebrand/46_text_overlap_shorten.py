#!/usr/bin/env python3
"""
46_text_overlap_shorten.py — Shorten the RU title to prevent wrapping + add Toast instrumentation.

The exact string "Листать медиафайлы по нажатию" is NOT in any source string file — it's likely
a server-side Telegram translation or a dynamically-generated string. The closest NagramX
setting is disableSwipeToNextChannel ("Отключить переход на следующий канал пролистыванием").

Since we can't find the exact string key, the user's APPROVED fallback is:
  1. Shorten ANY RU string containing "Листать медиафайлы по нажатию" -> "Листать по нажатию"
     across ALL res/values*/strings*.xml files.
  2. Add Toast instrumentation in ConfigCellTextCheck.onBindViewHolder to reveal the actual
     ViewHolder class on-device.

Usage: python3 46_text_overlap_shorten.py <nagramx-src-root>
"""
import sys, os, re, glob

SRC = sys.argv[1]
changed = 0

# 1. Shorten the RU title in ALL string files
for strings_xml in glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values*", "strings*.xml")):
    s = open(strings_xml, encoding="utf-8").read()
    orig = s
    # Replace "Листать медиафайлы по нажатию" -> "Листать по нажатию" in string VALUES
    s = s.replace("Листать медиафайлы по нажатию", "Листать по нажатию")
    if s != orig:
        open(strings_xml, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  Shortened title in {os.path.relpath(strings_xml, SRC)}")

# 2. Add Toast instrumentation in ConfigCellTextCheck.onBindViewHolder
cctc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "config", "cell", "ConfigCellTextCheck.java")
if os.path.exists(cctc):
    s = open(cctc, encoding="utf-8").read()
    orig = s
    # Add Toast import if not present
    if 'import android.widget.Toast;' not in s:
        s = s.replace('import androidx.recyclerview.widget.RecyclerView;', 'import androidx.recyclerview.widget.RecyclerView;\nimport android.widget.Toast;')
    # Add a static flag + Toast in onBindViewHolder
    if 'UMBRA_TOAST_SHOWN' not in s:
        # Add the flag field
        s = s.replace('public class ConfigCellTextCheck', 'private static boolean UMBRA_TOAST_SHOWN = false;\n    public class ConfigCellTextCheck')
        # Add Toast in onBindViewHolder after cell.setTextAndCheck / setTextAndValueAndCheck
        old_bind = '    public void onBindViewHolder(RecyclerView.ViewHolder holder) {'
        new_bind = '''    public void onBindViewHolder(RecyclerView.ViewHolder holder) {
        // Umbra instrumentation: reveal the actual cell class
        if (title != null && title.toString().contains("Листать") && !UMBRA_TOAST_SHOWN) {
            UMBRA_TOAST_SHOWN = true;
            try {
                Toast.makeText(holder.itemView.getContext(), "UMBRA cell: " + holder.itemView.getClass().getSimpleName(), Toast.LENGTH_LONG).show();
            } catch (Exception ignored) {}
        }'''
        s = s.replace(old_bind, new_bind)
    if s != orig:
        open(cctc, "w", encoding="utf-8").write(s)
        changed += 1
        print("  ConfigCellTextCheck: added Toast instrumentation")

print(f"\n46_text_overlap_shorten: {changed} files patched")
print("  Title shortened: 'Листать медиафайлы по нажатию' -> 'Листать по нажатию'")
print("  Toast instrumentation added to reveal the actual cell class")
