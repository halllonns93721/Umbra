#!/usr/bin/env python3
"""
04_manifest.py — Patch AndroidManifest.xml for the Umbra rebrand.

Changes:
  1. <application android:icon="@mipmap/ic_launcher_nagram_blue"  ->  "@mipmap/ic_launcher_umbra"
  2. <application android:roundIcon="@mipmap/ic_launcher_nagram_blue_round"  ->  "@mipmap/ic_launcher_umbra_round"
  3. Insert 5 activity-alias entries for Umbra alternate icons (before </application>)

The 5 alternates:
  - umbra_hidden_u       (Hidden U)
  - umbra_total_eclipse  (Total Eclipse)
  - umbra_neon_ring      (Neon Ring)
  - umbra_crescent_overlap (Crescent Overlap)
  - umbra_detailed_eclipse (Detailed Eclipse)

All are enabled="false" by default; the user switches at runtime via
PackageManager.setComponentEnabledSetting(). The default icon is the MAIN
"3D Glassmorphism Eclipse" set on the <application> tag.

Usage: python3 04_manifest.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
manifest = os.path.join(SRC, "TMessagesProj", "src", "main", "AndroidManifest.xml")
s = open(manifest, encoding="utf-8").read()
orig = s

# 1. Default icon on <application> tag
s = s.replace(
    'android:icon="@mipmap/ic_launcher_nagram_blue"',
    'android:icon="@mipmap/ic_launcher_umbra"'
)
s = s.replace(
    'android:roundIcon="@mipmap/ic_launcher_nagram_blue_round"',
    'android:roundIcon="@mipmap/ic_launcher_umbra_round"'
)

# 2. Insert 5 activity-alias entries before </application>
alternates = [
    ("umbra_hidden_u",        "org.telegram.messenger.UmbraIconHiddenU"),
    ("umbra_total_eclipse",   "org.telegram.messenger.UmbraIconTotalEclipse"),
    ("umbra_neon_ring",       "org.telegram.messenger.UmbraIconNeonRing"),
    ("umbra_crescent_overlap","org.telegram.messenger.UmbraIconCrescentOverlap"),
    ("umbra_detailed_eclipse","org.telegram.messenger.UmbraIconDetailedEclipse"),
]

alias_template = '''        <!-- Umbra alternate icon: {label} -->
        <activity-alias
            android:enabled="false"
            android:name="{name}"
            android:targetActivity="org.telegram.ui.LaunchActivity"
            android:icon="@mipmap/ic_launcher_{slug}"
            android:roundIcon="@mipmap/ic_launcher_{slug}_round"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
                <category android:name="android.intent.category.MULTIWINDOW_LAUNCHER" />
            </intent-filter>
            <meta-data android:name="android.app.shortcuts" android:resource="@xml/shortcuts" />
        </activity-alias>
'''

aliases_block = "\n"
for slug, name in alternates:
    label = slug.replace("umbra_", "").replace("_", " ").title()
    aliases_block += alias_template.format(label=label, name=name, slug=slug)

# Insert before the last </application>
s = s[:s.rfind("</application>")] + aliases_block + s[s.rfind("</application>"):]

if s != orig:
    open(manifest, "w", encoding="utf-8").write(s)
    print("  patched AndroidManifest.xml:")
    print("    - <application> icon -> @mipmap/ic_launcher_umbra")
    print("    - <application> roundIcon -> @mipmap/ic_launcher_umbra_round")
    print(f"    - inserted {len(alternates)} activity-alias entries for Umbra alternates")
else:
    print("  WARNING: no changes made to AndroidManifest.xml — patterns not found?")
