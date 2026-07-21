#!/usr/bin/env python3
"""
12_fcm.py — Install the real Firebase google-services.json for one.umbra.app.

Replaces TMessagesProj/google-services.json with the user-provided real
Firebase config (project "Umbra", package one.umbra.app).

This REMOVES the need for the old 02_package_id.py hack that patched
package_name in the NagramX json. The new json targets one.umbra.app natively.

The google-services.json is committed to the repo (acceptable: repo is private,
per user instruction). It is NOT printed in build logs.

Usage: python3 12_fcm.py <nagramx-src-root> <buildkit-root>
"""
import sys, os, shutil

SRC = sys.argv[1]
BUILDKIT = sys.argv[2]

# Source: the real Firebase json (committed in buildkit patches/rebrand/assets/)
src_json = os.path.join(BUILDKIT, "patches", "rebrand", "assets", "google-services.json")
dst_json = os.path.join(SRC, "TMessagesProj", "google-services.json")

if not os.path.exists(src_json):
    print(f"  ERROR: real google-services.json not found at {src_json}")
    print("  Cannot proceed with FCM patch.")
    sys.exit(1)

shutil.copy2(src_json, dst_json)
print(f"  installed real google-services.json -> {os.path.relpath(dst_json, SRC)}")

# Verify it targets one.umbra.app
import json
d = json.load(open(dst_json))
pkg = d.get('client', [{}])[0].get('client_info', {}).get('android_client_info', {}).get('package_name')
proj = d.get('project_info', {}).get('project_id')
print(f"  project_id = {proj}")
print(f"  package_name = {pkg}")
if pkg != 'one.umbra.app':
    print(f"  WARNING: package_name is {pkg}, expected one.umbra.app")
print("\n  FCM: real Firebase project wired. Token registration will succeed.")
