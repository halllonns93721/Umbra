#!/usr/bin/env python3
"""
02_package_id.py — Change applicationId from nu.gpu.nagram to one.umbra.app.

Changes:
  - gradle.properties: APP_PACKAGE=nu.gpu.nagram  ->  APP_PACKAGE=one.umbra.app
  - TMessagesProj/google-services.json: all "package_name": "nu.gpu.nagram"  ->  "one.umbra.app"

FCM note: the google-services plugin validates that the json's package_name matches
applicationId. By changing both to one.umbra.app, the plugin generates a valid
values.xml and the build succeeds. However, the Firebase project ID / API key in
the json still belong to NagramX's Firebase project. At runtime, Firebase
registration will fail (package mismatch with the project), so FCM push will NOT
work. The app runs fine — Telegram falls back to its own background push
connection. The user must provide their own Firebase project for real FCM push.

Usage: python3 02_package_id.py <nagramx-src-root>
"""
import sys, os, re, json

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

# 2. google-services.json
gs = os.path.join(SRC, "TMessagesProj", "google-services.json")
if os.path.exists(gs):
    s = open(gs, encoding="utf-8").read()
    orig = s
    s = s.replace('"nu.gpu.nagram"', '"one.umbra.app"')
    if s != orig:
        open(gs, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  patched TMessagesProj/google-services.json: package_name -> one.umbra.app")

print(f"\n02_package_id: patched {changed} files")
print("  NOTE: FCM push will NOT work — google-services.json still references")
print("  NagramX's Firebase project. App builds + runs fine; Telegram falls back")
print("  to its own push connection. User must provide their own Firebase project.")
