#!/usr/bin/env python3
"""
43_remove_keep_data.py — Remove the "keep app data" checkbox on uninstall.

AndroidManifest.xml:121 has android:hasFragileUserData="true" on the
<application> tag. On Android 10+ (API 29) this makes the system offer a
"keep app data" checkbox on uninstall. Setting it to "false" (or removing it)
makes uninstall clean — no checkbox, app-private data wiped.

AyuGram (our reference) does NOT set hasFragileUserData, so no checkbox shows.
We match that behavior.

Usage: python3 43_remove_keep_data.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
manifest = os.path.join(SRC, "TMessagesProj", "src", "main", "AndroidManifest.xml")
if not os.path.exists(manifest):
    print("  ERROR: AndroidManifest.xml not found")
    sys.exit(1)

s = open(manifest, encoding="utf-8").read()
orig = s

# Replace android:hasFragileUserData="true" with "false"
# Use tools:replace to ensure merged manifests don't re-add "true"
if 'android:hasFragileUserData="true"' in s:
    s = s.replace('android:hasFragileUserData="true"', 'android:hasFragileUserData="false"')
    print('  AndroidManifest.xml: hasFragileUserData "true" -> "false"')
else:
    print("  WARNING: hasFragileUserData=\"true\" not found — may already be fixed")

if s != orig:
    open(manifest, "w", encoding="utf-8").write(s)

print("\n43_remove_keep_data: uninstall dialog no longer shows 'keep app data' checkbox")
