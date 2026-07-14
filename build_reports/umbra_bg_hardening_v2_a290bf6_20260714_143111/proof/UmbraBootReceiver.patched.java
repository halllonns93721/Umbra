package org.telegram.umbra;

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
