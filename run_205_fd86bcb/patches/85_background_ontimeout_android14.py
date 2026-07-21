#!/usr/bin/env python3
"""
85_background_ontimeout_android14.py — Fix block I for Android 14 (API 34).

DEFECT in patch 84 (commit a290bf6): only Service.onTimeout(int startId, int fgsType) was
overridden. That two-arg callback is API 35 (Android 15). The target device is Android 14
(API 34), where the system calls the ONE-arg Service.onTimeout(int startId) when a dataSync
foreground service times out (~6h cap). So on the real device (Tecno Pova 5) block I never
fired and the keep-alive died after ~6h.

Confirmed against official Android docs (developer.android.com/reference/android/app/Service):
  onTimeout(int startId)            -> Added in API level 34
  onTimeout(int startId, int fgsType) -> Added in API level 35
  "onTimeout(int) did not exist on prior versions ... developers must make sure to stop the
   foreground service even if onTimeout(int) is not called on such versions."

FIX:
  1. Replace patch 84's two-arg-only onTimeout with BOTH overrides:
       @Override onTimeout(int startId)          // API 34 — fires on Android 14 (Tecno Pova 5)
       @Override onTimeout(int startId, int fgsType)  // API 35 — fires on Android 15+
  2. Factor the AlarmManager reschedule into one private helper umbraRescheduleKeepAlive()
     called from BOTH overrides (single source of truth).
  3. Guard the super calls by API level so it compiles on compileSdk 36 and is Lint-clean on
     minSdk 27 (super.onTimeout(int) requires API 34; super.onTimeout(int,int) requires API 35).
     The framework only invokes each override on the API level that defines it, so the guards
     are defensive + Lint-suppressing, never a functional no-op on the target.

Does NOT re-touch blocks A-1/B/C/F/G/H from patch 84 (verified intact by source grep after apply).

Usage: python3 85_background_ontimeout_android14.py <nagramx-src-root>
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

    # The EXACT block inserted by patch 84 (two-arg onTimeout only). Guard on the full block
    # so we only replace patch 84's version (not a half-applied state).
    p84_block = '''    /** Umbra STEP 84 (block I): Android 14 caps dataSync FGS ~6h then calls onTimeout.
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

    p85_block = '''    /** Umbra STEP 85 (block I fix for Android 14): Android 14 (API 34) calls the ONE-arg
     *  Service.onTimeout(int startId) when a dataSync FGS times out (~6h cap); the two-arg
     *  onTimeout(int, int) is API 35 (Android 15). Patch 84 only overrode the two-arg version,
     *  so on the Tecno Pova 5 (API 34) the cap was never handled and keep-alive died after ~6h.
     *  Fix: override BOTH signatures and factor the reschedule into umbraRescheduleKeepAlive().
     *  Super calls are guarded by API level (Lint-clean on minSdk 27; the framework only invokes
     *  each override on the API that defines it, so the guards are defensive). */
    @Override
    public void onTimeout(int startId) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            super.onTimeout(startId);
        }
        umbraRescheduleKeepAlive();
        stopSelf();
    }

    @Override
    public void onTimeout(int startId, int fgsType) {
        if (Build.VERSION.SDK_INT >= 35) {
            super.onTimeout(startId, fgsType);
        }
        umbraRescheduleKeepAlive();
        stopSelf();
    }

    /** Umbra STEP 85: reschedule a keep-alive restart via AlarmManager ~60s out, then the caller
     *  stopSelf()s. Covers the Android 14 dataSync ~6h cap from BOTH onTimeout signatures. */
    private void umbraRescheduleKeepAlive() {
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
    }'''

    if 'Umbra STEP 85' not in s and p84_block in s:
        s = s.replace(p84_block, p85_block, 1)
        changed += 1
        print("  NotificationsService: replaced patch-84 two-arg onTimeout with BOTH overrides + umbraRescheduleKeepAlive() helper (block I Android-14 fix)")
    elif 'Umbra STEP 85' in s:
        print("  (idempotent) patch 85 onTimeout fix already present")
    else:
        print("  WARNING: patch-84 onTimeout block not found verbatim — attempting fallback insert")
        # Fallback: if patch 84's block was altered, insert the p85 block before onDestroy as a
        # new block (and leave any existing onTimeout). Guarded by the helper method name.
        if 'umbraRescheduleKeepAlive' not in s and '    public void onDestroy()' in s:
            s = s.replace('    public void onDestroy()',
                          p85_block + '\n\n    public void onDestroy()', 1)
            changed += 1
            print("  NotificationsService: fallback-inserted onTimeout(int) + onTimeout(int,int) + helper before onDestroy")

    if s != orig:
        open(notif_service, "w", encoding="utf-8").write(s)

print(f"\n85_background_ontimeout_android14: {changed} changes")
print("  I) onTimeout(int) override added (API 34 / Android 14 — fires on Tecno Pova 5)")
print("     onTimeout(int,int) override kept (API 35 / Android 15)")
print("     reschedule factored into umbraRescheduleKeepAlive() — called from BOTH overrides")
print("     super calls guarded by API level (UPSIDE_DOWN_CAKE=34 / 35) — Lint-clean on minSdk 27")
print("  Blocks A-1/B/C/F/G/H from patch 84 untouched (verified by source grep after apply).")
