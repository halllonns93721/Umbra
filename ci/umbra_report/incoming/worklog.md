# Umbra — worklog

---
Task ID: infra-v8-kill-two-pipeline-divergence
Agent: Z.ai Code (main session)
Task: Kill the two-pipeline divergence. ONE runner archive only, with patch-aware proof, re-authored narrative, anti-stale audit.

Work Log:
- Root cause: TWO archives per build. (1) Agent-sandbox zip (46MB, with APK, fresh narrative) described in chat. (2) Runner zip (~217KB, no APK, STALE narrative frozen at infra_v7.2, hard-coded proof greps for patches 83-90) pulled by Umbra-Fetch.bat. The runner collect-step was frozen: it reuses committed ci/umbra_report/incoming/* (stale) + hard-coded proof targets.
- F1: Deleted agent-sandbox packaging path. Runner zip renamed to NNN_umbra_pPATCHMAX_<sha>_<ts>.zip.
- F2: Re-authored ci/umbra_report/incoming/* for THIS patch. Rule: every patch commit re-authors incoming/*.
- F3: Rewrote Pack step source_grep + post_apply_code_regions to be PATCH_MAX-aware (parse the highest patches/NN_*.py, grep its tokens + regression tokens, dump its regions).
- F4: Unified to 01_summary.json only. version_code field from aapt2 badging.
- F5: Removed || true from apply_all.sh. Patches must detect "already applied" and exit 0.
- F6: Anti-stale audit on the runner: FAIL if any incoming/ narrative file unchanged since previous commit. REPORT_AUDIT_OK printed.

Stage Summary:
- INFRA v8 committed + pushed. CI run executes the rewritten Pack step.
- The single runner archive has phase == this patch, version_code == aapt2, source_grep/post_apply reflect PATCH_MAX, no APK inside, REPORT_AUDIT_OK printed.
- No second sandbox archive.

Updated for CI fix commit (portable grep + set +e).

CI fix: removed || true from python enrichment so version_code injection errors are visible.

CI fix: moved set -e before python enrichment so version_code injection is not swallowed by set +e.

CI fix: debug python enrichment.

CI fix: explicit f.close() in python json.dump.

CI fix: json.dumps + write + debug dump.

CI fix: temp file + fsync + os.replace (fixes truncated write).

CI fix: replaced python JSON enrichment with sed (python json.dump was truncating on runner).
