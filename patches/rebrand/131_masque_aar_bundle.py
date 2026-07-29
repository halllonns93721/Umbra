#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
131_masque_aar_bundle.py  Phase E  slice E.6c-1  bundle umbramasque.aar + gradle wiring

WHAT
  COPY  patches/rebrand/assets/umbramasque.aar -> <src>/TMessagesProj/libs/umbramasque.aar
        (sha256-pinned: 5aef4b66aa3c71f4b539fd2dbffa19facc57775beec17b063eb5b4453e8ba568)
  EDIT  settings.gradle          (+flatDir repo in dependencyResolutionManagement;
                                  repositoriesMode=FAIL_ON_PROJECT_REPOS forbids a
                                  project-level repositories{} block, so flatDir must
                                  live here)
  EDIT  TMessagesProj/build.gradle
                                  (+implementation(name:'umbramasque', ext:'aar')
                                   before `compileOnly fileTree('libs')`;
                                   verCode 1286 -> 1287)

WHY
  usque MASQUE engine ships as a self-contained gomobile .aar (classes.jar +
  jni/arm64-v8a/libgojni.so). Slice E.6b added the app-owned VpnService that does
  NOT depend on the .aar. This slice puts the .aar on the runtime classpath so the
  next slice (E.6c-2, patch 132: UmbraMasqueBackend) can reference mobile.Mobile /
  mobile.Tunnel / mobile.Protector. Bundle-only: NO Java references it yet, so the
  build validates the wiring (dependency resolution + .so packaging + verCode) in
  isolation -- mirroring how patch 109 bundled the AmneziaWG AAR as its own slice.

  The .aar is committed into the buildkit repo (owner decision) and copied into the
  NagramX tree at apply time behind a hard sha256 gate, so ORIGIN IS TRUTH (HR-14):
  the exact bytes that ship are the ones under version control.

[UNVERIFIED] resolves + packages + compiles -- flip after CI.
Forward-only, idempotent, hard-asserted edit counts.

Usage: python3 131_masque_aar_bundle.py <nagramx-src-root>
"""
import hashlib
import io
import os
import shutil
import sys

AAR_NAME = "umbramasque.aar"
AAR_SHA256 = "5aef4b66aa3c71f4b539fd2dbffa19facc57775beec17b063eb5b4453e8ba568"
EXPECTED_GRADLE_EDITS = 2    # implementation dep + verCode
EXPECTED_SETTINGS_EDITS = 1  # flatDir


def die(msg):
    raise SystemExit("[patch131] FATAL: " + msg)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def replace_exact(s, old, new, expected, label, box):
    n = s.count(old)
    if n != expected:
        die("anchor '" + label + "' expected " + str(expected) + " occ, found " + str(n))
    box.append(label)
    return s.replace(old, new, expected)


def read_text(path):
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_if_changed(path, content, label):
    if os.path.exists(path):
        with io.open(path, "r", encoding="utf-8") as f:
            if f.read() == content:
                print("[patch131] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch131] wrote " + label)


def copy_aar(src, patch_dir):
    asset = os.path.join(patch_dir, "assets", AAR_NAME)
    if not os.path.isfile(asset):
        die("bundled .aar missing from buildkit: " + asset)
    got = sha256_file(asset)
    if got != AAR_SHA256:
        die("bundled .aar sha256 mismatch: expected " + AAR_SHA256 + " got " + got)
    libs = os.path.join(src, "TMessagesProj", "libs")
    os.makedirs(libs, exist_ok=True)
    dst = os.path.join(libs, AAR_NAME)
    if os.path.isfile(dst) and sha256_file(dst) == AAR_SHA256:
        print("[patch131] libs/" + AAR_NAME + " already present + verified (idempotent)")
        return
    shutil.copyfile(asset, dst)
    out = sha256_file(dst)
    if out != AAR_SHA256:
        die("post-copy sha256 mismatch: " + out)
    print("[patch131] copied + sha256-verified libs/" + AAR_NAME)


SETTINGS_ANCHOR = "        google()\n        mavenCentral()\n    }"
SETTINGS_NEW = (
    "        google()\n"
    "        mavenCentral()\n"
    "        // Umbra MASQUE (usque) gomobile .aar lives in TMessagesProj/libs\n"
    "        // (patch 131, Phase E.6c). flatDir must be declared here, not in the\n"
    "        // module: NagramX pins repositoriesMode=FAIL_ON_PROJECT_REPOS which\n"
    "        // fails the build if a project declares its own repositories {}.\n"
    "        flatDir { dirs \"$rootDir/TMessagesProj/libs\" }\n"
    "    }"
)


def patch_settings(src):
    path = os.path.join(src, "settings.gradle")
    if not os.path.isfile(path):
        die("missing settings.gradle: " + path)
    t = read_text(path)
    if "flatDir" in t and "TMessagesProj/libs" in t:
        print("[patch131] settings.gradle flatDir already present (idempotent)")
        return
    box = []
    # `google()` with parens only occurs in the dependencyResolutionManagement
    # repositories block (pluginManagement uses `google { ... }`), so this anchor
    # is unambiguous.
    t = replace_exact(t, SETTINGS_ANCHOR, SETTINGS_NEW, 1,
                      "dependencyResolutionManagement flatDir", box)
    if len(box) != EXPECTED_SETTINGS_EDITS:
        die("settings edits expected " + str(EXPECTED_SETTINGS_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "settings.gradle")


DEP_MARKER = "    compileOnly fileTree('libs')"
DEP_NEW = (
    "    implementation(name: 'umbramasque', ext: 'aar') "
    "// Umbra MASQUE (usque) gomobile .aar (patch 131, Phase E.6c)\n"
    "    compileOnly fileTree('libs')"
)


def patch_gradle(src):
    path = os.path.join(src, "TMessagesProj", "build.gradle")
    if not os.path.isfile(path):
        die("missing build.gradle: " + path)
    t = read_text(path)
    box = []
    if "name: 'umbramasque'" in t:
        box.append("dep [already present]")
    else:
        t = replace_exact(t, DEP_MARKER, DEP_NEW, 1, "implementation umbramasque aar", box)
    old = "def verCode = 1286"
    new = "def verCode = 1287"
    if new in t and old not in t:
        box.append("verCode [already 1287]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1286->1287", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        die("usage: 131_masque_aar_bundle.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    patch_dir = os.path.dirname(os.path.abspath(__file__))
    print("[patch131] Phase E.6c-1: bundle umbramasque.aar + gradle flatDir wiring")
    copy_aar(src, patch_dir)
    patch_settings(src)
    patch_gradle(src)
    print("[patch131] done: libs/umbramasque.aar + settings flatDir + implementation dep + verCode 1287")


if __name__ == "__main__":
    main()
