#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
135_masque_fgs.py  Phase E  slice E.6d-3  MASQUE VpnService foreground-service type

WHAT
  EDIT UmbraMasqueVpnService.java  (promote to a foreground service: notification
                                    channel + ongoing notification + startForeground
                                    with FOREGROUND_SERVICE_TYPE_SPECIAL_USE on API 34+;
                                    stopForeground on STOP / revoke / destroy)
  EDIT TMessagesProj/src/main/AndroidManifest.xml
                                   (+FOREGROUND_SERVICE_SPECIAL_USE permission;
                                    +android:foregroundServiceType="specialUse" and the
                                    PROPERTY_SPECIAL_USE_FGS_SUBTYPE="vpn" property on the
                                    MASQUE <service>)
  EDIT TMessagesProj/build.gradle  (verCode 1290 -> 1291)

WHY
  targetSdk = 36 => Android 14+ makes android:foregroundServiceType MANDATORY for every
  foreground service; calling startForeground() without it throws
  MissingForegroundServiceTypeException / SecurityException. There is no dedicated "vpn"
  FGS type, so VPN transports use "specialUse" (+ FOREGROUND_SERVICE_SPECIAL_USE perm and a
  PROPERTY_SPECIAL_USE_FGS_SUBTYPE subtype). Promoting UmbraMasqueVpnService to a proper
  foreground service keeps the tunnel process alive in the background (closes the E.6d FGS
  debt from patch 130/134). The notification path is fail-open: a promotion failure is
  logged, never crashes the VPN. compileSdk = 37 so FOREGROUND_SERVICE_TYPE_SPECIAL_USE is
  available at compile time; the SDK_INT >= 34 guard keeps minSdk 27 devices on the 2-arg
  startForeground().

[UNVERIFIED] runtime foreground promotion on device -- flip after CI + device-test.
Forward-only, idempotent, hard-asserted edit counts.

