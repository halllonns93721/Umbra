#!/usr/bin/env python3
"""
10_download_path.py — Change download folder "Nagram" -> "Umbra".

AndroidUtilities.java line 3671:
  storageDir = new File(Environment.getExternalStoragePublicDirectory(
      Environment.DIRECTORY_PICTURES), "Nagram");
-> "Umbra"

Also any other "Nagram" directory-name constants in source.

Usage: python3 10_download_path.py <nagramx-src-root>
"""
import sys, os, re, glob

SRC = sys.argv[1]
changed = 0

# Patch AndroidUtilities.java and any source using "Nagram" as a dir name
for src_file in glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "**", "*.java"), recursive=True) + \
                glob.glob(os.path.join(SRC, "TMessagesProj", "src", "main", "**", "*.kt"), recursive=True):
    s = open(src_file, encoding="utf-8").read()
    orig = s
    # Replace "Nagram" used as a directory/file name (in string literals)
    # but NOT "NagramX" or "Nagram X" or attribution
    def replace_dir(m):
        content = m.group(0)
        # Only replace standalone "Nagram" (not NagramX, not "Nagram X")
        content = re.sub(r'Nagram(?![Xx\w\s])', 'Umbra', content)
        return content
    s = re.sub(r'"[^"]*"', replace_dir, s)
    if s != orig:
        open(src_file, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  patched {os.path.relpath(src_file, SRC)}")

print(f"\n10_download_path: patched {changed} files")
print("  Download/save dir 'Nagram' -> 'Umbra'")
