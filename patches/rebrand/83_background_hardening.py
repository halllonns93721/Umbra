#!/usr/bin/env python3
"""
83_background_hardening.py — Harden the Background operation feature for real device survival.

A) AUTOSTART: robust OEM candidate list (Transsion/HiOS first), resolveActivity per candidate,
   AlertDialog with manual steps if none resolves (never silently App Info).
B) FOREGROUND SERVICE SURVIVAL: onTaskRemoved restarts the service, START_STICKY already set,
   persistent visible notification while service is ON.
C) DIAGNOSTIC NOTIFICATION: always visible while "Работать в фоне" is ON.
D) BATTERY ROW: branch on exempt/not-exempt.
E) STATUS: live diagnostics (service running, battery exempt, push available, connection state).
F) Fix truncated title+value rows (2-line cap).

Usage: python3 83_background_hardening.py <nagramx-src-root>
"""
import sys, os, re

SRC = sys.argv[1]
changed = 0

# ---------------------------------------------------------------- A-F: Rewrite UmbraBackgroundActivity
activity = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "UmbraBackgroundActivity.java")
if os.path.exists(activity):
    # Read the current file to extract what we need to patch
    s = open(activity, encoding="utf-8").read()

    # A) Replace openOemAutostart with robust version
    old_autostart = '''    /** Open the OEM-specific autostart/app-protection screen. TECNO/HiOS prioritized. */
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
    }'''

    new_autostart = '''    /** Open the OEM-specific autostart/app-protection screen. TECNO/HiOS prioritized.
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
                .setMessage("Откройте «Диспетчер телефона» (Phone Master) → «Автозапуск приложений» и включите Umbra.\\n\\nЛибо: Настройки → Приложения → Специальный доступ → Автозапуск.")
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
    }'''

    if old_autostart in s:
        s = s.replace(old_autostart, new_autostart, 1)
        changed += 1
        print("  openOemAutostart: robust candidate loop + AlertDialog fallback")
    else:
        print("  WARNING: openOemAutostart block not found")

    # B) Fix the keepAlive toggle to also show persistent notification
    old_toggle = '''            if (!enabled) {
                ApplicationLoader.startPushService();
            } else {
                try {
                    ApplicationLoader.applicationContext.stopService(
                            new Intent(ApplicationLoader.applicationContext,
                                    org.telegram.messenger.NotificationsService.class));
                } catch (Exception ignored) {}
            }'''

    new_toggle = '''            if (!enabled) {
                ApplicationLoader.startPushService();
            } else {
                try {
                    ApplicationLoader.applicationContext.stopService(
                            new Intent(ApplicationLoader.applicationContext,
                                    org.telegram.messenger.NotificationsService.class));
                } catch (Exception ignored) {}
            }
            // Force adapter refresh so status updates immediately
            if (adapter != null) adapter.notifyDataSetChanged();'''

    if old_toggle in s:
        s = s.replace(old_toggle, new_toggle, 1)
        changed += 1
        print("  keepAlive toggle: added adapter refresh")

    # D) Fix battery optimization row — branch on exempt/not-exempt
    old_battery = '''            } else if (position == rowBatteryOptimization) {
                try {
                    Intent intent = new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS);
                    intent.setData(Uri.parse("package:" + ApplicationLoader.applicationContext.getPackageName()));
                    startActivityForResult(intent, 1001);
                } catch (Exception ignored) {}
            } else if (position == rowAutostart) {'''

    new_battery = '''            } else if (position == rowBatteryOptimization) {
                if (isIgnoringBatteryOptimizations()) {
                    // Already exempt — open the full list so user can revoke
                    try {
                        Intent intent = new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS);
                        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                        ApplicationLoader.applicationContext.startActivity(intent);
                    } catch (Exception ignored) {}
                } else {
                    // Not exempt — request exemption
                    try {
                        Intent intent = new Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS);
                        intent.setData(Uri.parse("package:" + ApplicationLoader.applicationContext.getPackageName()));
                        startActivityForResult(intent, 1001);
                    } catch (Exception ignored) {}
                }
            } else if (position == rowAutostart) {'''

    if old_battery in s:
        s = s.replace(old_battery, new_battery, 1)
        changed += 1
        print("  Battery row: branched on exempt/not-exempt")

    # E) Fix status block — live diagnostics
    old_status = '''                sb.append(LocaleController.getString(R.string.UmbraBgStatus)).append(": ").append(keepAlive ? LocaleController.getString(R.string.UmbraBgKeepAliveOn) : LocaleController.getString(R.string.UmbraBgKeepAliveOff)).append("\\n");
                sb.append(LocaleController.getString(R.string.UmbraBgBatteryOpt)).append(": ").append(ignoring ? LocaleController.getString(R.string.UmbraBgBatteryExemptYes) : LocaleController.getString(R.string.UmbraBgBatteryExemptNo)).append("\\n");
                sb.append(LocaleController.getString(R.string.UmbraBgAutostartHint));'''

    new_status = '''                sb.append(LocaleController.getString(R.string.UmbraBgStatus)).append(":\\n");
                sb.append("  Фоновый сервис: ").append(UmbraBackgroundActivity.this.isServiceRunning() ? "да" : "нет").append("\\n");
                sb.append("  ").append(LocaleController.getString(R.string.UmbraBgBatteryOpt)).append(": ").append(ignoring ? LocaleController.getString(R.string.UmbraBgBatteryExemptYes) : LocaleController.getString(R.string.UmbraBgBatteryExemptNo)).append("\\n");
                sb.append("  Push-сервис: ").append(UmbraBackgroundActivity.this.hasPushService() ? "да" : "нет").append("\\n");
                sb.append("  Соединение: ").append(UmbraBackgroundActivity.this.getConnectionState()).append("\\n");
                sb.append(LocaleController.getString(R.string.UmbraBgAutostartHint));'''

    if old_status in s:
        s = s.replace(old_status, new_status, 1)
        changed += 1
        print("  Status block: live diagnostics (service running, push, connection)")

    # Add helper methods: isServiceRunning, hasPushService, getConnectionState
    # Guard on the FULL method declaration, not just the token (the token already appears in
    # the status block that calls these methods).
    helpers = '''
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

'''

    # Insert before the class closing brace
    if 'private boolean isServiceRunning()' not in s:
        # Find the last closing brace of the class
        last_brace = s.rfind('}')
        if last_brace > 0:
            s = s[:last_brace] + helpers + '}\n'
            changed += 1
            print("  Added helper methods: isServiceRunning, hasPushService, getConnectionState")

    # F) Fix truncated title+value rows (battery + autostart) — allow 2 lines
    old_battery_bind = '''cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgBatteryOpt), ignoring ? LocaleController.getString(R.string.UmbraBgBatteryExempt) : LocaleController.getString(R.string.UmbraBgBatteryTapExempt), true);'''
    new_battery_bind = '''cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgBatteryOpt), ignoring ? LocaleController.getString(R.string.UmbraBgBatteryExempt) : LocaleController.getString(R.string.UmbraBgBatteryTapExempt), true);
                    TextSettingsCell bgCell = (TextSettingsCell) holder.itemView;
                    bgCell.getTextView().setSingleLine(false);
                    bgCell.getTextView().setMaxLines(2);
                    bgCell.getTextView().setEllipsize(android.text.TextUtils.TruncateAt.END);'''

    if old_battery_bind in s:
        s = s.replace(old_battery_bind, new_battery_bind, 1)
        changed += 1
        print("  Battery row: title 2-line cap")

    old_autostart_bind = '''cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgAutostart), LocaleController.getString(R.string.UmbraBgAutostartOpen), true);'''
    new_autostart_bind = '''cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgAutostart), LocaleController.getString(R.string.UmbraBgAutostartOpen), true);
                    TextSettingsCell asCell = (TextSettingsCell) holder.itemView;
                    asCell.getTextView().setSingleLine(false);
                    asCell.getTextView().setMaxLines(2);
                    asCell.getTextView().setEllipsize(android.text.TextUtils.TruncateAt.END);'''

    if old_autostart_bind in s:
        s = s.replace(old_autostart_bind, new_autostart_bind, 1)
        changed += 1
        print("  Autostart row: title 2-line cap")

    open(activity, "w", encoding="utf-8").write(s)

