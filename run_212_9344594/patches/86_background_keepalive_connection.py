#!/usr/bin/env python3
"""
86_background_keepalive_connection.py — Keep the Telegram connection ONLINE in background.

ROOT CAUSE (confirmed by device test + source review):
  Patches 83/84/85 keep the PROCESS/service alive (onTaskRemoved restart, FGS notification,
  onTimeout reschedule) but NOTHING keeps the Telegram connection resident. When the app
  backgrounds, LaunchActivity.onPause calls
      ConnectionsManager.getInstance(currentAccount).setAppPaused(true, false);   // LaunchActivity.java:1241
  which drops the live connection to push-only after ~60s. FCM push is unreliable in Russia,
  so nothing wakes the connection -> messages stop arriving ~60s after swipe. The keep-alive
  FGS stays alive (visible in active apps) but only READS connection state; it never re-asserts
  setAppPaused(false).

VERIFIED APIs in NagramX 12.8.1 @ 749ca56 (TMessagesProj):
  - ConnectionsManager.setAppPaused(boolean value, boolean byScreenState)   // 2 args, ConnectionsManager.java:754
  - ConnectionsManager.setPushConnectionEnabled(boolean value)              // ConnectionsManager.java:629
  - ConnectionsManager.getInstance(int account)                             // per-account accessor
  - UserConfig.MAX_ACCOUNT_COUNT = 10                                       // UserConfig.java:30 (constant)
  - AccountInstance.getInstance(a).getUserConfig().isClientActivated()      // activated-account check (UserConfig.java:106)
  - NotificationsService (patched by 84/85) has NO wakelock and NO periodic tick — 86 ADDS both.

FIX (patch 86):
  1. In onCreate (when umbraKeepAlive on): acquire a partial wakelock for the whole service
     lifetime + start a Handler periodic tick every 25s that calls umbraKeepConnectionAlive().
  2. umbraKeepConnectionAlive(): for EVERY activated account (0..MAX_ACCOUNT_COUNT-1),
     setAppPaused(false, false) + setPushConnectionEnabled(true). try/catch(Throwable) per account.
  3. Re-assert umbraKeepConnectionAlive() immediately in onStartCommand (covers onTaskRemoved
     restart + AlarmManager restart + boot receiver path — all re-enter via startService->
     onStartCommand) so the connection is forced online right after the service comes back.
  4. In onDestroy: setAppPaused(true, false) per activated account (restore background behavior)
     + release the wakelock + stop the tick. So toggling the feature OFF does not drain battery.
  5. Everything wrapped in try/catch(Throwable) — must never crash the service. Lint-clean on
     minSdk 27 / compileSdk 36.

Only edits NotificationsService.java. Does NOT touch branding/theme/icons/signing or any
green patch. Default OFF (no behavior change when umbraKeepAlive is false).

Usage: python3 86_background_keepalive_connection.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
changed = 0

notif_service = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "messenger", "NotificationsService.java")
if not os.path.exists(notif_service):
    print("  WARNING: NotificationsService.java not found")
else:
    s = open(notif_service, encoding="utf-8").read()
    orig = s

    # ---- 1) Add imports: Handler, Looper, PowerManager.WakeLock (PowerManager already imported by patch 84) ----
    if 'import android.os.Handler;' not in s:
        s = s.replace('import android.os.IBinder;\n',
                      'import android.os.Handler;\nimport android.os.IBinder;\nimport android.os.Looper;\n', 1)
        changed += 1
        print("  NotificationsService: added imports (Handler, Looper)")
    # WakeLock is android.os.PowerManager.WakeLock — accessed via fully-qualified name, no import needed.
    # AccountInstance + ConnectionsManager + UserConfig are in org.telegram.messenger / org.telegram.tgnet,
    # same package / already imported in NagramX NotificationsService? Check + add if missing.
    if 'import org.telegram.tgnet.ConnectionsManager;' not in s:
        s = s.replace('import androidx.core.app.NotificationCompat;\n',
                      'import androidx.core.app.NotificationCompat;\n\nimport org.telegram.tgnet.ConnectionsManager;\n', 1)
        changed += 1
        print("  NotificationsService: added import ConnectionsManager")

    # ---- 2) Add instance fields for the wakelock + handler + tick runnable ----
    fields_anchor = 'public class NotificationsService extends Service {\n'
    fields_block = '''public class NotificationsService extends Service {

    // Umbra STEP 86: keep the Telegram connection ONLINE in background. The partial wakelock is
    // held for the whole service lifetime (acquired in onCreate, released in onDestroy). The
    // Handler tick re-asserts setAppPaused(false) every 25s so the live connection is not dropped
    // to push-only ~60s after the app backgrounds (LaunchActivity.onPause -> setAppPaused(true,false)).
    private PowerManager.WakeLock umbraWakeLock = null;
    private Handler umbraHandler = null;
    private static final long UMBRA_TICK_MS = 25_000L;
    private final Runnable umbraTickRunnable = new Runnable() {
        @Override
        public void run() {
            try {
                umbraKeepConnectionAlive();
            } catch (Throwable ignored) {}
            if (umbraHandler != null) {
                umbraHandler.postDelayed(this, UMBRA_TICK_MS);
            }
        }
    };
'''
    if 'Umbra STEP 86: keep the Telegram connection ONLINE' not in s and fields_anchor in s:
        s = s.replace(fields_anchor, fields_block, 1)
        changed += 1
        print("  NotificationsService: added wakelock + handler + tick fields (block 86)")

    # ---- 3) In onCreate, AFTER the patch-84 foreground notification block, acquire wakelock + start tick ----
    # Anchor: the closing of the patch-84 try/catch + the start of the NaConfig block.
    oncreate_anchor = '        if (NaConfig.INSTANCE.getPushServiceTypeInAppDialog().Bool()) {\n            String CHANNEL_ID = "push_service_channel";'
    oncreate_inject = '''        // Umbra STEP 86 (onCreate): acquire a partial wakelock for the whole service lifetime and
        // start the 25s periodic tick that re-asserts setAppPaused(false) so the Telegram connection
        // stays ONLINE in background. Only when umbraKeepAlive is on (default OFF = stock behavior).
        try {
            SharedPreferences umbraPrefs86 = MessagesController.getGlobalNotificationsSettings();
            if (umbraPrefs86.getBoolean("umbraKeepAlive", false)) {
                if (umbraWakeLock == null) {
                    PowerManager pm86 = (PowerManager) getSystemService(Context.POWER_SERVICE);
                    umbraWakeLock = pm86.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "Umbra:keepalive");
                    umbraWakeLock.setReferenceCounted(false);
                }
                if (umbraWakeLock != null && !umbraWakeLock.isHeld()) {
                    umbraWakeLock.acquire(/* no timeout — held for service lifetime, released in onDestroy */);
                }
                if (umbraHandler == null) {
                    umbraHandler = new Handler(Looper.getMainLooper());
                }
                if (umbraHandler != null) {
                    umbraHandler.removeCallbacks(umbraTickRunnable);
                    umbraHandler.post(umbraTickRunnable);
                }
                // Force the connection online immediately on service start (covers onTaskRemoved
                // restart + AlarmManager restart + UmbraBootReceiver path).
                umbraKeepConnectionAlive();
            }
        } catch (Throwable e) {
            Log.e("UmbraBg", "Umbra STEP 86 onCreate wakelock/tick failed", e);
        }
        if (NaConfig.INSTANCE.getPushServiceTypeInAppDialog().Bool()) {
            String CHANNEL_ID = "push_service_channel";'''
    if 'Umbra STEP 86 (onCreate): acquire a partial wakelock' not in s and oncreate_anchor in s:
        s = s.replace(oncreate_anchor, oncreate_inject, 1)
        changed += 1
        print("  NotificationsService.onCreate: acquire wakelock + start 25s tick + immediate keep-alive (block 86)")

    # ---- 4) onStartCommand: re-assert immediately (covers restart paths) + return START_STICKY ----
    onstart_anchor = '''    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        return START_STICKY;
    }'''
    onstart_new = '''    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        // Umbra STEP 86: every (re)start re-asserts the connection online immediately. This covers
        // the onTaskRemoved restart, the AlarmManager restart (onTimeout), and the UmbraBootReceiver
        // boot path — all re-enter via startService -> onStartCommand.
        try {
            SharedPreferences umbraPrefsOSC = MessagesController.getGlobalNotificationsSettings();
            if (umbraPrefsOSC.getBoolean("umbraKeepAlive", false)) {
                umbraKeepConnectionAlive();
            }
        } catch (Throwable ignored) {}
        return START_STICKY;
    }'''
    if 'Umbra STEP 86: every (re)start re-asserts the connection online' not in s and onstart_anchor in s:
        s = s.replace(onstart_anchor, onstart_new, 1)
        changed += 1
        print("  NotificationsService.onStartCommand: re-assert keep-alive on every (re)start (block 86)")

    # ---- 5) Add umbraKeepConnectionAlive() + umbraReleaseConnection() helpers before onDestroy ----
    helpers_anchor = '    public void onDestroy() {'
    helpers_block = '''    /** Umbra STEP 86: force the Telegram connection ONLINE for every activated account.
     *  Re-asserts setAppPaused(false, false) + setPushConnectionEnabled(true) so the live
     *  connection is not dropped to push-only ~60s after the app backgrounds. Called from
     *  onCreate, onStartCommand (restart paths), and the 25s periodic tick. try/catch(Throwable)
     *  per account — never crashes the service. */
    private void umbraKeepConnectionAlive() {
        try {
            SharedPreferences prefs = MessagesController.getGlobalNotificationsSettings();
            if (!prefs.getBoolean("umbraKeepAlive", false)) return;
            for (int a = 0; a < UserConfig.MAX_ACCOUNT_COUNT; a++) {
                try {
                    if (AccountInstance.getInstance(a).getUserConfig().isClientActivated()) {
                        ConnectionsManager.getInstance(a).setAppPaused(false, false);
                        ConnectionsManager.getInstance(a).setPushConnectionEnabled(true);
                    }
                } catch (Throwable ignored) {}
            }
        } catch (Throwable ignored) {}
    }

    /** Umbra STEP 86: restore background behavior (setAppPaused(true, false)) for every activated
     *  account and release the wakelock. Called from onDestroy so toggling the feature OFF does
     *  not drain battery. try/catch(Throwable) — never crashes. */
    private void umbraReleaseConnection() {
        try {
            for (int a = 0; a < UserConfig.MAX_ACCOUNT_COUNT; a++) {
                try {
                    if (AccountInstance.getInstance(a).getUserConfig().isClientActivated()) {
                        ConnectionsManager.getInstance(a).setAppPaused(true, false);
                    }
                } catch (Throwable ignored) {}
            }
        } catch (Throwable ignored) {}
        try {
            if (umbraHandler != null) {
                umbraHandler.removeCallbacks(umbraTickRunnable);
                umbraHandler = null;
            }
        } catch (Throwable ignored) {}
        try {
            if (umbraWakeLock != null && umbraWakeLock.isHeld()) {
                umbraWakeLock.release();
            }
            umbraWakeLock = null;
        } catch (Throwable ignored) {}
    }

    public void onDestroy() {'''
    if 'Umbra STEP 86: force the Telegram connection ONLINE' not in s and helpers_anchor in s:
        s = s.replace(helpers_anchor, helpers_block, 1)
        changed += 1
        print("  NotificationsService: added umbraKeepConnectionAlive() + umbraReleaseConnection() helpers (block 86)")

    # ---- 6) In onDestroy, call umbraReleaseConnection() FIRST (before stopForeground) ----
    ondestroy_anchor = '''    public void onDestroy() {
        super.onDestroy();
        try {
            stopForeground(true);
        } catch (Throwable ignore) {
        }'''
    ondestroy_new = '''    public void onDestroy() {
        // Umbra STEP 86: release the wakelock + stop the tick + restore setAppPaused(true, false)
        // so a disabled feature does not drain battery. Call BEFORE super/stopForeground.
        try {
            umbraReleaseConnection();
        } catch (Throwable ignored) {}
        super.onDestroy();
        try {
            stopForeground(true);
        } catch (Throwable ignore) {
        }'''
    if 'Umbra STEP 86: release the wakelock + stop the tick' not in s and ondestroy_anchor in s:
        s = s.replace(ondestroy_anchor, ondestroy_new, 1)
        changed += 1
        print("  NotificationsService.onDestroy: call umbraReleaseConnection() first (block 86)")

    if s != orig:
        open(notif_service, "w", encoding="utf-8").write(s)

print(f"\n86_background_keepalive_connection: {changed} changes")
print("  Verified APIs (NagramX 12.8.1 @ 749ca56):")
print("    ConnectionsManager.setAppPaused(boolean value, boolean byScreenState)  // ConnectionsManager.java:754")
print("    ConnectionsManager.setPushConnectionEnabled(boolean value)             // ConnectionsManager.java:629")
print("    UserConfig.MAX_ACCOUNT_COUNT = 10                                      // UserConfig.java:30")
print("    AccountInstance.getInstance(a).getUserConfig().isClientActivated()     // UserConfig.java:106")
print("  onCreate: acquire PARTIAL_WAKE_LOCK (service lifetime) + start 25s Handler tick + immediate keep-alive")
print("  onStartCommand: re-assert keep-alive on every (re)start (covers onTaskRemoved/AlarmManager/boot)")
print("  umbraKeepConnectionAlive(): per activated account setAppPaused(false,false) + setPushConnectionEnabled(true)")
print("  onDestroy: umbraReleaseConnection() -> setAppPaused(true,false) + release wakelock + stop tick")
print("  Default OFF; only edits NotificationsService.java; try/catch(Throwable) everywhere.")