Usage: python3 135_masque_fgs.py <nagramx-src-root>
"""
import io
import os
import sys


def die(msg):
    raise SystemExit("[patch135] FATAL: " + msg)


def read_text(path):
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def write_text(path, content, label):
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch135] wrote " + label)


def rep_once(text, old, new, label, box):
    n = text.count(old)
    if n != 1:
        die("anchor '" + label + "' expected 1 occ, found " + str(n))
    box.append(label)
    return text.replace(old, new, 1)


IMPORTS_OLD = '''import android.content.Intent;
import android.net.VpnService;
import android.os.ParcelFileDescriptor;'''

IMPORTS_NEW = '''import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.content.Context;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.net.VpnService;
import android.os.Build;
import android.os.ParcelFileDescriptor;'''

CONST_OLD = '''    public static final String ACTION_START = "org.telegram.umbra.warp.MASQUE_START";
    public static final String ACTION_STOP = "org.telegram.umbra.warp.MASQUE_STOP";'''

CONST_NEW = '''    public static final String ACTION_START = "org.telegram.umbra.warp.MASQUE_START";
    public static final String ACTION_STOP = "org.telegram.umbra.warp.MASQUE_STOP";

    private static final String NOTIF_CHANNEL_ID = "umbra_masque_vpn";
    private static final int NOTIF_ID = 0x0A9B;'''

ONSTART_OLD = '''        if (ACTION_STOP.equals(action)) {
            stopTun();
            stopSelf();
            return START_NOT_STICKY;
        }
        // START (or system re-delivery): the TUN is established explicitly via
        // establish(TunSpec) by the backend once the usque config is known.
        return START_STICKY;'''

ONSTART_NEW = '''        if (ACTION_STOP.equals(action)) {
            stopTun();
            stopForegroundCompat();
            stopSelf();
            return START_NOT_STICKY;
        }
        // START (or system re-delivery): promote to a foreground service so the
        // tunnel process is not killed while the TUN is up. Android 14+ requires a
        // declared foregroundServiceType ("specialUse" for VPN, see manifest). The
        // TUN itself is established explicitly via establish(TunSpec) by the backend
        // once the usque config is known.
        startAsForeground();
        return START_STICKY;'''

STOPTUN_OLD = '''    public synchronized void stopTun() {
        if (tun != null) {
            try {
                tun.close();
            } catch (final Exception e) {
                Log.w(TAG, "tun close failed", e);
            }
            tun = null;
        }
    }'''

STOPTUN_NEW = '''    public synchronized void stopTun() {
        if (tun != null) {
            try {
                tun.close();
            } catch (final Exception e) {
                Log.w(TAG, "tun close failed", e);
            }
            tun = null;
        }
    }

    /**
     * Promote this service to the foreground with a minimal ongoing notification
     * so the OS does not kill the tunnel process while the TUN is up. Idempotent:
     * safe to call on every START. Android 14+ (targetSdk 34+) requires a declared
     * foregroundServiceType; VPN transports use "specialUse" (see manifest). The
     * notification path is fail-open: a promotion failure is logged but never
     * crashes the VPN.
     */
    private void startAsForeground() {
        final NotificationManager nm =
                (NotificationManager) getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm != null && nm.getNotificationChannel(NOTIF_CHANNEL_ID) == null) {
            final NotificationChannel ch = new NotificationChannel(
                    NOTIF_CHANNEL_ID, "Umbra VPN", NotificationManager.IMPORTANCE_LOW);
            ch.setShowBadge(false);
            nm.createNotificationChannel(ch);
        }
        final Notification n = new Notification.Builder(this, NOTIF_CHANNEL_ID)
                .setContentTitle("Umbra")
                .setContentText("MASQUE tunnel active")
                .setSmallIcon(getApplicationInfo().icon)
                .setOngoing(true)
                .build();
        try {
            if (Build.VERSION.SDK_INT >= 34) {
                startForeground(NOTIF_ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
            } else {
                startForeground(NOTIF_ID, n);
            }
        } catch (final Exception e) {
            Log.w(TAG, "startForeground failed", e);
        }
    }

    /** Remove the foreground notification. Idempotent across supported API levels. */
    private void stopForegroundCompat() {
        try {
            stopForeground(STOP_FOREGROUND_REMOVE);
        } catch (final Exception e) {
            Log.w(TAG, "stopForeground failed", e);
        }
    }'''

ONREVOKE_OLD = '''    @Override
    public void onRevoke() {
        stopTun();
        stopSelf();
        super.onRevoke();
    }'''

ONREVOKE_NEW = '''    @Override
    public void onRevoke() {
        stopTun();
        stopForegroundCompat();
        stopSelf();
        super.onRevoke();
    }'''

ONDESTROY_OLD = '''    @Override
    public void onDestroy() {
        stopTun();
        if (instance == this) {
            instance = null;
        }
        super.onDestroy();
    }'''

ONDESTROY_NEW = '''    @Override
    public void onDestroy() {
        stopTun();
        stopForegroundCompat();
        if (instance == this) {
            instance = null;
        }
        super.onDestroy();
    }'''

PERM_OLD = '''    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MICROPHONE" />'''

PERM_NEW = '''    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MICROPHONE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_SPECIAL_USE" />'''

SVC_OLD = '''        <service
            android:name="org.telegram.umbra.warp.UmbraMasqueVpnService"
            android:exported="false"
            android:permission="android.permission.BIND_VPN_SERVICE">
            <intent-filter>
                <action android:name="android.net.VpnService" />
            </intent-filter>
        </service>'''

SVC_NEW = '''        <service
            android:name="org.telegram.umbra.warp.UmbraMasqueVpnService"
            android:exported="false"
            android:foregroundServiceType="specialUse"
            android:permission="android.permission.BIND_VPN_SERVICE">
            <property
                android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                android:value="vpn" />
            <intent-filter>
                <action android:name="android.net.VpnService" />
            </intent-filter>
        </service>'''


def patch_service(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "java", "org",
                        "telegram", "umbra", "warp", "UmbraMasqueVpnService.java")
    if not os.path.isfile(path):
        die("missing service file: " + path)
    t = read_text(path)
    if "startAsForeground" in t:
        print("[patch135] UmbraMasqueVpnService.java already foreground-enabled (idempotent)")
        return
    box = []
    t = rep_once(t, IMPORTS_OLD, IMPORTS_NEW, "imports", box)
    t = rep_once(t, CONST_OLD, CONST_NEW, "constants", box)
    t = rep_once(t, ONSTART_OLD, ONSTART_NEW, "onStartCommand", box)
    t = rep_once(t, STOPTUN_OLD, STOPTUN_NEW, "stopTun+helpers", box)
    t = rep_once(t, ONREVOKE_OLD, ONREVOKE_NEW, "onRevoke", box)
    t = rep_once(t, ONDESTROY_OLD, ONDESTROY_NEW, "onDestroy", box)
    if len(box) != 6:
        die("service edits expected 6 got " + str(len(box)))
    if t.count("startForeground(") < 2:
        die("post-assert: expected >=2 startForeground( calls")
    if t.count("stopForegroundCompat") < 3:
        die("post-assert: expected >=3 stopForegroundCompat occurrences")
    write_text(path, t, "UmbraMasqueVpnService.java (foreground service)")


def patch_manifest(src):
    path = os.path.join(src, "TMessagesProj", "src", "main", "AndroidManifest.xml")
    if not os.path.isfile(path):
        die("missing manifest: " + path)
    t = read_text(path)
    box = []
    changed = False
    if "FOREGROUND_SERVICE_SPECIAL_USE" in t:
        print("[patch135] FOREGROUND_SERVICE_SPECIAL_USE permission present (idempotent)")
    else:
        t = rep_once(t, PERM_OLD, PERM_NEW, "special-use permission", box)
        changed = True
    if 'android:foregroundServiceType="specialUse"' in t and "PROPERTY_SPECIAL_USE_FGS_SUBTYPE" in t:
        print("[patch135] MASQUE <service> already declares specialUse FGS (idempotent)")
    else:
        t = rep_once(t, SVC_OLD, SVC_NEW, "MASQUE service FGS type", box)
        changed = True
    if changed:
        if t.count("org.telegram.umbra.warp.UmbraMasqueVpnService") != 1:
            die("post-assert: MASQUE service count changed")
        write_text(path, t, "AndroidManifest.xml (specialUse FGS)")


def patch_gradle(src):
    path = os.path.join(src, "TMessagesProj", "build.gradle")
    if not os.path.isfile(path):
        die("missing build.gradle: " + path)
    t = read_text(path)
    old = "def verCode = 1290"
    new = "def verCode = 1291"
    if new in t and old not in t:
        print("[patch135] verCode already 1291 (idempotent)")
        return
    box = []
    t = rep_once(t, old, new, "verCode 1290->1291", box)
    write_text(path, t, "build.gradle (verCode 1291)")


def main():
    if len(sys.argv) < 2:
        die("usage: 135_masque_fgs.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    print("[patch135] Phase E.6d-3: MASQUE VpnService foreground-service (specialUse) + verCode 1291")
    patch_service(src)
    patch_manifest(src)
    patch_gradle(src)
    print("[patch135] done: FGS specialUse + startForeground + verCode 1291")


if __name__ == "__main__":
    main()
