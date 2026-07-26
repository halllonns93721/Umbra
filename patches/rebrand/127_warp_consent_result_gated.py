#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
127_warp_consent_result_gated.py  Phase E  slice E.3c  result-gated VPN consent

WHAT
  EDIT   UmbraWarpActivity.java     consent is now owned by the host fragment: the toggle
                                    requests the system VPN consent via BaseFragment
                                    .startActivityForResult(intent, REQUEST_VPN_CONSENT) and
                                    brings the tunnel up only from onActivityResultFragment on
                                    RESULT_OK; RESULT_CANCELED reverts the opt-in to OFF. Adds
                                    on-screen Toast diagnostics (release FileLog is muted).
  EDIT   UmbraWarpController.java   drop the fire-and-forget onToggle(Activity, boolean) consent
                                    launch; expose consentIntent(Context) (== VpnService.prepare),
                                    applyEnabled(Context, boolean) and keep the idempotent,
                                    consent-guarded syncOnResume(Context). All backend work stays
                                    off the main thread via Utilities.globalQueue.
  EDIT   TMessagesProj/build.gradle verCode 1282 -> 1283.

WHY (device-test #1 failure, 2026-07-26)
  Patch 126 launched consent with activity.startActivity(consent) -- fire-and-forget -- and
  deferred bring-up to syncOnResume()'s VpnService.prepare()!=null re-check. Device logcat proved
  the consent ConfirmDialog was started (result code=0) but destroyed without a result
  (isResume=true isDrawn=false -> onDestructor), so consent was never actually granted, the
  prepare()-guard in syncOnResume stayed true forever and the tunnel never engaged.

BYTE-CONFIRMED base API (risin42/NagramX @ 80c604047e80fe424bbe11087c357b688e8fbc63,
  TMessagesProj/src/main/java/org/telegram/ui/ActionBar/BaseFragment.java)
  * public void startActivityForResult(final Intent intent, final int requestCode)
        -> parentLayout.startActivityForResult(intent, requestCode)
  * public void onActivityResultFragment(int requestCode, int resultCode, Intent data) {}
        -- empty overridable hook; the framework routes the sub-activity result back here.
  (LaunchActivity.onActivityResult -> presented fragment dispatch is Telegram-standard; INFERRED,
   to be device-verified.)

HARD RULE (post-87): NekoSettingsActivity is untouched. The two fully-owned files are written via
  write_if_changed (idempotent); the gradle bump goes through replace_exact() with a count/die
  guard.

Usage: python3 127_warp_consent_result_gated.py <nagramx-src-root>
"""
import io
import os
import sys

EXPECTED_GRADLE_EDITS = 1

UMBRA_DIR = ("TMessagesProj", "src", "main", "java", "org", "telegram", "umbra")


def die(msg):
    raise SystemExit("[patch127] FATAL: " + msg)


def replace_exact(s, old, new, expected, label, box):
    n = s.count(old)
    if n != expected:
        die("anchor '" + label + "' expected " + str(expected) + " occ, found " + str(n))
    box.append(label)
    return s.replace(old, new, expected)


def write_if_changed(path, content, label):
    if os.path.exists(path):
        with io.open(path, "r", encoding="utf-8") as f:
            if f.read() == content:
                print("[patch127] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch127] wrote " + label)


def warp_dir(src):
    return os.path.join(src, *UMBRA_DIR, "warp")


ACTIVITY_JAVA = r'''package org.telegram.umbra;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;
import android.widget.Toast;

import androidx.annotation.NonNull;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;

import org.telegram.messenger.AndroidUtilities;
import org.telegram.messenger.ApplicationLoader;
import org.telegram.messenger.LocaleController;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.R;
import org.telegram.ui.ActionBar.ActionBar;
import org.telegram.ui.ActionBar.BaseFragment;
import org.telegram.ui.ActionBar.Theme;
import org.telegram.ui.Cells.TextCheckCell;
import org.telegram.ui.Cells.TextDetailSettingsCell;
import org.telegram.ui.Components.LayoutHelper;
import org.telegram.ui.Components.RecyclerListView;

import org.telegram.umbra.warp.UmbraWarpController;
import org.telegram.umbra.warp.UmbraWarpPolicy;

/**
 * UmbraWarpActivity -- patch 125 (screen), patch 126 (live backend wiring),
 * patch 127 (Phase E.3c): result-gated VPN consent via startActivityForResult /
 * onActivityResultFragment.
 */
public class UmbraWarpActivity extends BaseFragment implements RecyclerListView.OnItemClickListener {

    private static final int REQUEST_VPN_CONSENT = 9271; // Umbra STEP 127

    private RecyclerListView listView;
    private ListAdapter adapter;

    private int rowEngagement;
    private int rowStatus;
    private int rowCount;

    @Override
    public boolean onFragmentCreate() {
        super.onFragmentCreate();
        rowCount = 0;
        rowEngagement = rowCount++;
        rowStatus = rowCount++;
        return true;
    }

    @Override
    public View createView(Context context) {
        actionBar.setBackButtonImage(R.drawable.ic_ab_back);
        actionBar.setAllowOverlayTitle(true);
        actionBar.setTitle(LocaleController.getString(R.string.UmbraWarp));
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

    private void persistEnabled(boolean value) {
        SharedPreferences prefs = MessagesController.getGlobalNotificationsSettings();
        prefs.edit().putBoolean(UmbraWarpPolicy.PREF_KEY_ENGAGEMENT_ENABLED, value).commit();
        if (adapter != null) {
            adapter.notifyItemChanged(rowEngagement);
            adapter.notifyItemChanged(rowStatus);
        }
    }

    // Umbra STEP 127: on-screen diagnostics -- release FileLog is muted, so surface the
    // consent/bring-up steps to the user with a short Toast.
    private void diag(String msg) {
        AndroidUtilities.runOnUIThread(() -> {
            try {
                Toast.makeText(ApplicationLoader.applicationContext, "Umbra WARP: " + msg, Toast.LENGTH_SHORT).show();
            } catch (Exception ignore) {
            }
        });
    }

    @Override
    public void onItemClick(View view, int position) {
        if (position == rowEngagement) {
            SharedPreferences prefs = MessagesController.getGlobalNotificationsSettings();
            boolean enabled = prefs.getBoolean(UmbraWarpPolicy.PREF_KEY_ENGAGEMENT_ENABLED, UmbraWarpPolicy.DEFAULT_ENGAGEMENT_ENABLED);
            boolean nowEnabled = !enabled;
            persistEnabled(nowEnabled);
            // Umbra STEP 127 (Phase E.3c): result-gated consent.
            if (nowEnabled) {
                Intent consent = UmbraWarpController.consentIntent(getParentActivity());
                if (consent != null) {
                    diag("\u0437\u0430\u043f\u0440\u043e\u0441 \u0440\u0430\u0437\u0440\u0435\u0448\u0435\u043d\u0438\u044f VPN\u2026");
                    try {
                        startActivityForResult(consent, REQUEST_VPN_CONSENT);
                    } catch (Exception e) {
                        diag("\u043d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u043e\u0442\u043a\u0440\u044b\u0442\u044c \u0437\u0430\u043f\u0440\u043e\u0441 \u0440\u0430\u0437\u0440\u0435\u0448\u0435\u043d\u0438\u044f");
                    }
                    return; // bring-up deferred to onActivityResultFragment
                }
                diag("\u0440\u0430\u0437\u0440\u0435\u0448\u0435\u043d\u0438\u0435 \u0443\u0436\u0435 \u0435\u0441\u0442\u044c, \u043f\u043e\u0434\u043d\u0438\u043c\u0430\u044e \u0442\u0443\u043d\u043d\u0435\u043b\u044c");
                UmbraWarpController.applyEnabled(ApplicationLoader.applicationContext, true);
            } else {
                diag("\u0432\u044b\u043a\u043b\u044e\u0447\u0430\u044e WARP");
                UmbraWarpController.applyEnabled(ApplicationLoader.applicationContext, false);
            }
        }
    }

    @Override
    public void onActivityResultFragment(int requestCode, int resultCode, Intent data) {
        if (requestCode == REQUEST_VPN_CONSENT) {
            boolean granted = resultCode == Activity.RESULT_OK;
            if (granted) {
                diag("\u0440\u0430\u0437\u0440\u0435\u0448\u0435\u043d\u0438\u0435 \u043f\u043e\u043b\u0443\u0447\u0435\u043d\u043e, \u043f\u043e\u0434\u043d\u0438\u043c\u0430\u044e \u0442\u0443\u043d\u043d\u0435\u043b\u044c");
                UmbraWarpController.applyEnabled(ApplicationLoader.applicationContext, true);
            } else {
                diag("\u0440\u0430\u0437\u0440\u0435\u0448\u0435\u043d\u0438\u0435 \u043e\u0442\u043a\u043b\u043e\u043d\u0435\u043d\u043e \u2014 WARP \u0432\u044b\u043a\u043b\u044e\u0447\u0435\u043d");
                persistEnabled(false);
                UmbraWarpController.applyEnabled(ApplicationLoader.applicationContext, false);
            }
        }
    }

    @Override
    public void onResume() {
        super.onResume();
        if (adapter != null) {
            adapter.notifyDataSetChanged();
        }
        // Umbra STEP 126/127: reconcile an already-consented tunnel on restart
        // (no-op while consent is still pending).
        UmbraWarpController.syncOnResume(ApplicationLoader.applicationContext);
    }

    private class ListAdapter extends RecyclerListView.SelectionAdapter {

        private final Context context;

        public ListAdapter(Context ctx) {
            context = ctx;
        }

        @Override
        public boolean isEnabled(RecyclerView.ViewHolder holder) {
            return holder.getItemViewType() == 0;
        }

        @Override
        public int getItemCount() {
            return rowCount;
        }

        @Override
        public int getItemViewType(int position) {
            if (position == rowEngagement) return 0;
            return 2;
        }

        @Override
        public RecyclerView.ViewHolder onCreateViewHolder(@NonNull ViewGroup parent, int viewType) {
            View view;
            if (viewType == 0) {
                view = new TextCheckCell(context);
            } else {
                view = new TextDetailSettingsCell(context);
            }
            view.setLayoutParams(new RecyclerView.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
            return new RecyclerListView.Holder(view);
        }

        @Override
        public void onBindViewHolder(@NonNull RecyclerView.ViewHolder holder, int position) {
            SharedPreferences prefs = MessagesController.getGlobalNotificationsSettings();
            boolean enabled = prefs.getBoolean(UmbraWarpPolicy.PREF_KEY_ENGAGEMENT_ENABLED, UmbraWarpPolicy.DEFAULT_ENGAGEMENT_ENABLED);
            if (position == rowEngagement) {
                TextCheckCell cell = (TextCheckCell) holder.itemView;
                cell.setTextAndValueAndCheck(LocaleController.getString(R.string.UmbraWarpEngagement),
                        LocaleController.getString(R.string.UmbraWarpEngagementSummary),
                        enabled, true, true);
            } else if (position == rowStatus) {
                TextDetailSettingsCell cell = (TextDetailSettingsCell) holder.itemView;
                cell.setTextAndValue(LocaleController.getString(R.string.UmbraWarpStatusTitle),
                        LocaleController.getString(enabled ? R.string.UmbraWarpStatusOn : R.string.UmbraWarpStatusOff),
                        false);
            }
        }
    }
}
'''


CONTROLLER_JAVA = r'''package org.telegram.umbra.warp;

import android.content.Context;
import android.content.Intent;
import android.net.VpnService;

import org.telegram.messenger.FileLog;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.Utilities;

/**
 * UmbraWarpController -- patch 126 (driver), patch 127 (Phase E.3c): result-gated consent.
 *
 * Consent is now owned by the host fragment (UmbraWarpActivity) through
 * startActivityForResult / onActivityResultFragment. This controller no longer launches the
 * consent dialog fire-and-forget; it exposes {@link #consentIntent(Context)} so the fragment can
 * request it and {@link #applyEnabled(Context, boolean)} to drive bring-up / tear-down once the
 * outcome is known. {@link #syncOnResume(Context)} stays as an idempotent, consent-guarded
 * reconcile for the app-restart-with-consent-present case. All backend work runs off the main
 * thread via Utilities.globalQueue.
 */
public final class UmbraWarpController {

    private static final String TAG = "UmbraWarp/ctrl";

    private static final UmbraWarpTunnel TUNNEL = new UmbraWarpTunnel();

    private UmbraWarpController() {}

    /** The single shared tunnel object the backend drives. */
    public static UmbraWarpTunnel tunnel() {
        return TUNNEL;
    }

    private static boolean isEnabled() {
        return MessagesController.getGlobalNotificationsSettings().getBoolean(
                UmbraWarpPolicy.PREF_KEY_ENGAGEMENT_ENABLED,
                UmbraWarpPolicy.DEFAULT_ENGAGEMENT_ENABLED);
    }

    /**
     * The system VPN consent Intent, or null when consent is already granted. The host fragment
     * launches this via startActivityForResult and reports the outcome to
     * {@link #applyEnabled(Context, boolean)}.
     */
    public static Intent consentIntent(final Context context) {
        if (context == null) {
            return null;
        }
        return VpnService.prepare(context.getApplicationContext());
    }

    /**
     * Drive the live tunnel to the desired state. Call for UP only when consent is known to be
     * present, or for DOWN at any time. Runs off the main thread.
     */
    public static void applyEnabled(final Context context, final boolean enabled) {
        if (context == null) {
            return;
        }
        applyAsync(context.getApplicationContext(), enabled);
    }

    /**
     * Reconcile the live tunnel with the persisted opt-in on resume. Idempotent and safe: it never
     * engages while consent is still pending and is a no-op when nothing needs to change.
     */
    public static void syncOnResume(final Context context) {
        if (context == null) {
            return;
        }
        final Context app = context.getApplicationContext();
        if (isEnabled()) {
            if (VpnService.prepare(app) != null) {
                return; // consent still pending; the fragment consent flow drives bring-up
            }
            if (!TUNNEL.isUp()) {
                applyAsync(app, true);
            }
        } else if (TUNNEL.isUp()) {
            applyAsync(app, false);
        }
    }

    private static void applyAsync(final Context app, final boolean enabled) {
        Utilities.globalQueue.postRunnable(() -> {
            try {
                final UmbraWarpEngine.Decision decision = UmbraWarpEngine.reconcile(
                        enabled,
                        TUNNEL,
                        UmbraWarpConfSuppliers.forDevice(app),
                        UmbraWarpBackends.forDevice(app));
                FileLog.d(TAG + " reconcile(enabled=" + enabled + ") -> " + decision);
            } catch (final Throwable t) {
                FileLog.e(t);
            }
        });
    }
}
'''


def patch_controller(src):
    write_if_changed(os.path.join(warp_dir(src), "UmbraWarpController.java"),
                     CONTROLLER_JAVA, "UmbraWarpController.java")


def patch_activity(src):
    write_if_changed(os.path.join(src, *UMBRA_DIR, "UmbraWarpActivity.java"),
                     ACTIVITY_JAVA, "UmbraWarpActivity.java")


def patch_gradle(src):
    path = os.path.join(src, "TMessagesProj", "build.gradle")
    if not os.path.isfile(path):
        die("missing build.gradle: " + path)
    with io.open(path, "r", encoding="utf-8") as f:
        t = f.read()
    box = []
    old = "def verCode = 1282"
    new = "def verCode = 1283"
    if new in t and old not in t:
        box.append("verCode [already 1283]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1282->1283", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        die("usage: 127_warp_consent_result_gated.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    print("[patch127] Phase E.3c: result-gated VPN consent")
    patch_controller(src)
    patch_activity(src)
    patch_gradle(src)
    print("[patch127] done: UmbraWarpController + UmbraWarpActivity result-gated consent + verCode 1283")


if __name__ == "__main__":
    main()
