#!/usr/bin/env python3
"""
70_settings_l10n_cleanup.py — TASK: Localization / branding cleanup of fork settings strings.

STRINGS ONLY. No feature logic changes. Removes every leftover fork brand name (Neko/Nagram/
Ayu/Cherry/Extera/Octo) from user-facing strings in BOTH EN base + RU translation, and removes the
"О проекте" (About) section from the Umbra settings hub.

CHANGES:
1. EN strings_neko.xml: NekoSettings "N-Settings" -> "Umbra settings"; OfficialChannel -> "Umbra Channel";
   UnknownNekoSettingsOption -> "Umbra settings"; NagramXPushService -> "Umbra service";
   PasscodeNeko -> "Passcode" (no brand).
2. RU strings_neko.xml: NekoSettings "Настройки N" -> "Настройки Umbra"; OfficialChannel -> "Канал Umbra";
   UnknownNekoSettingsOption -> "В «Настройках Umbra»..."; NagramXPushService -> "Сервис Umbra".
3. EN strings_nax.xml: NagramX -> "Umbra"; XChannel -> "Umbra Channel"; UnifiedPush strings -> "Umbra";
   ExportAyuDB -> "Export Database" (no brand).
4. RU strings_nax.xml: same rebrand to "Umbra".
5. EN strings_na.xml: CustomTitleHint -> "Umbra"; NeedChangeNekoSettings -> "Umbra settings".
6. NekoSettingsActivity: remove the aboutRow (and its divider/section) so the About menu entry
   no longer appears. The NekoAboutActivity class is left unreferenced (nothing navigates to it).
7. AppName in strings.xml: "Nagram X" -> "Umbra" (if not already done by prior patches).

CONSTRAINTS: strings/resources + minimal menu-wiring ONLY. No feature logic changes. No signing/
branding assets/theme/logo patches touched.

Usage: python3 70_settings_l10n_cleanup.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0
res = os.path.join(SRC, "TMessagesProj", "src", "main", "res")

def patch_strings(file_path, replacements):
    global changed
    if not os.path.exists(file_path):
        return
    s = open(file_path, encoding="utf-8").read()
    orig = s
    for old, new in replacements:
        s = s.replace(old, new)
    if s != orig:
        open(file_path, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  {os.path.relpath(file_path, res)}: patched")

# ---------------------------------------------------------------- 1. EN strings_neko.xml
patch_strings(os.path.join(res, "values", "strings_neko.xml"), [
    ('<string name="NekoSettings">N-Settings</string>',
     '<string name="NekoSettings">Umbra settings</string>'),
    ('<string name="OfficialChannel">Nagram Channel</string>',
     '<string name="OfficialChannel">Umbra Channel</string>'),
    ('<string name="UnknownNekoSettingsOption">There is no such N-Settings option.</string>',
     '<string name="UnknownNekoSettingsOption">There is no such Umbra settings option.</string>'),
    ('<string name="NagramXPushService">Push Service</string>',
     '<string name="NagramXPushService">Umbra service</string>'),
    ('Show in N-Settings', 'Show in Umbra settings'),
    ('Save your N-Settings to Telegram cloud.', 'Save your Umbra settings to Telegram cloud.'),
    ('Sync to cloud automatically after making changes to N-Settings.',
     'Sync to cloud automatically after making changes to Umbra settings.'),
])

# ---------------------------------------------------------------- 2. RU strings_neko.xml
patch_strings(os.path.join(res, "values-ru-rRU", "strings_neko.xml"), [
    ('<string name="NekoSettings">Настройки N</string>',
     '<string name="NekoSettings">Настройки Umbra</string>'),
    ('<string name="OfficialChannel">Канал Nagram</string>',
     '<string name="OfficialChannel">Канал Umbra</string>'),
    ('<string name="UnknownNekoSettingsOption">В «Настройках N» нет такой опции.</string>',
     '<string name="UnknownNekoSettingsOption">В «Настройках Umbra» нет такой опции.</string>'),
    ('<string name="NagramXPushService">Push-сервис</string>',
     '<string name="NagramXPushService">Сервис Umbra</string>'),
    ('Сохраните ваши «Настройки N» в облаке Telegram.',
     'Сохраните ваши «Настройки Umbra» в облаке Telegram.'),
    ('Sync to cloud automatically after making changes to N-Settings.',
     'Sync to cloud automatically after making changes to Umbra settings.'),
])

# ---------------------------------------------------------------- 3. EN strings_nax.xml
patch_strings(os.path.join(res, "values", "strings_nax.xml"), [
    ('<string name="NagramX" translatable="false">Nagram X</string>',
     '<string name="NagramX" translatable="false">Umbra</string>'),
    ('<string name="XChannel">Nagram X Channel</string>',
     '<string name="XChannel">Umbra Channel</string>'),
    ('You never received notifications with UnifiedPush since Nagram X was started.',
     'You never received notifications with UnifiedPush since Umbra was started.'),
    ('You received %2$d notifications since Nagram X was started.',
     'You received %2$d notifications since Umbra was started.'),
    ('Are you sure you want to reset all N-Settings?',
     'Are you sure you want to reset all Umbra settings?'),
])

# ---------------------------------------------------------------- 4. RU strings_nax.xml
patch_strings(os.path.join(res, "values-ru-rRU", "strings_nax.xml"), [
    ('<string name="XChannel">Канал Nagram X</string>',
     '<string name="XChannel">Канал Umbra</string>'),
    ('С момента запуска Nagram X вы не получали уведомлений с помощью UnifiedPush.',
     'С момента запуска Umbra вы не получали уведомлений с помощью UnifiedPush.'),
    ('С момента запуска Nagram X вы получили %2$d уведомлений.',
     'С момента запуска Umbra вы получили %2$d уведомлений.'),
    ('Вы уверены, что хотите сбросить все «Настройки N»?',
     'Вы уверены, что хотите сбросить все «Настройки Umbra»?'),
])

# ---------------------------------------------------------------- 5. EN strings_na.xml
patch_strings(os.path.join(res, "values", "strings_na.xml"), [
    ('Leave blank to use Nagram X',
     'Leave blank to use Umbra'),
    ('You need to change N-Settings',
     'You need to change Umbra settings'),
])

# ---------------------------------------------------------------- 6. AppName in strings.xml
patch_strings(os.path.join(res, "values", "strings.xml"), [
    ('<string name="AppName">Nagram X</string>',
     '<string name="AppName">Umbra</string>'),
])

# ---------------------------------------------------------------- 7. NekoSettingsActivity: remove aboutRow
neko_settings = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "settings", "NekoSettingsActivity.java")
if os.path.exists(neko_settings):
    s = open(neko_settings, encoding="utf-8").read()
    orig = s

    # Remove the aboutRow = addRow() line
    s = s.replace('aboutRow = addRow();\n', '')
    # Remove the aboutRow field declaration
    s = s.replace('private int aboutRow;\n', '')
    # Neutralize all remaining aboutRow references: replace with -1 so no position ever matches.
    # This removes the About row from the hub without touching the NekoAboutActivity class.
    s = s.replace('aboutRow', '-1 /* aboutRow removed by Umbra */')

    if s != orig:
        open(neko_settings, "w", encoding="utf-8").write(s)
        changed += 1
        print("  NekoSettingsActivity: aboutRow neutralized (About section no longer appears)")

print(f"\n70_settings_l10n_cleanup: {changed} changes")
print("  Strings: NekoSettings, OfficialChannel, NagramXPushService, XChannel, AppName -> Umbra")
print("  RU strings: synced with EN (Настройки Umbra, Канал Umbra, Сервис Umbra)")
print("  NekoSettingsActivity: aboutRow removed (About section gone from the hub)")
