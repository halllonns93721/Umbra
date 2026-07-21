#!/usr/bin/env python3
"""
87_lockscreen_call_fullscreen_intent.py — Lock-screen incoming-call full-screen intent (Android 14).

PROBLEM (device test, Tecno Pova 5 / HiOS / Android 14 / API 34):
  Background operation now works (patch 86 keepalive, device-verified): messages AND calls
  arrive >5 min after swipe. BUT on the LOCK SCREEN, an incoming call does NOT show full-screen
  automatically — the user must first confirm a system permission prompt, and only then the call
  UI appears.

ROOT CAUSE (Android 14 USE_FULL_SCREEN_INTENT restriction):
  On API 34+, apps that are not the default dialer/alarm app have USE_FULL_SCREEN_INTENT revoked
  by default, so NotificationManager.canUseFullScreenIntent() returns false. The call notification's
  setFullScreenIntent(pi, true) is then DEMOTED by the OS to a low-priority heads-up that requires
  user interaction before the call UI appears.

INVESTIGATION (verified in NagramX 12.8.1 @ 749ca56, TMessagesProj):
  (A) Manifest permission ALREADY present:
      AndroidManifest.xml:66  <uses-permission android:name="android.permission.USE_FULL_SCREEN_INTENT"/>
  (A) setFullScreenIntent(pi, true) ALREADY called in BOTH call-notification paths:
      VoIPService.java:5266           builder.setFullScreenIntent(PendingIntent.getActivity(this, 0, intent, PendingIntent.FLAG_MUTABLE), true);
      VoIPPreNotificationService.java:243  builder.setFullScreenIntent(PendingIntent.getActivity(context, 0, intent, PendingIntent.FLAG_MUTABLE), true);
  (A) Call channel importance = HIGH + CATEGORY_CALL ALREADY correct:
      VoIPService.java:5220  new NotificationChannel("incoming_calls4"+chanIndex, ..., NotificationManager.IMPORTANCE_HIGH)
      VoIPService.java:5265  builder.setCategory(Notification.CATEGORY_CALL)
      VoIPPreNotificationService.java:184 (IMPORTANCE_HIGH), :242 (CATEGORY_CALL)
  -> Base code already does (A) correctly. Patch 87 does NOT duplicate it. The ONLY missing piece
     is the Android-14 RUNTIME permission grant — (B) detect + deep-link, (C) settings row.

  SDK: minSdk 27 / targetSdk 36 / compileSdk 36 (fork.meta) -> API-34 gating correct.

IMPLEMENTATION:
  (B) New Umbra-owned helper file UmbraFullScreenIntentHelper.java:
        - umbraCanUseFullScreenIntent(Context): API < 34 -> true; API >= 34 -> nm.canUseFullScreenIntent()
        - umbraRequestFullScreenIntent(Context): API >= 34 && !canUse -> ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT
          (deep-link to the system grant screen); fallback to ACTION_APPLICATION_DETAILS_SETTINGS.
          try/catch(Throwable); FLAG_ACTIVITY_NEW_TASK for non-Activity launch.
  (C) New settings row "Full-screen calls on lock screen" in UmbraBackgroundActivity
      (TextSettingsCell, between rowAutostart and rowStatus). Shows Granted / Permission needed.
      On tap when not granted -> umbraRequestFullScreenIntent. When granted -> no-op (re-opens same screen).
  + EN/RU strings: UmbraBgFullScreenCalls / UmbraBgFullScreenCallsDesc / UmbraBgFullScreenGranted / UmbraBgFullScreenNeeded.

Does NOT touch signing/branding/theme/icons or any green patch. Only edits UmbraBackgroundActivity.java
+ adds UmbraFullScreenIntentHelper.java + adds strings. Default OFF behavior unchanged (the row is
purely informational + a deep-link; the call notification path is untouched).

Usage: python3 87_lockscreen_call_fullscreen_intent.py <nagramx-src-root>
"""
import sys, os

SRC = sys.argv[1]
changed = 0

