#!/usr/bin/env python3
"""
46_text_overlap_shorten.py — Shorten the RU title + add Toast instrumentation.

The Toast instrumentation in the previous version broke compilation (field inserted
outside class body). This version inserts the field INSIDE the class and the Toast
inside onBindViewHolder properly.

Usage: python3 46_text_overlap_shorten.py <nagramx-src-root>
"""
import sys, os, re, glob

SRC = sys.argv[1]
changed = 0

# 1. Shorten the RU title in ALL string files
for strings_xml in glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "res", "values*", "strings*.xml")):
    s = open(strings_xml, encoding="utf-8").read()
    orig = s
    s = s.replace("Листать медиафайлы по нажатию", "Листать по нажатию")
    if s != orig:
        open(strings_xml, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  Shortened title in {os.path.relpath(strings_xml, SRC)}")

# 2. Add Toast instrumentation in ConfigCellTextCheck — safely inside the class
cctc = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "config", "cell", "ConfigCellTextCheck.java")
if os.path.exists(cctc):
    s = open(cctc, encoding="utf-8").read()
    orig = s
    
    # Add Toast import
    if 'import android.widget.Toast;' not in s:
        s = s.replace('import androidx.recyclerview.widget.RecyclerView;', 'import androidx.recyclerview.widget.RecyclerView;\nimport android.widget.Toast;')
    
    # Add the flag field INSIDE the class (after the class opening brace)
    if 'UMBRA_TOAST_SHOWN' not in s:
        # Find "public class ConfigCellTextCheck extends" and insert after the opening {
        class_match = re.search(r'(public class ConfigCellTextCheck[^{]*\{)', s)
        if class_match:
            insert_pos = class_match.end()
            s = s[:insert_pos] + '\n    private static boolean UMBRA_TOAST_SHOWN = false;' + s[insert_pos:]
    
    # Add Toast in onBindViewHolder — find the method and insert after the opening brace
    if 'UMBRA cell:' not in s:
        old_bind = '    public void onBindViewHolder(RecyclerView.ViewHolder holder) {\n'
        new_bind = '''    public void onBindViewHolder(RecyclerView.ViewHolder holder) {
        // Umbra instrumentation: reveal the actual cell class
        if (title != null && title.toString().contains("Листать") && !UMBRA_TOAST_SHOWN) {
            UMBRA_TOAST_SHOWN = true;
            try {
                Toast.makeText(holder.itemView.getContext(), "UMBRA cell: " + holder.itemView.getClass().getSimpleName(), Toast.LENGTH_LONG).show();
            } catch (Exception ignored) {}
        }
'''
        s = s.replace(old_bind, new_bind)
    
    if s != orig:
        open(cctc, "w", encoding="utf-8").write(s)
        changed += 1
        print("  ConfigCellTextCheck: added Toast instrumentation (inside class)")

print(f"\n46_text_overlap_shorten: {changed} files patched")