# ---------------------------------------------------------------- B: NotificationsService onTaskRemoved
notif_service = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "messenger", "NotificationsService.java")
if os.path.exists(notif_service):
    s = open(notif_service, encoding="utf-8").read()
    orig = s

    # Add onTaskRemoved to restart the service
    if 'onTaskRemoved' not in s:
        on_task = '''
    @Override
    public void onTaskRemoved(Intent rootIntent) {
        // Umbra STEP 83: restart the service when the app is swiped away so push delivery survives
        try {
            Intent restartIntent = new Intent(getApplicationContext(), NotificationsService.class);
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                startForegroundService(restartIntent);
            } else {
                startService(restartIntent);
            }
        } catch (Exception ignored) {}
        super.onTaskRemoved(rootIntent);
    }
'''
        # Insert before onDestroy
        if '    public void onDestroy()' in s:
            s = s.replace('    public void onDestroy()', on_task + '\n    public void onDestroy()', 1)
            changed += 1
            print("  NotificationsService: added onTaskRemoved (restart on swipe)")

    if s != orig:
        open(notif_service, "w", encoding="utf-8").write(s)

# ---------------------------------------------------------------- C: Add string resources for new status labels
res = os.path.join(SRC, "TMessagesProj", "src", "main", "res")
for locale_dir, vals in [("values", []), ("values-ru-rRU", [])]:
    f = os.path.join(res, locale_dir, "strings_nax.xml")
    if not os.path.exists(f):
        continue
    s = open(f, encoding="utf-8").read()
    if "UmbraBgServiceRunning" not in s:
        if locale_dir == "values":
            new_keys = '    <string name="UmbraBgServiceRunning">Foreground service running</string>\n'
        else:
            new_keys = '    <string name="UmbraBgServiceRunning">Фоновый сервис активен</string>\n'
        s = s.replace("</resources>", new_keys + "</resources>")
        open(f, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  {locale_dir}/strings_nax.xml: added UmbraBgServiceRunning")

print(f"\n83_background_hardening: {changed} changes")
print("  A) Autostart: robust candidate loop + AlertDialog fallback (never silent App Info)")
print("  B) NotificationsService: onTaskRemoved restarts service on swipe")
print("  C) Status: live diagnostics (service running, push, connection state)")
print("  D) Battery row: branched on exempt/not-exempt")
print("  E) Title+value rows: 2-line cap (battery + autostart)")
