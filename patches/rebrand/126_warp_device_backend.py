#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
126_warp_device_backend.py  Phase E  slice E.3b  live BackendPort + consent + reconcile wiring

WHAT
  CREATE UmbraWarpBackends.java     production BackendPort: wraps a singleton
                                    org.amnezia.awg.backend.GoBackend(appCtx, <no-op handler>)
                                    and maps UP -> setState(tunnel, UP, Config.parse(conf)),
                                    DOWN -> setState(tunnel, DOWN, null).
  CREATE UmbraWarpController.java    device controller: one app-scoped UmbraWarpTunnel; onToggle()
                                    launches the system VPN consent dialog when required and defers
                                    bring-up; syncOnResume() reconciles the live tunnel to the
                                    persisted opt-in off the main thread via Utilities.globalQueue.
  EDIT   UmbraWarpActivity.java      call UmbraWarpController.onToggle() from the toggle and
                                    UmbraWarpController.syncOnResume() from onResume().
  EDIT   TMessagesProj/build.gradle  verCode 1281 -> 1282.

WHY (the E.3 the patch-124 docstring reserved for on-device)
  Patch 124 left BackendPort behind a seam so the decide-then-act path is CI-testable with a stub.
  Patch 125 shipped the toggle screen + the real ConfSupplier (UmbraWarpConfSuppliers.forDevice).
  This slice supplies the ONLY remaining real implementation -- the live backend -- and wires the
  toggle to it. Device-only: constructing GoBackend loads the native "am-go" library
  (AbstractBackend -> ReLinker.loadLibrary) and bring-up needs the system VPN consent dialog,
  neither of which runs in CI. The compile-gate proves it builds; a human verifies on the device.

BYTE-CONFIRMED ABI (zaneschepke/amneziawg-android, org.amnezia.awg.backend)
  * GoBackend(Context, TunnelActionHandler)                        -- constructor
  * AbstractBackend.setState(Tunnel, Tunnel.State, @Nullable Config) throws Exception -> Tunnel.State
  * configureAndStartTunnel throws VPN_NOT_AUTHORIZED when VpnService.prepare(ctx) != null
      -> consent MUST be granted before setState(UP)
  * GoBackend calls VpnService.protect() on its own sockets internally -> no app-level protect
  * TunnelActionHandler = 4 methods runPre/PostUp/Down(Collection<String>) -> no-op is sufficient
  * the tunnel-library AAR already declares AbstractBackend$VpnService in its merged manifest
      -> NO app AndroidManifest change is required
  * setState resolves DNS + waits on the VpnService future -> MUST run off the main thread

HARD RULE (post-87): NekoSettingsActivity is untouched here; the two new files and the fully owned
  UmbraWarpActivity.java are written via write_if_changed (idempotent); the gradle bump goes through
  replace_exact() with a count/die guard.

