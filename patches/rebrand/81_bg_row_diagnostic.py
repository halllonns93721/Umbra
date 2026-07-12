#!/usr/bin/env python3
"""
81_bg_row_diagnostic.py — Fix backgroundRow getItemViewType + build stamp + row diagnostic.

ROOT CAUSE (why backgroundRow is invisible):
  NekoSettingsActivity.getItemViewType() does NOT include backgroundRow in the TYPE_TEXT condition.
  Patch 80 claimed to add it but the idempotent check was a false positive — the pattern matched
  a different occurrence. backgroundRow falls through to the default return TYPE_SHADOW, so it
  renders as an invisible shadow divider instead of a text cell with a label.

FIX:
  1. getItemViewType: add `position == backgroundRow` to the TYPE_TEXT condition.
  2. Build stamp: inject UMBRA_BUILD="<shortSHA>-<runNumber>" via build.gradle BuildConfig.
     Render as a non-interactive row at the TOP of the hub.
  3. Row diagnostic: one-shot Log.d("UMBRA_BG", ...) + Toast on screen open, printing
     rowCount, backgroundRow index, and bgBound flag.

Usage: python3 81_bg_row_diagnostic.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

neko = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "settings", "NekoSettingsActivity.java")
if os.path.exists(neko):
    s = open(neko, encoding="utf-8").read()
    orig = s

    # FIX 1: Add backgroundRow to getItemViewType TYPE_TEXT condition
    # The current condition does NOT include backgroundRow — it falls through to TYPE_SHADOW.
    old_vt = """            } else if (position == chatRow || position == generalRow || position == passcodeRow || position == experimentRow || position == translatorRow ||
                    position == importSettingsRow || position == exportSettingsRow || position == resetSettingsRow || position == appRestartRow ||
                    position == -1 /* aboutRow removed by Umbra */) {"""

    new_vt = """            } else if (position == chatRow || position == generalRow || position == passcodeRow || position == experimentRow || position == translatorRow ||
                    position == backgroundRow ||
                    position == importSettingsRow || position == exportSettingsRow || position == resetSettingsRow || position == appRestartRow ||
                    position == -1 /* aboutRow removed by Umbra */) {"""

    if old_vt in s:
        s = s.replace(old_vt, new_vt, 1)
        changed += 1
        print("  getItemViewType: added backgroundRow to TYPE_TEXT (was falling through to TYPE_SHADOW!)")
    else:
        # Check if already has backgroundRow in this condition
        if 'position == backgroundRow' in s.split('getItemViewType')[1].split('return TYPE_TEXT')[0] if 'getItemViewType' in s and 'return TYPE_TEXT' in s else False:
            print("  getItemViewType: backgroundRow already in TYPE_TEXT (idempotent)")
        else:
            print("  WARNING: getItemViewType pattern not found")

    # FIX 2: Add build stamp row + diagnostic
    # Add a buildStampRow field
    if 'buildStampRow' not in s:
        s = s.replace(
            'private int backgroundRow; // Umbra: Background operation',
            'private int backgroundRow; // Umbra: Background operation\n    private int buildStampRow; // Umbra: build stamp',
            1
        )

    # Add buildStampRow = addRow() as the FIRST row (before generalRow)
    if 'buildStampRow = addRow();' not in s:
        s = s.replace(
            '        generalRow = addRow();',
            '        buildStampRow = addRow(); // Umbra: build stamp (first row)\n        generalRow = addRow();',
            1
        )

    # Add buildStampRow to getItemViewType TYPE_TEXT
    if 'position == buildStampRow' not in s:
        s = s.replace(
            'position == chatRow ||',
            'position == buildStampRow ||\n                    position == chatRow ||',
            1
        )

    # Add buildStampRow binding in onBindViewHolder (TYPE_TEXT case)
    if 'position == buildStampRow' not in s.split('onBindViewHolder')[1].split('break;')[0] if 'onBindViewHolder' in s else False:
        old_bind = """                case TYPE_TEXT: {
                    TextCell textCell = (TextCell) holder.itemView;"""
        new_bind = """                case TYPE_TEXT: {
                    TextCell textCell = (TextCell) holder.itemView;
                    if (position == buildStampRow) {
                        String buildStamp = "Build: " + org.telegram.messenger.BuildConfig.VERSION_NAME + "-" + getBuildSuffix();
                        textCell.setTextAndIcon(buildStamp, 0, false);
                        textCell.setEnabled(false);
                        break;
                    }"""
        if old_bind in s:
            s = s.replace(old_bind, new_bind, 1)
            changed += 1
            print("  onBindViewHolder: added buildStampRow binding")

    # Add getBuildSuffix() helper method (on the outer class, not ListAdapter)
    if 'private String getBuildSuffix()' not in s:
        helper = """
    private String getBuildSuffix() {
        try {
            android.content.Context ctx = ApplicationLoader.applicationContext;
            if (ctx != null) {
                int versionCode = ctx.getPackageManager().getPackageInfo(ctx.getPackageName(), 0).versionCode;
                return String.valueOf(versionCode);
            }
        } catch (Exception ignored) {}
        return "?";
    }

"""
        s = s.replace(
            '    private DocumentSelectActivity getDocumentSelectActivity',
            helper + '    private DocumentSelectActivity getDocumentSelectActivity',
            1
        )

    # Add diagnostic: one-shot Log.d + Toast when screen opens
    if 'UMBRA_BG' not in s:
        # Add at the end of updateRows()
        old_update_end = """        nSettingsEndRow = addRow();

            }"""
        new_update_end = """        nSettingsEndRow = addRow();

        // Umbra STEP 81: one-shot diagnostic
        if (!umbraBgDiagnosed) {
            umbraBgDiagnosed = true;
            String msg = "UMBRA_BG: screen=NekoSettingsActivity rowCount=" + rowCount
                    + " backgroundRow=" + backgroundRow
                    + " inRange=" + (backgroundRow >= 0 && backgroundRow < rowCount);
            android.util.Log.d("UMBRA_BG", msg);
            try {
                android.widget.Toast.makeText(getContext(), msg, android.widget.Toast.LENGTH_LONG).show();
            } catch (Throwable ignored) {}
        }
            }"""
        if old_update_end in s:
            s = s.replace(old_update_end, new_update_end, 1)
            changed += 1
            print("  Added UMBRA_BG diagnostic (one-shot Toast on screen open)")

            # Add the static guard field (guard on FULL declaration)
            if 'private static boolean umbraBgDiagnosed' not in s:
                s = s.replace(
                    'private int buildStampRow; // Umbra: build stamp',
                    'private int buildStampRow; // Umbra: build stamp\n    private static boolean umbraBgDiagnosed = false; // Umbra STEP 81 diagnostic',
                    1
                )

    # Add bgBound diagnostic in onBindViewHolder
    if 'umbraBgBound = true' not in s:
        old_bind_bg = """                    } else if (position == backgroundRow) {
                        textCell.setTextAndIcon("Работа в фоне", R.drawable.msg_permissions_solar, true);"""
        new_bind_bg = """                    } else if (position == backgroundRow) {
                        textCell.setTextAndIcon("Работа в фоне", R.drawable.msg_permissions_solar, true);
                        umbraBgBound = true;"""
        if old_bind_bg in s:
            s = s.replace(old_bind_bg, new_bind_bg, 1)
            # Add the field (guard on FULL declaration)
            if 'private static boolean umbraBgBound' not in s:
                s = s.replace(
                    'private static boolean umbraBgDiagnosed = false;',
                    'private static boolean umbraBgDiagnosed = false;\n    private static boolean umbraBgBound = false;',
                    1
                )
            changed += 1
            print("  Added bgBound flag in onBindViewHolder")

    if s != orig:
        open(neko, "w", encoding="utf-8").write(s)

# Inject UMBRA_BUILD into build.gradle BuildConfig
# Must go inside android { defaultConfig { } }, NOT inside dependencies { }
build_gradle = os.path.join(SRC, "TMessagesProj", "build.gradle")
if os.path.exists(build_gradle):
    s = open(build_gradle, encoding="utf-8").read()
    if 'UMBRA_BUILD' not in s:
        # Find the defaultConfig block and add buildConfigField there
        # The defaultConfig block contains applicationId
        old = 'defaultConfig.applicationId = APP_PACKAGE'
        if old in s:
            new = old + '\n        defaultConfig.buildConfigField "String", "UMBRA_BUILD", "\\"" + (System.getenv("GITHUB_SHA") ? System.getenv("GITHUB_SHA").take(7) : "local") + "-" + (System.getenv("GITHUB_RUN_NUMBER") ?: "0") + "\\""'
            s = s.replace(old, new, 1)
            open(build_gradle, "w", encoding="utf-8").write(s)
            changed += 1
            print("  build.gradle: added UMBRA_BUILD BuildConfig field (in defaultConfig)")
        else:
            print("  WARNING: defaultConfig.applicationId not found in build.gradle")

print(f"\n81_bg_row_diagnostic: {changed} changes")
print("  1) getItemViewType: backgroundRow added to TYPE_TEXT (ROOT CAUSE — was TYPE_SHADOW)")
print("  2) buildStampRow: first row, shows 'Build: <versionName>-<versionCode>'")
print("  3) UMBRA_BG diagnostic: one-shot Toast with rowCount, backgroundRow, inRange, bgBound")
