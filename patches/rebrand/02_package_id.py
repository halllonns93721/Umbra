#!/usr/bin/env python3
"""
02_package_id.py — Change applicationId from nu.gpu.nagram to one.umbra.app.

Changes:
  - gradle.properties: APP_PACKAGE=nu.gpu.nagram  ->  APP_PACKAGE=one.umbra.app

NOTE: The google-services.json package_name patch that was here in rebrand-1
has been REMOVED. STEP 0.8 installs the real Firebase google-services.json
(via 12_fcm.py) that natively targets one.umbra.app. No json patching needed.

Usage: python3 02_package_id.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# 1. gradle.properties
gp = os.path.join(SRC, "gradle.properties")
s = open(gp, encoding="utf-8").read()
orig = s
s = re.sub(r'^APP_PACKAGE=.*$', 'APP_PACKAGE=one.umbra.app', s, flags=re.MULTILINE)
if s != orig:
    open(gp, "w", encoding="utf-8").write(s)
    changed += 1
    print(f"  patched gradle.properties: APP_PACKAGE=one.umbra.app")

print(f"\n02_package_id: patched {changed} files")
print("  (google-services.json is installed by 12_fcm.py — real Firebase project)")
