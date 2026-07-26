#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
125_warp_settings_toggle.py  Phase E  slice E.3a  WARP settings toggle + ConfSupplier

WHAT
  CREATE UmbraWarpActivity.java        dedicated "Umbra WARP" settings screen: one opt-in
                                       TextCheckCell toggle bound to
                                       UmbraWarpPolicy.PREF_KEY_ENGAGEMENT_ENABLED (persisted
                                       via MessagesController.getGlobalNotificationsSettings())
                                       plus a status detail row.
  CREATE UmbraWarpConfSuppliers.java   production ConfSupplier factory: provisions a .conf via
                                       UmbraWarpProvisioner.provision(...) (patch 118) and adapts
                                       it to UmbraWarpEngine.ConfSupplier (patch 124). Never
                                       returns null (provisioner falls back locally on any
                                       failure) -> needs NO VpnService / VPN consent.
  EDIT   NekoSettingsActivity.java     +warpRow: field + addRow + onItemClick + onBindViewHolder
                                       + getItemViewType = 5 edits.
  EDIT   values/strings_nax.xml        +6 EN strings.
  EDIT   values-ru-rRU/strings_nax.xml +6 RU strings.
  EDIT   TMessagesProj/build.gradle    verCode 1280 -> 1281.
  (apply_all.sh registers this step in a prior commit.)

WHY
  Slice E.2 (patch 124) added UmbraWarpEngine.reconcile() behind the BackendPort/ConfSupplier
  seams, but nothing drives it and there is no user-facing toggle. This slice adds the two
  VERIFIABLE, non-consent pieces of E.3: (1) a real ConfSupplier (provision -> conf; local
  fallback on failure, so NO VPN consent dialog), and (2) a settings toggle that persists the
  engagement preference. The LIVE bring-up -- real BackendPort (GoBackend + TunnelActionHandler),
  Config.parse, VpnService.prepare() consent and the reconcile() call -- is slice E.3b
  (patch 126), which needs a human on the device and is kept out of this slice.

DEFAULT = OFF (UmbraWarpPolicy.DEFAULT_ENGAGEMENT_ENABLED = false). Strictly opt-in.

HARD RULE (post-87 lesson): every str edit goes through replace_exact() which counts occurrences
  and die()s on mismatch; per-file EXPECTED_* totals are asserted. No silent `if old in s:` skips.

E1 NOTE (Build #248): the field-insertion anchor was originally a 2-line block (backgroundRow +
  buildStampRow fields); patch 81 interleaves umbraBgDiagnosed/umbraBgBound static fields, so the
  2-line literal did not match. Fixed to single-line, proven-unique substrings for edits 1 & 2.

