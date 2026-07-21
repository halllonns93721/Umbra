#!/usr/bin/env python3
"""
84_background_hardening_v2.py — FINALIZE background operation (real device survival on HiOS).

Layers on top of patch 83 (which is COMPILE-ONLY). Adds the RUNTIME pieces that are the
REAL root causes of on-device failure (Tecno Pova 5 / HiOS / Android 14, FCM present):

  ROOT CAUSE: ApplicationLoader.startPushServiceInternal() returns early when
  PushListenerController.getProvider().hasServices() is true (FCM/Google Play Services
  available). On the test device GMS is present -> the "Работать в фоне" toggle calls
  startPushService() which is a NO-OP -> NotificationsService never starts -> toggle
  ON == OFF (items 4/5), no persistent notification (item 6).

  B) "Работать в фоне" toggle now STARTS/STOPS NotificationsService DIRECTLY as a foreground
     service (bypasses the hasServices() early-return). The discreet-notification toggle also
     uses the direct restart path.
  C) NotificationsService.onCreate ALWAYS posts the persistent "Umbra работает в фоне" foreground
     notification (ic_stat_umbra) on a dedicated IMPORTANCE_LOW channel (discreet: IMPORTANCE_MIN)
     when umbraKeepAlive pref is on -> makes it a TRUE foreground service that survives swipe.
     IMPORTANCE_MIN is the visible floor; never IMPORTANCE_NONE (item 6 root).
  A-1) onTaskRemoved (added by patch 83) is GUARDED: only restart when battery-exempt AND
       umbraKeepAlive on; try/catch; never throws ForegroundServiceStartNotAllowedException.
  F) Runtime POST_NOTIFICATIONS request on Android 13+ when the toggle is enabled (without it
     the FGS notification is silently dropped on Android 13+ -> item 6 root).
  G) <queries> block lists OEM autostart packages so resolveActivity() sees them on Android 11+
     (without it resolveActivity returns null -> patch 83's autostart always fell back to the
     dialog/App-info -> item 3 root).
  H) UmbraBootReceiver (NEW) — on BOOT_COMPLETED / MY_PACKAGE_REPLACED / org.telegram.start,
     restarts the keep-alive FGS directly (gated on umbraKeepAlive pref + battery-exempt).
     NagramX's own AppStartReceiver calls startPushService() which no-ops on FCM; this fills
     that gap. No DUPLICATE foreground service (only NotificationsService runs).
  I) onTimeout (Android 14 dataSync ~6h cap) reschedules a restart via AlarmManager when
     keep-alive is on (the existing onTimeout just stopSelf'd, killing keep-alive after 6h).

DEFAULT = OFF (stock behavior unchanged when off). Does NOT touch FCM push/call delivery
(project umbra-53ca2): FCM registration is untouched; the keep-alive FGS runs ALONGSIDE FCM.

Usage: python3 84_background_hardening_v2.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
changed = 0

# ================================================================
# 1) NotificationsService.java — onCreate Umbra notification + guarded onTaskRemoved + onTimeout reschedule
# ================================================================
notif_service = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "messenger", "NotificationsService.java")
if os.path.exists(notif_service):
    s = open(notif_service, encoding="utf-8").read()
    orig = s

    # --- 1a) Add PowerManager import (not present in stock NagramX NotificationsService) ---
    if 'import android.os.PowerManager;' not in s:
        s = s.replace('import android.os.IBinder;\n',
                      'import android.os.IBinder;\nimport android.os.PowerManager;\n', 1)
        changed += 1
        print("  NotificationsService: added import android.os.PowerManager")

    # --- 1b) onCreate: post the Umbra keep-alive foreground notification (block C, root of item 6) ---
    # Anchor: the exact stock onCreate opening. Guard on the Umbra block marker.
    onCreate_anchor = '''    public void onCreate() {
        super.onCreate();
        ApplicationLoader.postInitApplication();
        if (NaConfig.INSTANCE.getPushServiceTypeInAppDialog().Bool()) {'''
    onCreate_umbra_block = '''    public void onCreate() {
        super.onCreate();
        ApplicationLoader.postInitApplication();
        // Umbra STEP 84 (block C): ALWAYS post a visible foreground notification on the Umbra
        // keep-alive channel when umbraKeepAlive is on. This makes NotificationsService a TRUE
        // foreground service (survives task removal) and shows the persistent
        // "Umbra работает в фоне" notification (ic_stat_umbra). IMPORTANCE_LOW (discreet:
        // IMPORTANCE_MIN — the visible floor; never IMPORTANCE_NONE). Without this, the service
        // is not actually foreground and gets killed on swipe -> messages/calls don't arrive.
        try {
            SharedPreferences umbraPrefs = MessagesController.getGlobalNotificationsSettings();
            if (umbraPrefs.getBoolean("umbraKeepAlive", false)) {
                final String CHANNEL_ID = "umbra_keepalive";
                NotificationManager nm = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
                boolean discreet = umbraPrefs.getBoolean("umbraDiscreetNotification", false);
                int importance = discreet ? NotificationManager.IMPORTANCE_MIN : NotificationManager.IMPORTANCE_LOW;
                NotificationChannel ch = nm.getNotificationChannel(CHANNEL_ID);
                if (ch == null || ch.getImportance() != importance) {
                    if (ch != null) nm.deleteNotificationChannel(CHANNEL_ID);
                    ch = new NotificationChannel(CHANNEL_ID, "Umbra", importance);
                    ch.setDescription(LocaleController.getString(R.string.UmbraBgRunningNotif));
                    ch.setSound(null, null);
                    ch.enableVibration(false);
                    ch.setShowBadge(false);
                    nm.createNotificationChannel(ch);
                }
                Notification n = new NotificationCompat.Builder(this, CHANNEL_ID)
                        .setShowWhen(false)
                        .setOngoing(true)
                        .setSmallIcon(R.drawable.ic_stat_umbra)
                        .setContentTitle(LocaleController.getString(R.string.UmbraBgRunningNotif))
                        .setContentText(LocaleController.getString(R.string.UmbraBgRunningNotif))
                        .setPriority(discreet ? NotificationCompat.PRIORITY_MIN : NotificationCompat.PRIORITY_LOW)
                        .build();
                startForeground(9998, n);
            }
        } catch (Throwable e) {
            Log.e("UmbraBg", "Failed to post Umbra keep-alive foreground notification", e);
        }
        if (NaConfig.INSTANCE.getPushServiceTypeInAppDialog().Bool()) {'''
    if 'Umbra STEP 84 (block C)' not in s and onCreate_anchor in s:
        s = s.replace(onCreate_anchor, onCreate_umbra_block, 1)
        changed += 1
        print("  NotificationsService.onCreate: post Umbra keep-alive FGS notification (block C)")

    # --- 1c) Replace patch-83 onTaskRemoved with a GUARDED version (block A-1) ---
    # patch 83 inserted this exact block before onDestroy. Guard on its exact body.
    p83_onTaskRemoved = '''    @Override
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
    guarded_onTaskRemoved = '''    /** Umbra STEP 84 (block A-1): restart the service when the app is swiped away so push
     *  delivery survives. GUARDED: on Android 12+ starting a FGS from background is restricted
     *  (ForegroundServiceStartNotAllowedException). Only attempt when battery-exempt (exemption
     *  allows BG FGS start) AND umbraKeepAlive is on. try/catch — never crash. Relies on
     *  START_STICKY (onStartCommand returns START_STICKY) + AppStartReceiver as fallback. */
    @Override
    public void onTaskRemoved(Intent rootIntent) {
        try {
            SharedPreferences umbraPrefs = MessagesController.getGlobalNotificationsSettings();
            if (umbraPrefs.getBoolean("umbraKeepAlive", false) && umbraIsBatteryExempt()) {
                Intent restartIntent = new Intent(getApplicationContext(), NotificationsService.class);
                restartIntent.putExtra("umbra_keepalive", true);
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    startForegroundService(restartIntent);
                } else {
                    startService(restartIntent);
                }
            }
        } catch (Throwable ignored) {}
        super.onTaskRemoved(rootIntent);
    }

    private boolean umbraIsBatteryExempt() {
        try {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
                return pm.isIgnoringBatteryOptimizations(getPackageName());
            }
        } catch (Throwable ignored) {}
        return true;
    }

'''
    if p83_onTaskRemoved in s:
        s = s.replace(p83_onTaskRemoved, guarded_onTaskRemoved, 1)
        changed += 1
        print("  NotificationsService.onTaskRemoved: GUARDED (battery-exempt + try/catch) (block A-1)")
    elif 'Umbra STEP 84 (block A-1)' not in s:
        # patch 83's onTaskRemoved may have been altered; insert guarded version before onDestroy if absent
        if '    public void onDestroy()' in s and 'umbraIsBatteryExempt' not in s:
            s = s.replace('    public void onDestroy()',
                          guarded_onTaskRemoved + '    public void onDestroy()', 1)
            changed += 1
            print("  NotificationsService: inserted guarded onTaskRemoved before onDestroy (block A-1, fallback)")

    # --- 1d) onTimeout: reschedule restart via AlarmManager (block I) ---
    stock_onTimeout = '''    @Override
    public void onTimeout(int startId, int fgsType) {
        super.onTimeout(startId, fgsType);
        stopSelf();
    }'''
    umbra_onTimeout = '''    /** Umbra STEP 84 (block I): Android 14 caps dataSync FGS ~6h then calls onTimeout.
     *  If keep-alive is on, reschedule a restart via AlarmManager before stopping. */
    @Override
    public void onTimeout(int startId, int fgsType) {
        super.onTimeout(startId, fgsType);
        try {
            SharedPreferences umbraPrefs = MessagesController.getGlobalNotificationsSettings();
            if (umbraPrefs.getBoolean("umbraKeepAlive", false)) {
                Intent i = new Intent(getApplicationContext(), NotificationsService.class);
                i.putExtra("umbra_keepalive", true);
                android.app.PendingIntent pi = android.app.PendingIntent.getService(
                        getApplicationContext(), 0, i, android.app.PendingIntent.FLAG_IMMUTABLE);
                android.app.AlarmManager am = (android.app.AlarmManager) getSystemService(Context.ALARM_SERVICE);
                long trigger = System.currentTimeMillis() + 60_000L;
                try {
                    am.setExactAndAllowWhileIdle(android.app.AlarmManager.RTC_WAKEUP, trigger, pi);
                } catch (SecurityException se) {
                    am.set(android.app.AlarmManager.RTC_WAKEUP, trigger, pi);
                }
            }
        } catch (Throwable ignored) {}
        stopSelf();
    }'''
    if 'Umbra STEP 84 (block I)' not in s and stock_onTimeout in s:
        s = s.replace(stock_onTimeout, umbra_onTimeout, 1)
        changed += 1
        print("  NotificationsService.onTimeout: reschedule restart via AlarmManager (block I)")

    if s != orig:
        open(notif_service, "w", encoding="utf-8").write(s)

# ================================================================
# 2) UmbraBackgroundActivity.java — toggle starts/stops FGS DIRECTLY + POST_NOTIFICATIONS (blocks B, F)
# ================================================================
activity = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "UmbraBackgroundActivity.java")
if os.path.exists(activity):
    s = open(activity, encoding="utf-8").read()
    orig = s

    # --- 2a) Replace the rowKeepAlive click handler (block B root + F) ---
    # Current (post patch 83): writes pushService pref, calls startPushService/stopService, refreshes adapter.
    # Guard on the EXACT current block (full declaration, not token).
    old_keepalive_click = '''        if (position == rowKeepAlive) {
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
            // Force adapter refresh so status updates immediately
            if (adapter != null) adapter.notifyDataSetChanged();
            adapter.notifyItemChanged(position);
            adapter.notifyItemChanged(rowStatus);
        } else if (position == rowDiscreetNotification) {'''
    new_keepalive_click = '''        if (position == rowKeepAlive) {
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
        } else if (position == rowDiscreetNotification) {'''
    if 'Umbra STEP 84 (block B root + F)' not in s and old_keepalive_click in s:
        s = s.replace(old_keepalive_click, new_keepalive_click, 1)
        changed += 1
        print("  UmbraBackgroundActivity: rowKeepAlive -> direct FGS start/stop + POST_NOTIFICATIONS (block B+F)")

    # --- 2b) Replace the rowDiscreetNotification restart path (it used startPushService -> no-op on FCM) ---
    old_discreet = '''            // Restart the service so the notification channel changes
            if (prefs.getBoolean("pushService", false)) {
                try {
                    ApplicationLoader.applicationContext.stopService(
                            new Intent(ApplicationLoader.applicationContext,
                                    org.telegram.messenger.NotificationsService.class));
                } catch (Exception ignored) {}
                ApplicationLoader.startPushService();
            }
            adapter.notifyItemChanged(position);'''
    new_discreet = '''            // Restart the service so the notification channel importance changes.
            // Umbra STEP 84: use the DIRECT restart path (startPushService no-ops on FCM).
            if (prefs.getBoolean("umbraKeepAlive", false)) {
                stopUmbraKeepAliveService();
                startUmbraKeepAliveService();
            }
            adapter.notifyItemChanged(position);'''
    if 'Umbra STEP 84: use the DIRECT restart path' not in s and old_discreet in s:
        s = s.replace(old_discreet, new_discreet, 1)
        changed += 1
        print("  UmbraBackgroundActivity: rowDiscreetNotification -> direct restart (block B)")

    # --- 2c) Add helper methods (requestPostNotificationsIfNeeded, start/stopUmbraKeepAliveService) ---
    # Insert before the final class closing brace. Guard on the helper marker.
    helpers = '''    /** Umbra STEP 84 (block F): request POST_NOTIFICATIONS at runtime on Android 13+.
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

'''
    if 'Umbra STEP 84 (block B): start NotificationsService DIRECTLY' not in s:
        last_brace = s.rfind('}')
        if last_brace > 0:
            s = s[:last_brace] + helpers + '}\n'
            changed += 1
            print("  UmbraBackgroundActivity: added helpers (requestPostNotifications/startUmbraKeepAlive/stopUmbraKeepAlive)")

    if s != orig:
        open(activity, "w", encoding="utf-8").write(s)

# ================================================================
# 3) UmbraBootReceiver.java — NEW (block H)
# ================================================================
umbra_dir = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra")
os.makedirs(umbra_dir, exist_ok=True)
boot_file = os.path.join(umbra_dir, "UmbraBootReceiver.java")
boot_code = r'''package org.telegram.umbra;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;
import android.os.PowerManager;

import org.telegram.messenger.MessagesController;
import org.telegram.messenger.NotificationsService;

/**
 * UmbraBootReceiver — block H (boot + package-replaced persistence).
 *
 * NagramX's own AppStartReceiver already listens for BOOT_COMPLETED + "org.telegram.start" but
 * calls ApplicationLoader.startPushService(), which RETURNS EARLY when FCM/Google Play Services
 * is present (hasServices()==true). On devices with GMS that path is inert, so the keep-alive
 * foreground service never comes back after a reboot.
 *
 * This receiver restarts NotificationsService DIRECTLY (foreground) when the Umbra keep-alive
 * toggle is on. Gated on the umbraKeepAlive pref + battery-exempt (Android 12+ restricts BG FGS
 * starts; battery-exempt apps are allowed). No DUPLICATE foreground service — only
 * NotificationsService runs; this receiver just (re)starts it.
 *
 * Actions handled: BOOT_COMPLETED, MY_PACKAGE_REPLACED (app upgrade), org.telegram.start.
 */
public class UmbraBootReceiver extends BroadcastReceiver {

    @Override
    public void onReceive(Context context, Intent intent) {
        if (intent == null) return;
        String action = intent.getAction();
        if (!Intent.ACTION_BOOT_COMPLETED.equals(action)
                && !"android.intent.action.MY_PACKAGE_REPLACED".equals(action)
                && !"org.telegram.start".equals(action)) {
            return;
        }
        SharedPreferences prefs = MessagesController.getGlobalNotificationsSettings();
        if (!prefs.getBoolean("umbraKeepAlive", false)) return;

        // Android 12+: BG FGS start is restricted; only attempt when battery-exempt.
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
            try {
                PowerManager pm = (PowerManager) context.getSystemService(Context.POWER_SERVICE);
                if (!pm.isIgnoringBatteryOptimizations(context.getPackageName())) return;
            } catch (Throwable ignored) {}
        }
        try {
            Intent i = new Intent(context, NotificationsService.class);
            i.putExtra("umbra_keepalive", true);
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                context.startForegroundService(i);
            } else {
                context.startService(i);
            }
        } catch (Throwable ignored) {}
    }
}
'''
if not os.path.exists(boot_file) or open(boot_file, encoding="utf-8").read() != boot_code:
    open(boot_file, "w", encoding="utf-8").write(boot_code)
    changed += 1
    print("  Created UmbraBootReceiver.java (block H)")

# ================================================================
# 4) AndroidManifest.xml — <queries> OEM packages (block G) + UmbraBootReceiver (block H)
# ================================================================
manifest = os.path.join(SRC, "TMessagesProj", "src", "main", "AndroidManifest.xml")
if os.path.exists(manifest):
    s = open(manifest, encoding="utf-8").read()
    orig = s

    # --- 4a) <queries>: add OEM autostart packages (block G) ---
    # Insert before the first </queries>. Guard on the unique OEM marker.
    oem_queries = '''    <!-- Umbra STEP 84 (block G): OEM autostart/phone-manager packages so resolveActivity()
         can see them on Android 11+ (package visibility). Without this, patch 83's autostart
         candidate loop always fell back to the dialog/App-info (item 3 root). -->
        <package android:name="com.transsion.phonemaster"/>
        <package android:name="com.transsion.phonemanager"/>
        <package android:name="com.transsion.autostartmanager"/>
        <package android:name="com.cathay.autostartmanager"/>
        <package android:name="com.miui.securitycenter"/>
        <package android:name="com.coloros.safecenter"/>
        <package android:name="com.vivo.permissionmanager"/>
        <package android:name="com.huawei.systemmanager"/>
        <package android:name="com.samsung.android.lool"/>
'''
    if 'Umbra STEP 84 (block G)' not in s and '</queries>' in s:
        s = s.replace('</queries>', oem_queries + '    </queries>', 1)
        changed += 1
        print("  AndroidManifest: <queries> + 9 OEM autostart packages (block G)")

    # --- 4b) Register UmbraBootReceiver (block H) ---
    receiver_entry = '''        <!-- Umbra STEP 84 (block H): restart the keep-alive FGS on boot / package-replaced /
             org.telegram.start. Gated on umbraKeepAlive pref + battery-exempt at runtime. -->
        <receiver
            android:name="org.telegram.umbra.UmbraBootReceiver"
            android:enabled="true"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED"/>
                <action android:name="android.intent.action.MY_PACKAGE_REPLACED"/>
                <action android:name="org.telegram.start"/>
            </intent-filter>
        </receiver>
'''
    if 'org.telegram.umbra.UmbraBootReceiver' not in s and '</application>' in s:
        s = s[:s.rfind('</application>')] + receiver_entry + s[s.rfind('</application>'):]
        changed += 1
        print("  AndroidManifest: registered UmbraBootReceiver (BOOT_COMPLETED + MY_PACKAGE_REPLACED + org.telegram.start) (block H)")

    if s != orig:
        open(manifest, "w", encoding="utf-8").write(s)

# ================================================================
# 5) strings_nax.xml — "UmbraBgRunningNotif" (the persistent notification text) (block C)
# ================================================================
res = os.path.join(SRC, "TMessagesProj", "src", "main", "res")
for locale_dir, val in [("values", "Umbra is running in the background"),
                        ("values-ru-rRU", "Umbra работает в фоне")]:
    f = os.path.join(res, locale_dir, "strings_nax.xml")
    if not os.path.exists(f):
        continue
    s = open(f, encoding="utf-8").read()
    if "UmbraBgRunningNotif" not in s:
        s = s.replace("</resources>",
                      f'    <string name="UmbraBgRunningNotif">{val}</string>\n</resources>')
        open(f, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  {locale_dir}/strings_nax.xml: added UmbraBgRunningNotif")

print(f"\n84_background_hardening_v2: {changed} changes")
print("  B) Toggle starts/stops NotificationsService DIRECTLY (bypasses hasServices() early-return)")
print("  C) NotificationsService.onCreate: persistent 'Umbra работает в фоне' FGS notification + channel")
print("  A-1) onTaskRemoved GUARDED (battery-exempt + try/catch, no ForegroundServiceStartNotAllowedException)")
print("  F) Runtime POST_NOTIFICATIONS request on Android 13+ when toggle enabled")
print("  G) <queries> + 9 OEM autostart packages (resolveActivity visibility on Android 11+)")
print("  H) UmbraBootReceiver: direct FGS restart on BOOT/MY_PACKAGE_REPLACED/org.telegram.start")
print("  I) onTimeout reschedules restart via AlarmManager (Android 14 dataSync ~6h cap)")
print("  DEFAULT = OFF; FCM push/call delivery untouched (umbra-53ca2).")
