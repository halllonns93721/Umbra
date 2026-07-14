/*
 * This is the source code of Telegram for Android v. 1.3.x.
 * It is licensed under GNU GPL v. 2 or later.
 * You should have received a copy of the license in this archive (see LICENSE).
 *
 * Copyright Nikolai Kudashov, 2013-2018.
 */

package org.telegram.messenger;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;
import android.util.Log;

import androidx.core.app.NotificationCompat;

import xyz.nextalone.nagram.NaConfig;

public class NotificationsService extends Service {

    @Override
    public void onCreate() {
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
        if (NaConfig.INSTANCE.getPushServiceTypeInAppDialog().Bool()) {
            String CHANNEL_ID = "push_service_channel";
            NotificationManager notificationManager = (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
            NotificationChannel channel = new NotificationChannel(CHANNEL_ID, LocaleController.getString(R.string.NagramXPushService), NotificationManager.IMPORTANCE_DEFAULT);
            notificationManager.createNotificationChannel(channel);
//            Intent explainIntent = new Intent("android.intent.action.VIEW");
//            explainIntent.setData(Uri.parse("https://github.com/Telegram-FOSS-Team/Telegram-FOSS/blob/master/Notifications.md"));
//            PendingIntent explainPendingIntent = PendingIntent.getActivity(this, 0, explainIntent, 0);
            Notification notification = new NotificationCompat.Builder(this, CHANNEL_ID)
//                    .setContentIntent(explainPendingIntent)
                    .setShowWhen(false)
                    .setOngoing(true)
                    .setSmallIcon(R.drawable.ic_stat_umbra)
                    .setContentText(LocaleController.getString(R.string.NagramXPushService))
                    .build();
            try {
                startForeground(9999, notification);
            } catch (Throwable e) {
                Log.e("TFOSS", "Failed to start push service");
            }
        }
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        return START_STICKY;
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }


    /** Umbra STEP 84 (block A-1): restart the service when the app is swiped away so push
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

    public void onDestroy() {
        super.onDestroy();
        try {
            stopForeground(true);
        } catch (Throwable ignore) {
        }
        SharedPreferences preferences = MessagesController.getGlobalNotificationsSettings();
        if (preferences.getBoolean("pushService", true)) {
            Intent intent = new Intent("org.telegram.start");
            intent.setPackage(getPackageName());
            try {
                sendBroadcast(intent);
            } catch (Exception ex) {
                // 辣鷄miui 就你事最多.jpg
            }
        }
    }

    /** Umbra STEP 84 (block I): Android 14 caps dataSync FGS ~6h then calls onTimeout.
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
    }
}