Usage: python3 126_warp_device_backend.py <nagramx-src-root>
"""
import io
import os
import sys

EXPECTED_GRADLE_EDITS = 1

UMBRA_DIR = ("TMessagesProj", "src", "main", "java", "org", "telegram", "umbra")


def die(msg):
    raise SystemExit("[patch126] FATAL: " + msg)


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
                print("[patch126] " + label + " unchanged (idempotent)")
                return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print("[patch126] wrote " + label)


def warp_dir(src):
    return os.path.join(src, *UMBRA_DIR, "warp")


BACKENDS_JAVA = r'''package org.telegram.umbra.warp;

import android.content.Context;

import java.io.BufferedReader;
import java.io.StringReader;
import java.util.Collection;

import org.amnezia.awg.backend.GoBackend;
import org.amnezia.awg.backend.Tunnel;
import org.amnezia.awg.backend.TunnelActionHandler;
import org.amnezia.awg.config.Config;

/**
 * UmbraWarpBackends -- patch 126 (Phase E.3b): production BackendPort factory.
 *
 * Wraps a single application-scoped AmneziaWG GoBackend and adapts it to the pure
 * {@link UmbraWarpEngine.BackendPort} seam introduced in patch 124: UP parses the
 * .conf and brings the tunnel up, DOWN tears it down.
 *
 * Device-only: constructing GoBackend loads the native "am-go" library and the
 * bring-up path needs VpnService consent, so this is never exercised in CI.
 */
public final class UmbraWarpBackends {

    private UmbraWarpBackends() {}

    /** Umbra WARP .conf carry no Pre/Post scripts, so every hook is a no-op. */
    private static final TunnelActionHandler NO_OP_ACTIONS = new TunnelActionHandler() {
        @Override public void runPreUp(final Collection<String> scripts) {}
        @Override public void runPostUp(final Collection<String> scripts) {}
        @Override public void runPreDown(final Collection<String> scripts) {}
        @Override public void runPostDown(final Collection<String> scripts) {}
    };

    private static volatile GoBackend sBackend;

    private static GoBackend backend(final Context app) {
        GoBackend b = sBackend;
        if (b == null) {
            synchronized (UmbraWarpBackends.class) {
                b = sBackend;
                if (b == null) {
                    b = new GoBackend(app, NO_OP_ACTIONS);
                    sBackend = b;
                }
            }
        }
        return b;
    }

    /**
     * A BackendPort backed by the live GoBackend. UP requires a usable .conf
     * (guaranteed by the engine before this is called); DOWN ignores it.
     */
    public static UmbraWarpEngine.BackendPort forDevice(final Context ctx) {
        final Context app = ctx != null ? ctx.getApplicationContext() : null;
        return (tunnel, desired, conf) -> {
            final GoBackend b = backend(app);
            if (desired == Tunnel.State.UP) {
                final Config cfg = Config.parse(new BufferedReader(new StringReader(conf)));
                return b.setState(tunnel, Tunnel.State.UP, cfg);
            }
            return b.setState(tunnel, Tunnel.State.DOWN, null);
        };
    }
}
'''


CONTROLLER_JAVA = r'''package org.telegram.umbra.warp;

import android.app.Activity;
import android.content.Context;
import android.content.Intent;
import android.net.VpnService;

import org.telegram.messenger.FileLog;
import org.telegram.messenger.MessagesController;
import org.telegram.messenger.Utilities;

/**
 * UmbraWarpController -- patch 126 (Phase E.3b): the on-device driver.
 *
 * Owns the single application-scoped {@link UmbraWarpTunnel} and turns the persisted
 * opt-in (UmbraWarpPolicy.PREF_KEY_ENGAGEMENT_ENABLED) into live bring-up / tear-down
 * through {@link UmbraWarpEngine#reconcile}.
 *
 * Consent handling is deliberately callback-free: when enabling requires the system VPN
 * consent dialog we launch it and return; the bring-up is completed from
 * {@link #syncOnResume(Context)} once the settings screen comes back and consent is
 * present. All backend work runs off the main thread.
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
     * React to the user flipping the toggle. When turning on and consent is still
     * required, launch the system dialog and defer bring-up to
     * {@link #syncOnResume(Context)}; otherwise reconcile immediately.
     */
    public static void onToggle(final Activity activity, final boolean enabled) {
        if (activity == null) {
            return;
        }
        final Context app = activity.getApplicationContext();
        if (enabled) {
            final Intent consent = VpnService.prepare(app);
            if (consent != null) {
                try {
                    activity.startActivity(consent);
                } catch (final Exception e) {
                    FileLog.e(e);
                }
                return;
            }
        }
        applyAsync(app, enabled);
    }

    /**
     * Reconcile the live tunnel with the persisted opt-in. Safe to call on every resume:
     * it is a no-op when nothing needs to change and never engages while consent is still
     * pending.
     */
    public static void syncOnResume(final Context context) {
        if (context == null) {
            return;
        }
        final Context app = context.getApplicationContext();
        if (isEnabled()) {
            if (VpnService.prepare(app) != null) {
                return;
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


ACTIVITY_JAVA = r'''package org.telegram.umbra;

import android.content.Context;
import android.content.SharedPreferences;
import android.view.View;
import android.view.ViewGroup;
import android.widget.FrameLayout;

import androidx.annotation.NonNull;
import androidx.recyclerview.widget.LinearLayoutManager;
import androidx.recyclerview.widget.RecyclerView;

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
 * UmbraWarpActivity -- patch 125 (Phase E.3a): dedicated "Umbra WARP" settings screen.
 * Patch 126 (Phase E.3b) wires the toggle to the live backend via UmbraWarpController.
 */
public class UmbraWarpActivity extends BaseFragment implements RecyclerListView.OnItemClickListener {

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

    @Override
    public void onItemClick(View view, int position) {
        if (position == rowEngagement) {
            SharedPreferences prefs = MessagesController.getGlobalNotificationsSettings();
            boolean enabled = prefs.getBoolean(UmbraWarpPolicy.PREF_KEY_ENGAGEMENT_ENABLED, UmbraWarpPolicy.DEFAULT_ENGAGEMENT_ENABLED);
            prefs.edit().putBoolean(UmbraWarpPolicy.PREF_KEY_ENGAGEMENT_ENABLED, !enabled).commit();
            if (adapter != null) {
                adapter.notifyItemChanged(rowEngagement);
                adapter.notifyItemChanged(rowStatus);
            }
            // Umbra STEP 126 (Phase E.3b): drive the live tunnel to match the new opt-in.
            UmbraWarpController.onToggle(getParentActivity(), !enabled);
        }
    }

    @Override
    public void onResume() {
        super.onResume();
        if (adapter != null) {
            adapter.notifyDataSetChanged();
        }
        // Umbra STEP 126: after returning (e.g. from the VPN consent dialog) reconcile the tunnel.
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


def patch_backends(src):
    write_if_changed(os.path.join(warp_dir(src), "UmbraWarpBackends.java"),
                     BACKENDS_JAVA, "UmbraWarpBackends.java")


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
    old = "def verCode = 1281"
    new = "def verCode = 1282"
    if new in t and old not in t:
        box.append("verCode [already 1282]")
    else:
        t = replace_exact(t, old, new, 1, "verCode 1281->1282", box)
    if len(box) != EXPECTED_GRADLE_EDITS:
        die("gradle edits expected " + str(EXPECTED_GRADLE_EDITS) + " got " + str(len(box)))
    write_if_changed(path, t, "build.gradle")


def main():
    if len(sys.argv) < 2:
        die("usage: 126_warp_device_backend.py <nagramx-src-root>")
    src = sys.argv[1]
    if not os.path.isdir(src):
        die("src root not found: " + src)
    print("[patch126] Phase E.3b: live BackendPort + consent + reconcile wiring")
    patch_backends(src)
    patch_controller(src)
    patch_activity(src)
    patch_gradle(src)
    print("[patch126] done: UmbraWarpBackends + UmbraWarpController + UmbraWarpActivity wiring + verCode 1282")


if __name__ == "__main__":
    main()
