package org.telegram.umbra;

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
        actionBar.setTitle(LocaleController.getString(R.string.UmbraBgTitle));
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
            // Umbra STEP 84 (block B root + F): start/stop NotificationsService DIRECTLY as a
            // foreground service. Bypasses ApplicationLoader.startPushService()'s
            // hasServices() early-return (which no-ops when FCM/Google Play Services is present —
            // the root cause of toggle ON == OFF on devices with GMS). Also requests
            // POST_NOTIFICATIONS at runtime on Android 13+ (without it the FGS notification is
            // silently dropped -> item 6 root).
            SharedPreferences prefs = MessagesController.getGlobalNotificationsSettings();
            boolean enabled = prefs.getBoolean("umbraKeepAlive", false);
            boolean nowOn = !enabled;
            prefs.edit().putBoolean("umbraKeepAlive", nowOn).putBoolean("pushService", nowOn).commit();
            if (nowOn) {
                requestPostNotificationsIfNeeded();
                startUmbraKeepAliveService();
            } else {
                stopUmbraKeepAliveService();
            }
            // Force adapter refresh so status updates immediately
            if (adapter != null) adapter.notifyDataSetChanged();
            adapter.notifyItemChanged(position);
            adapter.notifyItemChanged(rowStatus);
        } else if (position == rowDiscreetNotification) {
            SharedPreferences prefs = MessagesController.getGlobalNotificationsSettings();
            boolean enabled = prefs.getBoolean("umbraDiscreetNotification", false);
            prefs.edit().putBoolean("umbraDiscreetNotification", !enabled).commit();
            // Restart the service so the notification channel importance changes.
            // Umbra STEP 84: use the DIRECT restart path (startPushService no-ops on FCM).
            if (prefs.getBoolean("umbraKeepAlive", false)) {
                stopUmbraKeepAliveService();
                startUmbraKeepAliveService();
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

    /** Open the OEM-specific autostart/app-protection screen. TECNO/HiOS prioritized.
     *  Robust: tests each candidate with resolveActivity; if NONE resolves, shows an AlertDialog
     *  with manual steps (RU). Never silently opens App Info. */
    @SuppressLint("UnsafeProtectedIntentCall")
    private void openOemAutostart() {
        Context ctx = ApplicationLoader.applicationContext;
        PackageManager pm = ctx.getPackageManager();

        // Ordered candidate list — Transsion/HiOS FIRST (test device is Tecno Pova 5)
        String[][] candidates = {
            // Transsion / HiOS
            {"com.transsion.phonemaster", "com.transsion.phonemaster.autoboot.AutoBootActivity"},
            {"com.transsion.phonemaster", "com.transsion.phonemaster.autolaunch.AutoLaunchActivity"},
            {"com.transsion.phonemanager", "com.transsion.phonemanager.autoboot.AutoBootActivity"},
            {"com.transsion.autostartmanager", "com.transsion.autostartmanager.activity.AutoStartAppListActivity"},
            {"com.transsion.autostartmanager", "com.transsion.autostartmanager.activity.AutoStartActivity"},
            {"com.cathay.autostartmanager", "com.cathay.autostartmanager.activity.AutoStartManagerActivity"},
            {"com.transsion.autostartmanager", "com.transsion.autostartmanager.activity.AutoStartManagerActivity"},
            // Xiaomi
            {"com.miui.securitycenter", "com.miui.permcenter.autostart.AutoStartManagementActivity"},
            {"com.miui.securitycenter", "com.miui.permcenter.permissions.PermissionsEditorActivity"},
            // Oppo / Realme / OnePlus
            {"com.coloros.safecenter", "com.coloros.safecenter.permission.startup.StartupAppListActivity"},
            {"com.coloros.safecenter", "com.coloros.safecenter.startupapp.StartupAppListActivity"},
            // Vivo
            {"com.vivo.permissionmanager", "com.vivo.permissionmanager.activity.BgStartUpManagerActivity"},
            // Huawei / Honor
            {"com.huawei.systemmanager", "com.huawei.systemmanager.startupmgr.ui.StartupNormalAppListActivity"},
            // Samsung
            {"com.samsung.android.lool", "com.samsung.android.sm.ui.battery.BatteryActivity"},
        };

        for (String[] c : candidates) {
            try {
                Intent intent = new Intent();
                intent.setComponent(new android.content.ComponentName(c[0], c[1]));
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                if (pm.resolveActivity(intent, PackageManager.MATCH_DEFAULT_ONLY) != null) {
                    android.util.Log.d("UmbraBg", "Autostart resolved: " + c[0] + "/" + c[1]);
                    ctx.startActivity(intent);
                    return;
                }
            } catch (Exception ignored) {}
        }

        // NONE resolved — show AlertDialog with manual steps (RU)
        android.util.Log.d("UmbraBg", "No autostart manager resolved — showing manual steps dialog");
        try {
            new org.telegram.ui.ActionBar.AlertDialog.Builder(getContext(), 0)
                .setTitle("Автозапуск")
                .setMessage("Откройте «Диспетчер телефона» (Phone Master) → «Автозапуск приложений» и включите Umbra.\n\nЛибо: Настройки → Приложения → Специальный доступ → Автозапуск.")
                .setPositiveButton("Открыть настройки приложения", (d, w) -> {
                    try {
                        Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
                        intent.setData(Uri.parse("package:" + ctx.getPackageName()));
                        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                        ctx.startActivity(intent);
                    } catch (Exception ignored) {}
                })
                .setNegativeButton("Закрыть", null)
                .create()
                .show();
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
                cell.setTextAndValueAndCheck(LocaleController.getString(R.string.UmbraBgKeepRunning),
                        LocaleController.getString(R.string.UmbraBgKeepRunningDesc),
                        prefs.getBoolean("pushService", false), true, true);
            } else if (position == rowDiscreetNotification) {
                TextCheckCell cell = (TextCheckCell) holder.itemView;
                cell.setTextAndValueAndCheck(LocaleController.getString(R.string.UmbraBgDiscreetNotif),
                        LocaleController.getString(R.string.UmbraBgDiscreetNotifDesc),
                        prefs.getBoolean("umbraDiscreetNotification", false), true, true);
            } else if (position == rowBatteryOptimization) {
                TextSettingsCell cell = (TextSettingsCell) holder.itemView;
                boolean ignoring = isIgnoringBatteryOptimizations();
                cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgBatteryOpt), ignoring ? LocaleController.getString(R.string.UmbraBgBatteryExempt) : LocaleController.getString(R.string.UmbraBgBatteryTapExempt), true);
                    TextSettingsCell bgCell = (TextSettingsCell) holder.itemView;
                    bgCell.getTextView().setSingleLine(false);
                    bgCell.getTextView().setMaxLines(2);
                    bgCell.getTextView().setEllipsize(android.text.TextUtils.TruncateAt.END);
            } else if (position == rowAutostart) {
                TextSettingsCell cell = (TextSettingsCell) holder.itemView;
                cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgAutostart), LocaleController.getString(R.string.UmbraBgAutostartOpen), true);
                    TextSettingsCell asCell = (TextSettingsCell) holder.itemView;
                    asCell.getTextView().setSingleLine(false);
                    asCell.getTextView().setMaxLines(2);
                    asCell.getTextView().setEllipsize(android.text.TextUtils.TruncateAt.END);
            } else if (position == rowStatus) {
                TextDetailSettingsCell cell = (TextDetailSettingsCell) holder.itemView;
                boolean ignoring = isIgnoringBatteryOptimizations();
                boolean keepAlive = prefs.getBoolean("pushService", false);
                StringBuilder sb = new StringBuilder();
                sb.append(LocaleController.getString(R.string.UmbraBgStatus)).append(":\n");
                sb.append("  Фоновый сервис: ").append(UmbraBackgroundActivity.this.isServiceRunning() ? "да" : "нет").append("\n");
                sb.append("  ").append(LocaleController.getString(R.string.UmbraBgBatteryOpt)).append(": ").append(ignoring ? LocaleController.getString(R.string.UmbraBgBatteryExemptYes) : LocaleController.getString(R.string.UmbraBgBatteryExemptNo)).append("\n");
                sb.append("  Push-сервис: ").append(UmbraBackgroundActivity.this.hasPushService() ? "да" : "нет").append("\n");
                sb.append("  Соединение: ").append(UmbraBackgroundActivity.this.getConnectionState()).append("\n");
                sb.append(LocaleController.getString(R.string.UmbraBgAutostartHint));
                cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgStatus), sb.toString(), false);
            }
        }
    }

    private boolean isServiceRunning() {
        try {
            Context ctx = ApplicationLoader.applicationContext;
            android.app.ActivityManager am = (android.app.ActivityManager) ctx.getSystemService(Context.ACTIVITY_SERVICE);
            for (android.app.ActivityManager.RunningServiceInfo info : am.getRunningServices(Integer.MAX_VALUE)) {
                if (org.telegram.messenger.NotificationsService.class.getName().equals(info.service.getClassName())) {
                    return true;
                }
            }
        } catch (Exception ignored) {}
        return false;
    }

    private boolean hasPushService() {
        try {
            int status = com.google.android.gms.common.GoogleApiAvailability.getInstance()
                    .isGooglePlayServicesAvailable(ApplicationLoader.applicationContext);
            return status == com.google.android.gms.common.ConnectionResult.SUCCESS;
        } catch (Exception ignored) {}
        return false;
    }

    private String getConnectionState() {
        try {
            int state = org.telegram.tgnet.ConnectionsManager.getInstance(org.telegram.messenger.UserConfig.selectedAccount).getConnectionState();
            switch (state) {
                case org.telegram.tgnet.ConnectionsManager.ConnectionStateConnected: return "подключено";
                case org.telegram.tgnet.ConnectionsManager.ConnectionStateConnecting: return "подключается";
                case org.telegram.tgnet.ConnectionsManager.ConnectionStateWaitingForNetwork: return "ожидание сети";
                default: return "неизвестно";
            }
        } catch (Exception ignored) {}
        return "?";
    }

    /** Umbra STEP 84 (block F): request POST_NOTIFICATIONS at runtime on Android 13+.
     *  Without it the foreground-service notification is silently dropped by the system. */
    private void requestPostNotificationsIfNeeded() {
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                Context ctx = ApplicationLoader.applicationContext;
                if (android.content.pm.PackageManager.PERMISSION_GRANTED
                        != androidx.core.content.ContextCompat.checkSelfPermission(ctx, Manifest.permission.POST_NOTIFICATIONS)) {
                    if (getParentActivity() != null) {
                        androidx.core.app.ActivityCompat.requestPermissions(getParentActivity(),
                                new String[]{Manifest.permission.POST_NOTIFICATIONS}, 1100);
                    }
                }
            }
        } catch (Throwable ignored) {}
    }

    /** Umbra STEP 84 (block B): start NotificationsService DIRECTLY as a foreground service.
     *  Bypasses ApplicationLoader.startPushService()'s hasServices() early-return. */
    private void startUmbraKeepAliveService() {
        try {
            Context ctx = ApplicationLoader.applicationContext;
            Intent i = new Intent(ctx, org.telegram.messenger.NotificationsService.class);
            i.putExtra("umbra_keepalive", true);
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                ctx.startForegroundService(i);
            } else {
                ctx.startService(i);
            }
        } catch (Throwable ignored) {}
    }

    /** Umbra STEP 84 (block B): stop the Umbra keep-alive foreground service. */
    private void stopUmbraKeepAliveService() {
        try {
            Context ctx = ApplicationLoader.applicationContext;
            ctx.stopService(new Intent(ctx, org.telegram.messenger.NotificationsService.class));
        } catch (Throwable ignored) {}
    }

}