# ================================================================
# (B) Create UmbraFullScreenIntentHelper.java (new Umbra-owned file)
# ================================================================
umbra_dir = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra")
os.makedirs(umbra_dir, exist_ok=True)
helper_file = os.path.join(umbra_dir, "UmbraFullScreenIntentHelper.java")
helper_code = r'''package org.telegram.umbra;

import android.app.NotificationManager;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.provider.Settings;

/**
 * UmbraFullScreenIntentHelper — patch 87 (block B).
 *
 * On Android 14 (API 34) apps that are not the default dialer/alarm app have
 * USE_FULL_SCREEN_INTENT revoked by default, so NotificationManager.canUseFullScreenIntent()
 * returns false and the incoming-call notification's setFullScreenIntent(pi, true) is demoted
 * to a low-priority heads-up that requires user interaction before the call UI appears.
 *
 * This helper detects the missing permission and deep-links the user to the system grant screen
 * (ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT), with a fallback to app-details settings.
 *
 * The base NagramX call-notification code (VoIPService.java:5266, VoIPPreNotificationService.java:243)
 * already calls setFullScreenIntent(pi, true) on a HIGH-importance CATEGORY_CALL channel — patch 87
 * does NOT touch that; it only ensures the runtime permission is granted.
 */
public final class UmbraFullScreenIntentHelper {

    private UmbraFullScreenIntentHelper() {}

    /** API < 34 -> true (granted implicitly, no restriction). API >= 34 -> canUseFullScreenIntent(). */
    public static boolean umbraCanUseFullScreenIntent(Context ctx) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            return true;  // API 33 and below: full-screen intent always allowed (if declared in manifest).
        }
        try {
            NotificationManager nm = ctx.getSystemService(NotificationManager.class);
            if (nm == null) return true;
            return nm.canUseFullScreenIntent();
        } catch (Throwable ignored) {
            return true;  // defensive: don't block the user on a query failure.
        }
    }

    /**
     * Deep-link to the system "Display over other apps / full-screen intent" grant screen for THIS app.
     * Only acts when API >= 34 AND the permission is missing. Falls back to app-details settings if
     * ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT is not resolvable. try/catch(Throwable) — never crashes.
     */
    public static void umbraRequestFullScreenIntent(Context ctx) {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.UPSIDE_DOWN_CAKE) {
            return;  // not needed pre-API-34
        }
        if (umbraCanUseFullScreenIntent(ctx)) {
            return;  // already granted
        }
        try {
            Intent i = new Intent(Settings.ACTION_MANAGE_APP_USE_FULL_SCREEN_INTENT);
            i.setData(Uri.parse("package:" + ctx.getPackageName()));
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            if (i.resolveActivity(ctx.getPackageManager()) != null) {
                ctx.startActivity(i);
                return;
            }
        } catch (Throwable ignored) {}
        // Fallback: app-details settings (user can navigate to the full-screen-intent screen from there).
        try {
            Intent i = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
            i.setData(Uri.parse("package:" + ctx.getPackageName()));
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            ctx.startActivity(i);
        } catch (Throwable ignored) {}
    }
}
'''
if not os.path.exists(helper_file) or open(helper_file, encoding="utf-8").read() != helper_code:
    open(helper_file, "w", encoding="utf-8").write(helper_code)
    changed += 1
    print("  Created UmbraFullScreenIntentHelper.java (block B: canUse + request deep-link)")