Usage: python3 125_warp_settings_toggle.py <nagramx-src-root>
"""
import io
import os
import sys

EXPECTED_NEKO_EDITS = 5
EXPECTED_GRADLE_EDITS = 1


def die(msg):
    raise SystemExit("[patch125] FATAL: " + msg)


def replace_exact(s, old, new, expected, label, box):
    n = s.count(old)
    if n != expected:
        die("anchor '" + label + "' expected " + str(expected) + " occ, found " + str(n))
    box.append(label)
    return s.replace(old, new, expected)


def write_if_changed(path, content, label):
    if os.path.exists(path):
        with io.open(path, "r", encoding="utf-8") as f:
            if f.read() == content:
                print("[patch125] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch125] wrote " + label)


WARP_ACTIVITY_JAVA = r'''package org.telegram.umbra;

import android.content.Context;
import android.content.SharedPreferences;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;

import androidx.annotation.NonNull;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;

import org.telegram.messenger.LocaleController;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.R;
import org.telegram.ui.ActionBar.ActionBar;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Cells.TextCheckCell;
import org.telegram.ui.Cells.TextDetailSettingsCell;
import org.telegram.ui.Components.LayoutHelper;
import org.telegram.ui.Components.RecyclerListView;

import org.telegram.umbra.warp.UmbraWarpPolicy;

/**
 * UmbraWarpActivity -- patch 125 (Phase E.3a): dedicated "Umbra WARP" settings screen.
 *
 * A single opt-in toggle that persists the WARP engagement preference
 * (UmbraWarpPolicy.PREF_KEY_ENGAGEMENT_ENABLED) via the same global-notifications SharedPreferences
 * used by the keep-alive toggle, plus a status line. The LIVE tunnel bring-up (GoBackend +
 * VpnService consent + UmbraWarpEngine.reconcile) is wired in patch 126 (device-only); this screen
 * only records the user's intent. Default = OFF (strictly opt-in).
 */
public class UmbraWarpActivity extends BaseFragment implements RecyclerListView.OnItemClickListener {

    private RecyclerListView listView;
    private ListAdapter adapter;

    private int rowEngagement;
    private int rowStatus;
    private int rowCount;

    @Override
    public boolean onFragmentCreate() {
        super.onFragmentCreate();
        rowCount = 0;
        rowEngagement = rowCount++;
        rowStatus = rowCount++;
        return true;
    }

    @Override
    public View createView(Context context) {
        actionBar.setBackButtonImage(R.drawable.ic_ab_back);
        actionBar.setAllowOverlayTitle(true);
        actionBar.setTitle(LocaleController.getString(R.string.UmbraWarp));
        actionBar.setActionBarMenuOnItemClick(new ActionBar.ActionBarMenuOnItemClick() { @Override public void onItemClick(int id) { if (id == -1) finishFragment(); } });

        fragmentView = new FrameLayout(context);
        FrameLayout frameLayout = (FrameLayout) fragmentView;
        frameLayout.setBackgroundColor(Theme.getColor(Theme.key_windowBackgroundGray));

        listView = new RecyclerListView(context);
        listView.setLayoutManager(new LinearLayoutManager(context, LinearLayoutManager.VERTICAL, false));
        listView.setVerticalScrollBarEnabled(false);
        listView.setAdapter(adapter = new ListAdapter(context));
        listView.setOnItemClickListener(this);
        frameLayout.addView(listView, LayoutHelper.createFrame(LayoutHelper.MATCH_PARENT, LayoutHelper.MATCH_PARENT));
        return fragmentView;
    }

    @Override
    public void onItemClick(View view, int position) {
        if (position == rowEngagement) {
            // Umbra STEP 125 (Phase E.3a): persist the WARP engagement preference only. The live
            // tunnel bring-up (consent + GoBackend) is wired in patch 126.
            SharedPreferences prefs = MessagesController.getGlobalNotificationsSettings();
            boolean enabled = prefs.getBoolean(UmbraWarpPolicy.PREF_KEY_ENGAGEMENT_ENABLED, UmbraWarpPolicy.DEFAULT_ENGAGEMENT_ENABLED);
            prefs.edit().putBoolean(UmbraWarpPolicy.PREF_KEY_ENGAGEMENT_ENABLED, !enabled).commit();
            if (adapter != null) {
                adapter.notifyItemChanged(rowEngagement);
                adapter.notifyItemChanged(rowStatus);
            }
        }
    }

    @Override
    public void onResume() {
        super.onResume();
        if (adapter != null) {
            adapter.notifyDataSetChanged();
        }
    }

    private class ListAdapter extends RecyclerListView.SelectionAdapter {

        private final Context context;

        public ListAdapter(Context ctx) {
            context = ctx;
        }

        @Override
        public boolean isEnabled(RecyclerView.ViewHolder holder) {
            return holder.getItemViewType() == 0;
        }

        @Override
        public int getItemCount() {
            return rowCount;
        }

        @Override
        public int getItemViewType(int position) {
            if (position == rowEngagement) return 0; // check
            return 2; // detail (status)
        }

        @Override
        public RecyclerView.ViewHolder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
            View view;
            if (viewType == 0) {
                view = new TextCheckCell(context);
            } else {
                view = new TextDetailSettingsCell(context);
            }
            view.setLayoutParams(new RecyclerView.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
            return new RecyclerListView.Holder(view);
        }

        @Override
        public void onBindViewHolder(@NonNull RecyclerView.ViewHolder holder, int position) {
            SharedPreferences prefs = MessagesController.getGlobalNotificationsSettings();
            boolean enabled = prefs.getBoolean(UmbraWarpPolicy.PREF_KEY_ENGAGEMENT_ENABLED, UmbraWarpPolicy.DEFAULT_ENGAGEMENT_ENABLED);
            if (position == rowEngagement) {
                TextCheckCell cell = (TextCheckCell) holder.itemView;
                cell.setTextAndValueAndCheck(LocaleController.getString(R.string.UmbraWarpEngagement),
                        LocaleController.getString(R.string.UmbraWarpEngagementSummary),
                        enabled, true, true);
            } else if (position == rowStatus) {
                TextDetailSettingsCell cell = (TextDetailSettingsCell) holder.itemView;
                cell.setTextAndValue(LocaleController.getString(R.string.UmbraWarpStatusTitle),
                        LocaleController.getString(enabled ? R.string.UmbraWarpStatusOn : R.string.UmbraWarpStatusOff),
                        false);
            }
        }
    }
}
'''


WARP_CONF_SUPPLIERS_JAVA = r'''package org.telegram.umbra.warp;

import android.content.Context;
import android.os.Build;

import java.util.Locale;

import okhttp3.OkHttpClient;

/**
 * UmbraWarpConfSuppliers -- patch 125 (Phase E.3a).
 *
 * Production factory for {@link UmbraWarpEngine.ConfSupplier}. It provisions an AmneziaWG .conf on
 * demand via {@link UmbraWarpProvisioner#provision} (patch 118), which reuses/creates the persisted
 * WARP key pair, attempts live Cloudflare registration, and falls back to a local default .conf on
 * ANY failure -- so obtaining a config needs NO VpnService and NO VPN consent dialog, which is why
 * this piece belongs to the verifiable slice E.3a rather than the device-only slice E.3b.
 *
 * The returned supplier is consumed by patch 126, which wires it into
 * {@link UmbraWarpEngine#reconcile} together with the real BackendPort (GoBackend +
 * TunnelActionHandler) and the VpnService consent flow.
 */
public final class UmbraWarpConfSuppliers {

    private UmbraWarpConfSuppliers() {}

    /** Shared OkHttp client for WARP provisioning (created lazily, double-checked). */
    private static volatile OkHttpClient sClient;

    private static OkHttpClient client() {
        OkHttpClient c = sClient;
        if (c == null) {
            synchronized (UmbraWarpConfSuppliers.class) {
                c = sClient;
                if (c == null) {
                    c = new OkHttpClient();
                    sClient = c;
                }
            }
        }
        return c;
    }

    /**
     * Build a ConfSupplier that provisions on demand using the persisted WARP key pair. The
     * supplied .conf falls back to a local default on any failure, so get() never returns a broken
     * config for a reason other than a missing sealed key pair (which throws).
     *
     * @param ctx any Context (application context is used for the key store); may be null in tests
     * @return a ConfSupplier; the .conf it yields is null only if provisioning yields no result
     */
    public static UmbraWarpEngine.ConfSupplier forDevice(final Context ctx) {
        final Context app = ctx != null ? ctx.getApplicationContext() : null;
        return () -> {
            final UmbraWarpProvisioner.Result result = UmbraWarpProvisioner.provision(
                    app, client(), null, Locale.getDefault().toString(), Build.MODEL);
            return result == null ? null : result.conf;
        };
    }
}
'''


EN_STRINGS = (
    '    <string name="UmbraWarp">Umbra WARP</string>\n'
    '    <string name="UmbraWarpEngagement">Enable WARP</string>\n'
    '    <string name="UmbraWarpEngagementSummary">Route Umbra traffic through Cloudflare WARP (AmneziaWG). Opt-in and off by default. The VPN connection is set up on this device.</string>\n'
    '    <string name="UmbraWarpStatusTitle">Status</string>\n'
    '    <string name="UmbraWarpStatusOn">WARP engagement: ON (the connection is established on this device).</string>\n'
    '    <string name="UmbraWarpStatusOff">WARP engagement: OFF.</string>\n'
)

RU_STRINGS = (
    '    <string name="UmbraWarp">Umbra WARP</string>\n'
    '    <string name="UmbraWarpEngagement">Включить WARP</string>\n'
    '    <string name="UmbraWarpEngagementSummary">Направлять трафик Umbra через Cloudflare WARP (AmneziaWG). По желанию, по умолчанию выключено. VPN-подключение настраивается на этом устройстве.</string>\n'
    '    <string name="UmbraWarpStatusTitle">Статус</string>\n'
    '    <string name="UmbraWarpStatusOn">Задействование WARP: ВКЛ (подключение устанавливается на этом устройстве).</string>\n'
    '    <string name="UmbraWarpStatusOff">Задействование WARP: ВЫКЛ.</string>\n'
)


def patch_activity(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "UmbraWarpActivity.java")
    write_if_changed(path, WARP_ACTIVITY_JAVA, "UmbraWarpActivity.java")


def patch_conf_supplier(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp", "UmbraWarpConfSuppliers.java")
    write_if_changed(path, WARP_CONF_SUPPLIERS_JAVA, "UmbraWarpConfSuppliers.java")


def patch_neko(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "tw",
                        "nekomimi", "nekogram", "settings", "NekoSettingsActivity.java")
    if not os.path.isfile(path):
        die("missing NekoSettingsActivity.java: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        s = f.read()
    if "position == warpRow" in s:
        print("[patch125] NekoSettingsActivity warpRow present (idempotent)")
        return
    box = []
    # 1) field declaration -- single-line, proven-unique substring (the exact line patch 81 matched)
    s = replace_exact(s,
        "private int backgroundRow; // Umbra: Background operation",
        "private int backgroundRow; // Umbra: Background operation\n    private int warpRow; // Umbra STEP 125: Umbra WARP",
        1, "field warpRow", box)
    # 2) addRow -- single-line, proven-unique substring
    s = replace_exact(s,
        "backgroundRow = addRow(); // Umbra: Background operation",
        "backgroundRow = addRow(); // Umbra: Background operation\n        warpRow = addRow(); // Umbra STEP 125: Umbra WARP",
        1, "addRow warpRow", box)
    # 3) onItemClick (after backgroundRow branch; byte-exact vs patch 80 new_click)
    s = replace_exact(s,
        "        } else if (position == backgroundRow) {\n            presentFragment(new UmbraBackgroundActivity());\n        } else if (position == -1 /* aboutRow removed by Umbra */) {",
        "        } else if (position == backgroundRow) {\n            presentFragment(new UmbraBackgroundActivity());\n        } else if (position == warpRow) {\n            presentFragment(new org.telegram.umbra.UmbraWarpActivity());\n        } else if (position == -1 /* aboutRow removed by Umbra */) {",
        1, "onItemClick warpRow", box)
    # 4) onBindViewHolder TYPE_TEXT (after backgroundRow bind; byte-exact vs patch 80+81)
    s = replace_exact(s,
        "                    } else if (position == backgroundRow) {\n                        textCell.setTextAndIcon(\"Работа в фоне\", R.drawable.msg_permissions_solar, true);\n                        umbraBgBound = true;\n                    } else if (position == -1 /* aboutRow removed by Umbra */) {",
        "                    } else if (position == backgroundRow) {\n                        textCell.setTextAndIcon(\"Работа в фоне\", R.drawable.msg_permissions_solar, true);\n                        umbraBgBound = true;\n                    } else if (position == warpRow) {\n                        textCell.setTextAndIcon(\"Umbra WARP\", R.drawable.msg_permissions_solar, true);\n                    } else if (position == -1 /* aboutRow removed by Umbra */) {",
        1, "onBindViewHolder warpRow", box)
    # 5) getItemViewType TYPE_TEXT condition -- single-paren block = real getItemViewType (patch 81)
    s = replace_exact(s,
        "                    position == backgroundRow ||\n                    position == importSettingsRow || position == exportSettingsRow || position == resetSettingsRow || position == appRestartRow ||\n                    position == -1 /* aboutRow removed by Umbra */) {",
        "                    position == backgroundRow || position == warpRow ||\n                    position == importSettingsRow || position == exportSettingsRow || position == resetSettingsRow || position == appRestartRow ||\n                    position == -1 /* aboutRow removed by Umbra */) {",
        1, "getItemViewType warpRow", box)
    if len(box) != EXPECTED_NEKO_EDITS:
        die("neko edits expected " + str(EXPECTED_NEKO_EDITS) + " got " + str(len(box)))
    write_if_changed(path, s, "NekoSettingsActivity.java")
    print("[patch125] neko edits: " + ", ".join(box))


def patch_strings(src, locale_dir, block, label):
    path = os.path.join(src, "TMessagesProj", "src", "main", "res", locale_dir, "strings_nax.xml")
    if not os.path.isfile(path):
        die("missing strings file: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    if 'name="UmbraWarp"' in t:
        print("[patch125] " + label + " WARP strings present (idempotent)")
        return
    box = []
    t = replace_exact(t, "</resources>", block + "</resources>", 1, label + " WARP strings", box)
    write_if_changed(path, t, label + " strings_nax.xml")


def patch_gradle(src):
    path = os.path.join(src, "TMessagesProj", "build.gradle")
    if not os.path.isfile(path):
        die("missing build.gradle: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    old = "def verCode = 1280"
    new = "def verCode = 1281"
    if new in t and old not in t:
        box.append("verCode [already 1281]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1280->1281", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        die("usage: 125_warp_settings_toggle.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    print("[patch125] Phase E.3a: WARP settings toggle + ConfSupplier")
    patch_activity(src)
    patch_conf_supplier(src)
    patch_neko(src)
    patch_strings(src, "values", EN_STRINGS, "EN")
    patch_strings(src, "values-ru-rRU", RU_STRINGS, "RU")
    patch_gradle(src)
    print("[patch125] done: UmbraWarpActivity + UmbraWarpConfSuppliers + warpRow (5) + strings (EN+RU) + verCode 1281")


if __name__ == "__main__":
    main()
