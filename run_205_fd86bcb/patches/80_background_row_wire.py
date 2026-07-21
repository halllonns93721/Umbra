#!/usr/bin/env python3
"""
80_background_row_wire.py — Wire the "Работа в фоне" (Background operation) row so it actually renders.

ROOT CAUSE: Patch 69 declared `backgroundRow = addRow()` and the field, but the row was NOT wired into:
  1. onItemClick — no `else if (position == backgroundRow)` → tapping does nothing
  2. onBindViewHolder — no `else if (position == backgroundRow)` → no label/icon shown
  3. getItemViewType — backgroundRow not listed in TYPE_TEXT → cell type not recognized

The row existed in the row count but rendered as an empty cell with no label, no icon, no click.

FIX: Wire backgroundRow into all three methods in NekoSettingsActivity:
  1. onItemClick: `else if (position == backgroundRow) { presentFragment(new UmbraBackgroundActivity()); }`
  2. onBindViewHolder: `else if (position == backgroundRow) { textCell.setTextAndIcon("Работа в фоне", R.drawable.msg_permissions_solar, true); }`
     (reuses the permissions icon — appropriate for a background-operation/permissions row)
  3. getItemViewType: add `position == backgroundRow` to the TYPE_TEXT condition

The row appears in the "Настройки Umbra" (Umbra settings) hub, between "Экспериментальные" and "Импорт настроек".

Usage: python3 80_background_row_wire.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

neko = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "settings", "NekoSettingsActivity.java")
if os.path.exists(neko):
    s = open(neko, encoding="utf-8").read()
    orig = s

    # FIX 1: Wire backgroundRow into onItemClick
    old_click = """        } else if (position == -1 /* aboutRow removed by Umbra */) {
            presentFragment(new NekoAboutActivity());
        } else if (position == importSettingsRow) {"""

    new_click = """        } else if (position == backgroundRow) {
            presentFragment(new UmbraBackgroundActivity());
        } else if (position == -1 /* aboutRow removed by Umbra */) {
            presentFragment(new NekoAboutActivity());
        } else if (position == importSettingsRow) {"""

    if old_click in s:
        s = s.replace(old_click, new_click, 1)
        changed += 1
        print("  onItemClick: wired backgroundRow -> presentFragment(new UmbraBackgroundActivity())")
    elif "position == backgroundRow" in s and "UmbraBackgroundActivity" in s:
        print("  onItemClick: backgroundRow already wired (idempotent)")
    else:
        print("  WARNING: onItemClick insertion point not found")

    # FIX 2: Wire backgroundRow into onBindViewHolder (TYPE_TEXT case)
    old_bind = """                    } else if (position == -1 /* aboutRow removed by Umbra */) {
                        textCell.setTextAndIcon(getString(R.string.About), R.drawable.msg_info, true);
                    }"""

    new_bind = """                    } else if (position == backgroundRow) {
                        textCell.setTextAndIcon("Работа в фоне", R.drawable.msg_permissions_solar, true);
                    } else if (position == -1 /* aboutRow removed by Umbra */) {
                        textCell.setTextAndIcon(getString(R.string.About), R.drawable.msg_info, true);
                    }"""

    if old_bind in s:
        s = s.replace(old_bind, new_bind, 1)
        changed += 1
        print("  onBindViewHolder: wired backgroundRow label+icon ('Работа в фоне')")
    elif 'position == backgroundRow' in s.split('onBindViewHolder')[1] if 'onBindViewHolder' in s else False:
        print("  onBindViewHolder: backgroundRow already wired (idempotent)")
    else:
        print("  WARNING: onBindViewHolder insertion point not found")

    # FIX 3: Wire backgroundRow into getItemViewType (TYPE_TEXT condition)
    old_vt = """                    position == importSettingsRow || position == exportSettingsRow || position == resetSettingsRow || position == appRestartRow ||
                    position == -1 /* aboutRow removed by Umbra */)) {"""

    new_vt = """                    position == backgroundRow ||
                    position == importSettingsRow || position == exportSettingsRow || position == resetSettingsRow || position == appRestartRow ||
                    position == -1 /* aboutRow removed by Umbra */)) {"""

    if old_vt in s:
        s = s.replace(old_vt, new_vt, 1)
        changed += 1
        print("  getItemViewType: added backgroundRow to TYPE_TEXT condition")
    elif "position == backgroundRow" in s.split("getItemViewType")[1] if "getItemViewType" in s else False:
        print("  getItemViewType: backgroundRow already listed (idempotent)")
    else:
        print("  WARNING: getItemViewType insertion point not found")

    if s != orig:
        open(neko, "w", encoding="utf-8").write(s)

print(f"\n80_background_row_wire: {changed} changes")
print("  1) onItemClick: backgroundRow -> presentFragment(new UmbraBackgroundActivity())")
print("  2) onBindViewHolder: backgroundRow label 'Работа в фоне' + icon")
print("  3) getItemViewType: backgroundRow added to TYPE_TEXT")
print("  Row appears in 'Настройки Umbra' hub between 'Экспериментальные' and 'Импорт настроек'")