# ================================================================
# (C) Edit UmbraBackgroundActivity.java — add rowFullScreenIntent
# ================================================================
activity = os.path.join(SRC, "TMessagesProj", "src", "main", "java", "org", "telegram", "umbra", "UmbraBackgroundActivity.java")
if os.path.exists(activity):
    s = open(activity, encoding="utf-8").read()
    orig = s

    # --- C1: add the rowFullScreenIntent field (after rowAutostart) ---
    old_fields = '''    private int rowAutostart;
    private int rowStatus;'''
    new_fields = '''    private int rowAutostart;
    private int rowFullScreenIntent; // Umbra STEP 87: full-screen call intent permission
    private int rowStatus;'''
    if 'rowFullScreenIntent' not in s and old_fields in s:
        s = s.replace(old_fields, new_fields, 1)
        changed += 1
        print("  UmbraBackgroundActivity: added rowFullScreenIntent field")

    # --- C2: assign the row in onFragmentCreate (between rowAutostart and rowStatus) ---
    old_create = '''        rowAutostart = rowCount++;
        rowStatus = rowCount++;'''
    new_create = '''        rowAutostart = rowCount++;
        rowFullScreenIntent = rowCount++; // Umbra STEP 87
        rowStatus = rowCount++;'''
    if 'rowFullScreenIntent = rowCount++' not in s and old_create in s:
        s = s.replace(old_create, new_create, 1)
        changed += 1
        print("  UmbraBackgroundActivity: rowFullScreenIntent assigned in onFragmentCreate")

    # --- C3: add the click handler (between rowAutostart and the closing of onItemClick) ---
    # Anchor: the rowAutostart case calls openOemAutostart(); then the onItemClick closes.
    old_click = '''        } else if (position == rowAutostart) {
            openOemAutostart();
        }
    }'''
    new_click = '''        } else if (position == rowAutostart) {
            openOemAutostart();
        } else if (position == rowFullScreenIntent) {
            // Umbra STEP 87 (block C): deep-link to the system full-screen-intent grant screen
            // (or app-details fallback). No-op when already granted.
            org.telegram.umbra.UmbraFullScreenIntentHelper.umbraRequestFullScreenIntent(ApplicationLoader.applicationContext);
            if (adapter != null) adapter.notifyItemChanged(position);
        }
    }'''
    if 'Umbra STEP 87 (block C)' not in s and old_click in s:
        s = s.replace(old_click, new_click, 1)
        changed += 1
        print("  UmbraBackgroundActivity: added rowFullScreenIntent click handler (block C)")

    # --- C4: getItemViewType — rowFullScreenIntent is a TextSettingsCell (type 1) ---
    # It already falls through to "return 1" (settings) since it's not rowKeepAlive/rowDiscreetNotification/rowStatus.
    # No change needed, but document it for clarity. (No edit — the default return 1 covers it.)

    # --- C5: onBindViewHolder — bind the rowFullScreenIntent cell ---
    # Anchor: the rowAutostart bind block, then the rowStatus block.
    old_bind = '''            } else if (position == rowAutostart) {
                TextSettingsCell cell = (TextSettingsCell) holder.itemView;
                cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgAutostart), LocaleController.getString(R.string.UmbraBgAutostartOpen), true);
                TextSettingsCell asCell = (TextSettingsCell) holder.itemView;
                asCell.getTextView().setSingleLine(false);
                asCell.getTextView().setMaxLines(2);
                asCell.getTextView().setEllipsize(android.text.TextUtils.TruncateAt.END);
            } else if (position == rowStatus) {'''
    new_bind = '''            } else if (position == rowAutostart) {
                TextSettingsCell cell = (TextSettingsCell) holder.itemView;
                cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgAutostart), LocaleController.getString(R.string.UmbraBgAutostartOpen), true);
                TextSettingsCell asCell = (TextSettingsCell) holder.itemView;
                asCell.getTextView().setSingleLine(false);
                asCell.getTextView().setMaxLines(2);
                asCell.getTextView().setEllipsize(android.text.TextUtils.TruncateAt.END);
            } else if (position == rowFullScreenIntent) {
                // Umbra STEP 87 (block C): show full-screen-intent permission status; tap -> deep-link.
                TextSettingsCell cell = (TextSettingsCell) holder.itemView;
                boolean granted = org.telegram.umbra.UmbraFullScreenIntentHelper.umbraCanUseFullScreenIntent(ApplicationLoader.applicationContext);
                cell.setTextAndValue(LocaleController.getString(R.string.UmbraBgFullScreenCalls),
                        granted ? LocaleController.getString(R.string.UmbraBgFullScreenGranted) : LocaleController.getString(R.string.UmbraBgFullScreenNeeded),
                        true);
                TextSettingsCell fsiCell = (TextSettingsCell) holder.itemView;
                fsiCell.getTextView().setSingleLine(false);
                fsiCell.getTextView().setMaxLines(2);
                fsiCell.getTextView().setEllipsize(android.text.TextUtils.TruncateAt.END);
            } else if (position == rowStatus) {'''
    if 'Umbra STEP 87 (block C): show full-screen-intent permission status' not in s and old_bind in s:
        s = s.replace(old_bind, new_bind, 1)
        changed += 1
        print("  UmbraBackgroundActivity: added rowFullScreenIntent bind (block C)")

    if s != orig:
        open(activity, "w", encoding="utf-8").write(s)

# ================================================================
# Strings: EN + RU for the new row
# ================================================================
res = os.path.join(SRC, "TMessagesProj", "src", "main", "res")
for locale_dir, vals in [("values", [
                            ('UmbraBgFullScreenCalls', 'Full-screen calls on lock screen'),
                            ('UmbraBgFullScreenGranted', 'Granted'),
                            ('UmbraBgFullScreenNeeded', 'Permission needed'),
                         ]),
                         ("values-ru-rRU", [
                            ('UmbraBgFullScreenCalls', 'Звонки на весь экран на локскрине'),
                            ('UmbraBgFullScreenGranted', 'Разрешено'),
                            ('UmbraBgFullScreenNeeded', 'Требуется разрешение'),
                         ])]:
    f = os.path.join(res, locale_dir, "strings_nax.xml")
    if not os.path.exists(f):
        continue
    s = open(f, encoding="utf-8").read()
    if "UmbraBgFullScreenCalls" not in s:
        xml = "\n"
        for key, val in vals:
            xml += f'    <string name="{key}">{val}</string>\n'
        s = s.replace("</resources>", xml + "</resources>")
        open(f, "w", encoding="utf-8").write(s)
        changed += 1
        print(f"  {locale_dir}/strings_nax.xml: added 3 UmbraBgFullScreen* string keys")

print(f"\n87_lockscreen_call_fullscreen_intent: {changed} changes")
print("  (A) setFullScreenIntent(pi,true) + HIGH CATEGORY_CALL channel already present in base code (cited, NOT duplicated):")
print("      VoIPService.java:5266, VoIPPreNotificationService.java:243, channel @ VoIPService.java:5220")
print("  (B) UmbraFullScreenIntentHelper.java: umbraCanUseFullScreenIntent + umbraRequestFullScreenIntent (deep-link)")
print("  (C) UmbraBackgroundActivity: new rowFullScreenIntent (TextSettingsCell) between rowAutostart and rowStatus")
print("  + EN/RU strings: UmbraBgFullScreenCalls / UmbraBgFullScreenGranted / UmbraBgFullScreenNeeded")
print("  Manifest permission USE_FULL_SCREEN_INTENT already present (AndroidManifest.xml:66) — no change.")
