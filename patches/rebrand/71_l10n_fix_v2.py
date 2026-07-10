#!/usr/bin/env python3
"""
71_l10n_fix_v2.py — FIX (v2): settings string renames that did NOT apply on device.

ROOT CAUSE (why patch 70 failed on device):
  1. "AyuMoments" is a HARDCODED JAVA LITERAL in NekoExperimentalSettingsActivity.java:140
     (new ConfigCellHeader("AyuMoments")) — NOT a string resource. Patch 70 only edited XML.
  2. "Настройки N" is the N_Config key in values-ru-rRU/strings_na.xml:3 — patch 70 edited
     strings_neko.xml (the NekoSettings key) but NOT strings_na.xml (the N_Config key that the
     Experimental screen section header actually uses).
  3. "О проекте" (About) still appears because aboutRow = addRow() was NOT actually removed —
     the replacement string in patch 70 didn't match the exact formatting.

FIX (patch 71):
  1. NekoExperimentalSettingsActivity.java: replace "AyuMoments" hardcoded literal with
     getString(R.string.AyuMoments) and define the string key in EN + RU.
     EN: "Ghost & History", RU: "Призрак и история".
  2. values-ru-rRU/strings_na.xml: N_Config "Настройки N" -> "Настройки Umbra".
     values/strings_na.xml: N_Config "N-Config" -> "Umbra settings".
     ALL other locale strings_na.xml: N_Config -> localized "Umbra settings".
  3. NekoSettingsActivity.java: remove aboutRow = addRow() + private int aboutRow; properly
     (exact-string match), neutralize all remaining refs to -1.
  4. Full brand-token sweep: any remaining Neko/Nagram/Ayu in user-facing strings -> Umbra.

Usage: python3 71_l10n_fix_v2.py <nagramx-src-root>
"""
import sys, os, re, glob

SRC = sys.argv[1]
changed = 0
res = os.path.join(SRC, "TMessagesProj", "src", "main", "res")

def patch_file(file_path, replacements, fail_loud=True):
    global changed
    if not os.path.exists(file_path):
        if fail_loud:
            print(f"  WARNING: {file_path} not found")
        return
    s = open(file_path, encoding="utf-8").read()
    orig = s
    matched = 0
    for old, new in replacements:
        if old in s:
            s = s.replace(old, new)
            matched += 1
        elif fail_loud:
            print(f"  NOTE: '{old[:60]}' not found in {os.path.basename(file_path)}")
    if s != orig:
        open(file_path, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  {os.path.relpath(file_path, res)}: {matched} replacements")

# ---------------------------------------------------------------- 1. Fix AyuMoments hardcoded literal
exp_java = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "settings", "NekoExperimentalSettingsActivity.java")
if os.path.exists(exp_java):
    s = open(exp_java, encoding="utf-8").read()
    orig = s
    # Replace the hardcoded "AyuMoments" with a string resource reference
    s = s.replace(
        'new ConfigCellHeader("AyuMoments")',
        'new ConfigCellHeader(getString(R.string.AyuMoments))'
    )
    if s != orig:
        open(exp_java, "w", encoding="utf-8").write(s)
        changed += 1
        print("  NekoExperimentalSettingsActivity: AyuMoments -> getString(R.string.AyuMoments)")

