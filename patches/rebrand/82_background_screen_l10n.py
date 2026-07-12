#!/usr/bin/env python3
"""
82_background_screen_l10n.py — Localize UmbraBackgroundActivity to Russian + finalize build stamp + remove diagnostic.

1. LOCALIZE: Replace all hardcoded English strings in UmbraBackgroundActivity with string resources.
   Add EN keys to values/strings_nax.xml + RU keys to values-ru-rRU/strings_nax.xml.
   On a Russian-locale device, the screen displays entirely in Russian.

2. BUILD STAMP: Change from VERSION_NAME+versionCode to BuildConfig.UMBRA_BUILD (commit SHA + run number).

3. REMOVE UMBRA_BG diagnostic: delete Toast, Log.d, umbraBgDiagnosed, umbraBgBound. KEEP build stamp row.

Usage: python3 82_background_screen_l10n.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0
res = os.path.join(SRC, "TMessagesProj", "src", "main", "res")

# ---------------------------------------------------------------- 1. Add string resources
# EN (default)
en_strings = os.path.join(res, "values", "strings_nax.xml")
if os.path.exists(en_strings):
    s = open(en_strings, encoding="utf-8").read()
    if "UmbraBgTitle" not in s:
        keys = [
            ('UmbraBgTitle', 'Background operation'),
            ('UmbraBgKeepRunning', 'Keep running in background'),
            ('UmbraBgKeepRunningDesc', 'Keeps a foreground service alive so Umbra reliably receives messages and calls in the background.'),
            ('UmbraBgDiscreetNotif', 'Discreet service notification'),
            ('UmbraBgDiscreetNotifDesc', 'Minimal, silent, brand-styled notification (no sound, no revealing text).'),
            ('UmbraBgBatteryOpt', 'Disable battery optimization'),
            ('UmbraBgBatteryExempt', 'Exempt'),
            ('UmbraBgBatteryTapExempt', 'Tap to exempt'),
            ('UmbraBgAutostart', 'Auto-start (phone settings)'),
            ('UmbraBgAutostartOpen', 'Open OEM autostart settings'),
            ('UmbraBgStatus', 'Status'),
            ('UmbraBgKeepAliveOn', 'ON'),
            ('UmbraBgKeepAliveOff', 'OFF'),
            ('UmbraBgBatteryExemptYes', 'EXEMPT'),
            ('UmbraBgBatteryExemptNo', 'NOT EXEMPT'),
            ('UmbraBgAutostartHint', 'Autostart: cannot be detected programmatically — open the OEM screen above and enable Umbra manually.'),
        ]
        xml = "\n"
        for key, val in keys:
            xml += f'    <string name="{key}">{val}</string>\n'
        s = s.replace("</resources>", xml + "</resources>")
        open(en_strings, "w", encoding="utf-8").write(s)
        changed += 1
        print("  EN strings_nax.xml: added 16 UmbraBackground string keys")

# RU
ru_strings = os.path.join(res, "values-ru-rRU", "strings_nax.xml")
if os.path.exists(ru_strings):
    s = open(ru_strings, encoding="utf-8").read()
    if "UmbraBgTitle" not in s:
        keys = [
            ('UmbraBgTitle', 'Работа в фоне'),
            ('UmbraBgKeepRunning', 'Работать в фоне'),
            ('UmbraBgKeepRunningDesc', 'Держит фоновый сервис активным, чтобы Umbra надёжно получала сообщения и звонки в фоне.'),
            ('UmbraBgDiscreetNotif', 'Ненавязчивое уведомление'),
            ('UmbraBgDiscreetNotifDesc', 'Минимальное беззвучное уведомление в стиле приложения (без звука и раскрывающего текста).'),
            ('UmbraBgBatteryOpt', 'Отключить оптимизацию батареи'),
            ('UmbraBgBatteryExempt', 'Разрешить'),
            ('UmbraBgBatteryTapExempt', 'Разрешить'),
            ('UmbraBgAutostart', 'Автозапуск (настройки телефона)'),
            ('UmbraBgAutostartOpen', 'Открыть настройки'),
            ('UmbraBgStatus', 'Статус'),
            ('UmbraBgKeepAliveOn', 'ВКЛ'),
            ('UmbraBgKeepAliveOff', 'ВЫКЛ'),
            ('UmbraBgBatteryExemptYes', 'отключена'),
            ('UmbraBgBatteryExemptNo', 'НЕ отключена'),
            ('UmbraBgAutostartHint', 'Автозапуск: определить автоматически нельзя — откройте экран автозапуска выше и включите Umbra вручную.'),
        ]
        xml = "\n"
        for key, val in keys:
            xml += f'    <string name="{key}">{val}</string>\n'
        s = s.replace("</resources>", xml + "</resources>")
        open(ru_strings, "w", encoding="utf-8").write(s)
        changed += 1
        print("  RU strings_nax.xml: added 16 UmbraBackground string keys (Russian)")

# ---------------------------------------------------------------- 2. Localize UmbraBackgroundActivity.java
activity = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "UmbraBackgroundActivity.java")
if os.path.exists(activity):
    s = open(activity, encoding="utf-8").read()
    orig = s

    # Replace hardcoded English strings with getString(R.string.xxx)
    replacements = [
        ('actionBar.setTitle("Background operation");',
         'actionBar.setTitle(LocaleController.getString(R.string.UmbraBgTitle));'),
        ('cell.setTextAndValueAndCheck("Keep running in background",\n                        "Keeps a foreground service alive so Umbra reliably receives messages and calls in the background.",',
         'cell.setTextAndValueAndCheck(LocaleController.getString(R.string.UmbraBgKeepRunning),\n                        LocaleController.getString(R.string.UmbraBgKeepRunningDesc),'),
        ('cell.setTextAndValueAndCheck("Discreet service notification",\n                        "Minimal, silent, brand-styled notification (no sound, no revealing text).",',
         'cell.setTextAndValueAndCheck(LocaleController.getString(R.string.UmbraBgDiscreetNotif),\n                        LocaleController.getString(R.string.UmbraBgDiscreetNotifDesc),'),
        ('cell.setTextAndValue("Disable battery optimization", ignoring ? "Exempt" : "Tap to exempt", true);',
         'cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgBatteryOpt), ignoring ? LocaleController.getString(R.string.UmbraBgBatteryExempt) : LocaleController.getString(R.string.UmbraBgBatteryTapExempt), true);'),
        ('cell.setTextAndValue("Auto-start (phone settings)", "Open OEM autostart screen", true);',
         'cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgAutostart), LocaleController.getString(R.string.UmbraBgAutostartOpen), true);'),
        ('sb.append("Keep-alive: ").append(keepAlive ? "ON" : "OFF").append("\\n");',
         'sb.append(LocaleController.getString(R.string.UmbraBgStatus)).append(": ").append(keepAlive ? LocaleController.getString(R.string.UmbraBgKeepAliveOn) : LocaleController.getString(R.string.UmbraBgKeepAliveOff)).append("\\n");'),
        ('sb.append("Battery exemption: ").append(ignoring ? "EXEMPT" : "NOT EXEMPT").append("\\n");',
         'sb.append(LocaleController.getString(R.string.UmbraBgBatteryOpt)).append(": ").append(ignoring ? LocaleController.getString(R.string.UmbraBgBatteryExemptYes) : LocaleController.getString(R.string.UmbraBgBatteryExemptNo)).append("\\n");'),
        ('sb.append("Autostart: cannot be detected programmatically — open the OEM screen above and enable Umbra manually.");',
         'sb.append(LocaleController.getString(R.string.UmbraBgAutostartHint));'),
        ('cell.setTextAndValue("Status", sb.toString(), false);',
         'cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgStatus), sb.toString(), false);'),
    ]

    for old, new in replacements:
        if old in s:
            s = s.replace(old, new, 1)
        else:
            print(f"  NOTE: pattern not found: {old[:60]}...")

    # Add R import if not present
    if 'import org.telegram.messenger.R;' not in s:
        s = s.replace('import org.telegram.messenger.AndroidUtilities;',
                      'import org.telegram.messenger.AndroidUtilities;\nimport org.telegram.messenger.R;', 1)

    if s != orig:
        open(activity, "w", encoding="utf-8").write(s)
        changed += 1
        print("  UmbraBackgroundActivity: all strings -> getString(R.string.*)")

# ---------------------------------------------------------------- 3. Build stamp -> UMBRA_BUILD
neko = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "settings", "NekoSettingsActivity.java")
if os.path.exists(neko):
    s = open(neko, encoding="utf-8").read()
    orig = s

    # Change build stamp from VERSION_NAME+getBuildSuffix to BuildConfig.UMBRA_BUILD
    old_stamp = 'String buildStamp = "Build: " + org.telegram.messenger.BuildConfig.VERSION_NAME + "-" + getBuildSuffix();'
    new_stamp = 'String buildStamp = "Build: " + org.telegram.messenger.BuildConfig.UMBRA_BUILD;'
    if old_stamp in s:
        s = s.replace(old_stamp, new_stamp, 1)
        changed += 1
        print("  Build stamp: VERSION_NAME+versionCode -> BuildConfig.UMBRA_BUILD")

    # Remove UMBRA_BG diagnostic block (Toast + Log.d)
    diag_pat = re.compile(
        r'\n\s*// Umbra STEP 81: one-shot diagnostic.*?Toast\.makeText.*?catch \(Throwable ignored\) \{\}\n',
        re.DOTALL
    )
    if diag_pat.search(s):
        s = diag_pat.sub('\n', s, count=1)
        changed += 1
        print("  Removed UMBRA_BG diagnostic block (Toast + Log.d)")

    # Remove umbraBgDiagnosed field
    s = re.sub(r'\s*private static boolean umbraBgDiagnosed = false;[^\n]*\n', '\n', s)
    # Remove umbraBgBound field
    s = re.sub(r'\s*private static boolean umbraBgBound = false;[^\n]*\n', '\n', s)
    # Remove umbraBgBound = true; line in onBindViewHolder
    s = s.replace('                        umbraBgBound = true;\n', '')

    # Remove getBuildSuffix() method (no longer needed)
    getbuild_pat = re.compile(
        r'\n    private String getBuildSuffix\(\) \{.*?^\    \}\n',
        re.DOTALL | re.MULTILINE
    )
    if getbuild_pat.search(s):
        s = getbuild_pat.sub('\n', s, count=1)
        changed += 1
        print("  Removed getBuildSuffix() method (no longer needed)")

    # Fix dangling brace from patch 81's UMBRA_BG diagnostic removal.
    # The diagnostic block was inside updateRows(), and its removal left an extra '}'.
    # Pattern: "nSettingsEndRow = addRow();\n        }\n            }\n" should be
    #          "nSettingsEndRow = addRow();\n    }"
    s = s.replace(
        """        nSettingsEndRow = addRow();
        }
            }""",
        """        nSettingsEndRow = addRow();
    }"""
    )

print(f"\n82_background_screen_l10n: {changed} changes")
print("  1) String resources: 16 keys in EN + RU (values/strings_nax.xml + values-ru-rRU/strings_nax.xml)")
print("  2) UmbraBackgroundActivity: all hardcoded strings -> getString(R.string.*)")
print("  3) Build stamp: BuildConfig.UMBRA_BUILD (commit SHA + run number)")
print("  4) UMBRA_BG diagnostic removed (Toast, Log.d, umbraBgDiagnosed, umbraBgBound, getBuildSuffix)")
