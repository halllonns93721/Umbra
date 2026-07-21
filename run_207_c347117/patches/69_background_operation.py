#!/usr/bin/env python3
"""
69_background_operation.py — FEATURE: Background operation (reliable background delivery). P1.

Wires EXISTING NagramX keep-alive levers into one Umbra "Background operation" settings screen:
  - NotificationsService (foregroundServiceType=dataSync, already in manifest)
  - ApplicationLoader.startPushService() / stopPushService (pushService shared-prefs key)
  - Android battery-optimization exemption (ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS)
  - OEM autostart intent (Transsion/TECNO/HiOS prioritized, fallback to app-details)

NEW: UmbraBackgroundActivity.java — a BaseFragment settings screen with:
  1. Toggle "Keep running in background" -> enable/disable the foreground keep-alive service
     (wires ApplicationLoader.startPushService() / stopPushService via the pushService pref).
  2. Button "Disable battery optimization" -> ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS;
     status via isIgnoringBatteryOptimizations().
  3. Button "Auto-start (phone settings)" -> detect Build.MANUFACTURER, open the correct OEM
     autostart/app-protection screen (TECNO/HiOS prioritized); fallback to app-details.
  4. Toggle "Discreet service notification" -> minimal brand notification (IMPORTANCE_MIN).
  5. Status line: battery-exemption on/off; autostart hint.

NEW row in NekoSettingsActivity: "Background operation" -> opens UmbraBackgroundActivity.

MANIFEST: adds REQUEST_IGNORE_BATTERY_OPTIMIZATIONS permission (FOREGROUND_SERVICE,
FOREGROUND_SERVICE_DATA_SYNC, WAKE_LOCK, POST_NOTIFICATIONS already present).

DEFAULT = OFF (stock behavior unchanged). Everything opt-in. No telemetry. Local only.

Usage: python3 69_background_operation.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# ---------------------------------------------------------------- 1. Create UmbraBackgroundActivity.java
umbra_dir = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra")
os.makedirs(umbra_dir, exist_ok=True)
activity_file = os.path.join(umbra_dir, "UmbraBackgroundActivity.java")

activity_code = r'''package org.telegram.umbra;

import android.Manifest;
import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.PowerManager;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.LinearLayout;

import androidx.annotation.NonNull;
import androidx.core.content.ContextCompat;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.ApplicationLoader;
import org.telegram.messenger.LocaleController;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.R;
import org.telegram.messenger.SharedConfig;
import org.telegram.ui.ActionBar.ActionBar;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Cells.HeaderCell;
import org.telegram.ui.Cells.TextCheckCell;
import org.telegram.ui.Cells.TextDetailSettingsCell;
import org.telegram.ui.Cells.TextSettingsCell;
import org.telegram.ui.Components.LayoutHelper;
import org.telegram.ui.Components.RecyclerListView;

import java.util.ArrayList;

/**
 * UmbraBackgroundActivity — "Background operation" settings screen.
 *
 * Wires EXISTING NagramX keep-alive levers (NotificationsService + pushService pref +
 * ApplicationLoader.startPushService) into one Umbra screen, plus battery-optimization exemption
 * and OEM autostart intent (Transsion/TECNO/HiOS prioritized).
 *
 * Default = OFF (stock behavior). Everything opt-in. No telemetry. Local only.
 */
public class UmbraBackgroundActivity extends BaseFragment implements RecyclerListView.OnItemClickListener {

    private RecyclerListView listView;
    private ListAdapter adapter;

    private int rowKeepAlive;
    private int rowDiscreetNotification;
    private int rowBatteryOptimization;
    private int rowAutostart;
    private int rowStatus;
    private int rowCount;

    @Override
    public boolean onFragmentCreate() {
        super.onFragmentCreate();
        rowCount = 0;
        rowKeepAlive = rowCount++;
        rowDiscreetNotification = rowCount++;
        rowBatteryOptimization = rowCount++;
        rowAutostart = rowCount++;
        rowStatus = rowCount++;
        return true;
    }

    @Override
    public View createView(Context context) {
        actionBar.setBackButtonImage(R.drawable.ic_ab_back);
        actionBar.setAllowOverlayTitle(true);
        actionBar.setTitle("Background operation");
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
        if (position == rowKeepAlive) {
            SharedPreferences prefs = MessagesController.getGlobalNotificationsSettings();
            boolean enabled = prefs.getBoolean("pushService", false);
            prefs.edit().putBoolean("pushService", !enabled).commit();
            if (!enabled) {
                ApplicationLoader.startPushService();
            } else {
                try {
                    ApplicationLoader.applicationContext.stopService(
                            new Intent(ApplicationLoader.applicationContext,
                                    org.telegram.messenger.NotificationsService.class));
                } catch (Exception ignored) {}
            }
            adapter.notifyItemChanged(position);
            adapter.notifyItemChanged(rowStatus);
        } else if (position == rowDiscreetNotification) {
            SharedPreferences prefs = MessagesController.getGlobalNotificationsSettings();
            boolean enabled = prefs.getBoolean("umbraDiscreetNotification", false);
            prefs.edit().putBoolean("umbraDiscreetNotification", !enabled).commit();
            // Restart the service so the notification channel changes
            if (prefs.getBoolean("pushService", false)) {
                try {
                    ApplicationLoader.applicationContext.stopService(
                            new Intent(ApplicationLoader.applicationContext,
                                    org.telegram.messenger.NotificationsService.class));
                } catch (Exception ignored) {}
                ApplicationLoader.startPushService();
            }
            adapter.notifyItemChanged(position);
        } else if (position == rowBatteryOptimization) {
            try {
                Intent intent = new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS);
                intent.setData(Uri.parse("package:" + ApplicationLoader.applicationContext.getPackageName()));
                startActivityForResult(intent, 1001);
            } catch (Exception ignored) {}
        } else if (position == rowAutostart) {
            openOemAutostart();
        }
    }

    /** Open the OEM-specific autostart/app-protection screen. TECNO/HiOS prioritized. */
    @SuppressLint("UnsafeProtectedIntentCall")
    private void openOemAutostart() {
        String manufacturer = Build.MANUFACTURER != null ? Build.MANUFACTURER.toLowerCase() : "";
        Context ctx = ApplicationLoader.applicationContext;

        // Try OEM-specific intents first (Transsion/TECNO/HiOS prioritized)
        ArrayList<Intent> intents = new ArrayList<>();

        if (manufacturer.contains("tecno") || manufacturer.contains("transsion") || manufacturer.contains("infinix") || manufacturer.contains("itel")) {
            // HiOS / Transsion autostart management
            intents.add(new Intent().setComponent(new android.content.ComponentName("com.transsion.autostartmanager", "com.transsion.autostartmanager.activity.AutoStartAppListActivity")));
            intents.add(new Intent().setComponent(new android.content.ComponentName("com.transsion.autostartmanager", "com.transsion.autostartmanager.activity.AutoStartActivity")));
            intents.add(new Intent("com.transsion.autostartmanager.action.AUTO_START"));
        }
        if (manufacturer.contains("xiaomi") || manufacturer.contains("redmi")) {
            intents.add(new Intent().setComponent(new android.content.ComponentName("com.miui.securitycenter", "com.miui.permcenter.autostart.AutoStartManagementActivity")));
        }
        if (manufacturer.contains("samsung")) {
            intents.add(new Intent().setComponent(new android.content.ComponentName("com.samsung.android.lool", "com.samsung.android.sm.ui.battery.BatteryActivity")));
        }
        if (manufacturer.contains("huawei") || manufacturer.contains("honor")) {
            intents.add(new Intent().setComponent(new android.content.ComponentName("com.huawei.systemmanager", "com.huawei.systemmanager.startupmgr.ui.StartupNormalAppListActivity")));
        }
        if (manufacturer.contains("oppo") || manufacturer.contains("realme") || manufacturer.contains("oneplus")) {
            intents.add(new Intent().setComponent(new android.content.ComponentName("com.coloros.safecenter", "com.coloros.safecenter.permission.startup.StartupAppListActivity")));
            intents.add(new Intent().setComponent(new android.content.ComponentName("com.coloros.safecenter", "com.coloros.safecenter.startupapp.StartupAppListActivity")));
        }
        if (manufacturer.contains("vivo")) {
            intents.add(new Intent().setComponent(new android.content.ComponentName("com.vivo.permissionmanager", "com.vivo.permissionmanager.activity.BgStartUpManagerActivity")));
        }

        // Try each OEM intent, fallback to app-details
        for (Intent intent : intents) {
            try {
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                if (ctx.getPackageManager().resolveActivity(intent, 0) != null) {
                    ctx.startActivity(intent);
                    return;
                }
            } catch (Exception ignored) {}
        }

        // Fallback: application details settings
        try {
            Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
            intent.setData(Uri.parse("package:" + ctx.getPackageName()));
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            ctx.startActivity(intent);
        } catch (Exception ignored) {}
    }

    private boolean isIgnoringBatteryOptimizations() {
        try {
            PowerManager pm = (PowerManager) ApplicationLoader.applicationContext.getSystemService(Context.POWER_SERVICE);
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                return pm.isIgnoringBatteryOptimizations(ApplicationLoader.applicationContext.getPackageName());
            }
        } catch (Exception ignored) {}
        return true;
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
            return true;
        }

        @Override
        public int getItemCount() {
            return rowCount;
        }

        @Override
        public int getItemViewType(int position) {
            if (position == rowKeepAlive || position == rowDiscreetNotification) return 0; // check
            if (position == rowStatus) return 2; // detail
            return 1; // settings
        }

        @Override
        public RecyclerView.ViewHolder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
            View view;
            if (viewType == 0) {
                view = new TextCheckCell(context);
            } else if (viewType == 2) {
                view = new TextDetailSettingsCell(context);
            } else {
                view = new TextSettingsCell(context);
            }
            view.setLayoutParams(new RecyclerView.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
            return new RecyclerListView.Holder(view);
        }

        @SuppressLint("SetTextI18n")
        @Override
        public void onBindViewHolder(@NonNull RecyclerView.ViewHolder holder, int position) {
            SharedPreferences prefs = MessagesController.getGlobalNotificationsSettings();
            if (position == rowKeepAlive) {
                TextCheckCell cell = (TextCheckCell) holder.itemView;
                cell.setTextAndValueAndCheck("Keep running in background",
                        "Keeps a foreground service alive so Umbra reliably receives messages and calls in the background.",
                        prefs.getBoolean("pushService", false), true, true);
            } else if (position == rowDiscreetNotification) {
                TextCheckCell cell = (TextCheckCell) holder.itemView;
                cell.setTextAndValueAndCheck("Discreet service notification",
                        "Minimal, silent, brand-styled notification (no sound, no revealing text).",
                        prefs.getBoolean("umbraDiscreetNotification", false), true, true);
            } else if (position == rowBatteryOptimization) {
                TextSettingsCell cell = (TextSettingsCell) holder.itemView;
                boolean ignoring = isIgnoringBatteryOptimizations();
                cell.setTextAndValue("Disable battery optimization", ignoring ? "Exempt" : "Tap to exempt", true);
            } else if (position == rowAutostart) {
                TextSettingsCell cell = (TextSettingsCell) holder.itemView;
                cell.setTextAndValue("Auto-start (phone settings)", "Open OEM autostart screen", true);
            } else if (position == rowStatus) {
                TextDetailSettingsCell cell = (TextDetailSettingsCell) holder.itemView;
                boolean ignoring = isIgnoringBatteryOptimizations();
                boolean keepAlive = prefs.getBoolean("pushService", false);
                StringBuilder sb = new StringBuilder();
                sb.append("Keep-alive: ").append(keepAlive ? "ON" : "OFF").append("\n");
                sb.append("Battery exemption: ").append(ignoring ? "EXEMPT" : "NOT EXEMPT").append("\n");
                sb.append("Autostart: cannot be detected programmatically — open the OEM screen above and enable Umbra manually.");
                cell.setTextAndValue("Status", sb.toString(), false);
            }
        }
    }
}
'''
open(activity_file, "w", encoding="utf-8").write(activity_code)
changed += 1
print("  Created UmbraBackgroundActivity.java")

# ---------------------------------------------------------------- 2. Add row to NekoSettingsActivity
neko_settings = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "tw", "nekomimi", "nekogram", "settings", "NekoSettingsActivity.java")
if os.path.exists(neko_settings):
    s = open(neko_settings, encoding="utf-8").read()
    orig = s

    # Add import for UmbraBackgroundActivity
    if 'import org.telegram.umbra.UmbraBackgroundActivity;' not in s:
        s = s.replace(
            'import org.telegram.messenger.R;',
            'import org.telegram.messenger.R;\nimport org.telegram.umbra.UmbraBackgroundActivity;',
            1
        )

    # Add a backgroundRow field + row. Find the experimentRow = addRow() line and add after it.
    if 'backgroundRow = addRow();' not in s:
        s = s.replace(
            'experimentRow = addRow();',
            'experimentRow = addRow();\n        backgroundRow = addRow(); // Umbra: Background operation',
            1
        )
    # Add the field declaration
    if 'private int backgroundRow;' not in s:
        s = s.replace(
            'private int experimentRow;',
            'private int experimentRow;\n    private int backgroundRow; // Umbra: Background operation',
            1
        )

    # Add the click handler: case for backgroundRow -> presentFragment(new UmbraBackgroundActivity())
    # Find the experimentRow case and add after it
    if 'case experimentRow:' in s and 'backgroundRow' not in s.split('case experimentRow:')[1].split('case ')[0]:
        s = s.replace(
            'case experimentRow:',
            'case experimentRow:\n                    break;\n                case backgroundRow:\n                    presentFragment(new UmbraBackgroundActivity());',
            1
        )

    # Add the view-binding for the row (setTextAndValue or similar). Find where experimentRow is bound.
    if 'case experimentRow:' in s:
        # Add binding for backgroundRow
        s = s.replace(
            'case experimentRow:',
            'case backgroundRow:\n                    TextSettingsCell bgCell = (TextSettingsCell) holder.itemView;\n                    bgCell.setTextAndValue("Background operation", "Reliable background delivery", true);\n                    break;\n                case experimentRow:',
            1
        )

    if s != orig:
        open(neko_settings, "w", encoding="utf-8").write(s)
        changed += 1
        print("  NekoSettingsActivity: added 'Background operation' row -> UmbraBackgroundActivity")

# ---------------------------------------------------------------- 3. Manifest: add REQUEST_IGNORE_BATTERY_OPTIMIZATIONS
manifest = os.path.join(SRC, "TMessagesProj", "src", "main", "AndroidManifest.xml")
if os.path.exists(manifest):
    s = open(manifest, encoding="utf-8").read()
    orig = s
    if 'REQUEST_IGNORE_BATTERY_OPTIMIZATIONS' not in s:
        s = s.replace(
            '<uses-permission android:name="android.permission.WAKE_LOCK" />',
            '<uses-permission android:name="android.permission.WAKE_LOCK" />\n    <uses-permission android:name="android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS" />',
            1
        )
    if s != orig:
        open(manifest, "w", encoding="utf-8").write(s)
        changed += 1
        print("  AndroidManifest: added REQUEST_IGNORE_BATTERY_OPTIMIZATIONS permission")

print(f"\n69_background_operation: {changed} changes")
print("  1) UmbraBackgroundActivity.java — settings screen (keep-alive, battery-opt, OEM autostart, discreet notif)")
print("  2) NekoSettingsActivity — 'Background operation' row -> opens the new screen")
print("  3) AndroidManifest — REQUEST_IGNORE_BATTERY_OPTIMIZATIONS permission")
print("  Default = OFF (stock behavior). Wires EXISTING NotificationsService + pushService pref.")