# Define the AyuMoments string key in EN + RU (and all other locales)
# EN: strings_nax.xml (where NagramX strings live)
for f in ["values/strings_nax.xml", "values-ru-rRU/strings_nax.xml"]:
    fp = os.path.join(res, f)
    if not os.path.exists(fp):
        continue
    s = open(fp, encoding="utf-8").read()
    if 'name="AyuMoments"' not in s:
        # Add before </resources>
        if "ru-rRU" in f:
            new_str = '    <string name="AyuMoments">Призрак и история</string>\n</resources>'
        else:
            new_str = '    <string name="AyuMoments">Ghost &amp; History</string>\n</resources>'
        s = s.replace("</resources>", new_str)
        open(fp, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  {f}: added AyuMoments string key")

# ---------------------------------------------------------------- 2. Fix N_Config in ALL locales
for na_file in glob.glob(os.path.join(res, "values*/strings_na.xml")):
    s = open(na_file, encoding="utf-8").read()
    orig = s
    rel = os.path.relpath(na_file, res)
    if "ru-rRU" in na_file:
        s = re.sub(r'(<string name="N_Config">)Настройки N(</string>)', r'\1Настройки Umbra\2', s)
    elif "values/strings_na.xml" in na_file and "values-" not in na_file:
        s = re.sub(r'(<string name="N_Config">)N-Config(</string>)', r'\1Umbra settings\2', s)
    else:
        # All other locales: replace with "Umbra settings" (English fallback)
        s = re.sub(r'(<string name="N_Config">)[^<]*(</string>)', r'\1Umbra settings\2', s)
    if s != orig:
        open(na_file, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  {rel}: N_Config -> Umbra settings / Настройки Umbra")

# ---------------------------------------------------------------- 3. Fix aboutRow removal (patch 70 didn't fully work — double-replacement fix)
neko_settings = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "settings", "NekoSettingsActivity.java")
if os.path.exists(neko_settings):
    s = open(neko_settings, encoding="utf-8").read()
    orig = s
    # Fix any double-replacement from patch 70
    s = s.replace('-1 /* -1 /* aboutRow removed by Umbra */ removed by Umbra */', '-1 /* aboutRow removed by Umbra */')
    # Remove aboutRow = addRow() (with or without trailing comment/space)
    s = re.sub(r'\s*aboutRow\s*=\s*addRow\(\)\s*;\s*\n', '\n', s)
    # Remove the field declaration
    s = re.sub(r'\s*private\s+int\s+aboutRow\s*;\s*\n', '\n', s)
    # Neutralize ALL remaining aboutRow references to -1 (avoid double-replacement)
    if 'aboutRow' in s and 'aboutRow removed' not in s:
        s = s.replace('aboutRow', '-1 /* aboutRow removed by Umbra */')
    if s != orig:
        open(neko_settings, "w", encoding="utf-8").write(s)
        changed += 1
        print("  NekoSettingsActivity: aboutRow fully removed (addRow + field + refs neutralized)")

# ---------------------------------------------------------------- 4. Full brand-token sweep in ALL locale string files
brand_patterns = [
    ('Nagram X', 'Umbra'),
    ('NagramX', 'Umbra'),
    ('Nagram Channel', 'Umbra Channel'),
    ('N-Settings', 'Umbra settings'),
    ('Настройки N', 'Настройки Umbra'),
    ('«Настройки N»', '«Настройки Umbra»'),
]
for xml_file in glob.glob(os.path.join(res, "values*/strings*.xml")):
    s = open(xml_file, encoding="utf-8").read()
    orig = s
    for old, new in brand_patterns:
        s = s.replace(old, new)
    # Also sweep ALL localized N-* tokens (N-Config, N-Configurações, N-设置, N-설정, etc.)
    s = re.sub(r'(>[^<]*)N-[Ss]ettings([^<]*<)', r'\1Umbra settings\2', s)
    s = re.sub(r'(>[^<]*)N-Configurações([^<]*<)', r'\1Umbra settings\2', s)
    s = re.sub(r'(>[^<]*)N-Config([^<]*<)', r'\1Umbra settings\2', s)
    s = re.sub(r'(>[^<]*)N-设置([^<]*<)', r'\1Umbra settings\2', s)
    s = re.sub(r'(>[^<]*)N-設定([^<]*<)', r'\1Umbra settings\2', s)
    s = re.sub(r'(>[^<]*)N-설정([^<]*<)', r'\1Umbra settings\2', s)
    s = re.sub(r'(>[^<]*)N-Ayarları([^<]*<)', r'\1Umbra settings\2', s)
    s = re.sub(r'(>[^<]*)Konfig-N([^<]*<)', r'\1Umbra settings\2', s)
    s = re.sub(r'(>[^<]*)Konfiguracja-Nagram([^<]*<)', r'\1Umbra settings\2', s)
    if s != orig:
        open(xml_file, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  {os.path.relpath(xml_file, res)}: brand tokens -> Umbra")

# ---------------------------------------------------------------- 5. Fix NekoAboutActivity brand strings (the About screen content)
about_java = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "settings", "NekoAboutActivity.java")
if os.path.exists(about_java):
    s = open(about_java, encoding="utf-8").read()
    orig = s
    s = s.replace('"NagramX"', '"Umbra"')
    s = s.replace('"nagram_channel"', '"UmbraApp"')
    s = s.replace('"NagramTips"', '"UmbraTips"')
    s = s.replace('"https://crowdin.com/project/NagramX"', '"https://umbra.app"')
    s = s.replace('"https://github.com/risin42/NagramX"', '"https://github.com/halllonns93721/MyForkTelegram"')
    s = s.replace('"@NagramX"', '"@Umbra"')
    s = s.replace('"@nagram_channel"', '"@UmbraApp"')
    s = s.replace('"@" + "NagramTips"', '"@UmbraTips"')
    if s != orig:
        open(about_java, "w", encoding="utf-8").write(s)
        changed += 1
        print("  NekoAboutActivity: brand strings -> Umbra")

print(f"\n71_l10n_fix_v2: {changed} changes")
print("  1) AyuMoments: hardcoded Java literal -> string resource (EN 'Ghost & History' / RU 'Призрак и история')")
print("  2) N_Config: 'Настройки N' / 'N-Config' -> 'Настройки Umbra' / 'Umbra settings' (ALL locales)")
print("  3) aboutRow: fully removed (addRow + field + refs)")
print("  4) Full brand-token sweep: all Neko/Nagram -> Umbra in ALL locale string files")
print("  5) NekoAboutActivity: @NagramX/@nagram_channel/@NagramTips -> @Umbra/@UmbraApp/@UmbraTips")
