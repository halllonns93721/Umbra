#!/usr/bin/env bash
# ci/umbra_pack_report.sh — v8.8: PC report-archive REMOVED (build-time reduction).
#
# WHY THIS EXISTS: the Pack step's `run:` block in build.yml exceeded GitHub's
# 21000-char expression limit. Extracting the bulk into this script shrinks the
# Pack step's run: block to a thin call, well under the limit.
#
# v8.8 CHANGE (owner-approved, 23 Jul 2026): the per-run PC archive under
# $UMBRA_DELIVERABLES_DIR/<NNN>/ (canonical-APK copy + report zip + umbra-fetch.bat
# + INDEX.txt + reports-branch push) is REMOVED — it added build time and the owner
# does not need local deliverables. The canonical APK stays in the workspace and is
# retained via the GitHub draft release (agent reach). ALL audit teeth are kept:
# AAR sha256 gate, mtime freshness assert, evidence-gate, apksigner/cert verify,
# FATAL semantic audit + --verify meta-check + selftest, §7 red-counter reset on
# green, and the F5 forward-history (tip_commit.txt) chain. Only the tiny state
# files (tip_commit.txt, red_counter_*) remain under $UMBRA_DELIVERABLES_DIR.
#
# Inputs (env vars, set by the thin Pack step in build.yml):
#   UMBRA_DELIVERABLES_DIR  — runner state root (/home/nikit/umbra_deliverables); v8.8: holds ONLY tip_commit.txt + red_counter_*
#   SHORT                   — buildkit commit short SHA
#   COMMIT_FULL             — buildkit commit full SHA
#   CANONICAL_APK           — canonical APK filename (umbra-v<vn>-<vc>-arm64-v8a.apk)
#   VN                      — versionName (from build step output)
#   VC                      — versionCode (from build step output)
#   JOB_START_EPOCH         — job start epoch (from bsha step output)
#   GITHUB_RUN_ID           — github.run_id (injected by Actions)
#   GITHUB_RUN_NUMBER       — github.run_number (injected by Actions)
#   GITHUB_RUN_STARTED_AT   — github.run_started_at (injected by Actions)
#   GITHUB_REF_NAME         — github.ref_name (injected by Actions)
#   GITHUB_WORKSPACE        — github.workspace (injected by Actions)
#   RESOLVED_TASK           — compile-gate resolved task (from env, if set)
#   ANDROID_HOME            — Android SDK root
#
# Working directory: extera-src (the NagramX checkout).
set -euo pipefail

# --- inputs ---
: "${UMBRA_DELIVERABLES_DIR:?UMBRA_DELIVERABLES_DIR required}"
: "${SHORT:?SHORT required}"
: "${COMMIT_FULL:?COMMIT_FULL required}"
: "${CANONICAL_APK