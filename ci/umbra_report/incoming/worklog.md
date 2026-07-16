# Umbra — worklog

---
Task ID: patch96-fix-red2-g2-compile-gate
Agent: Z.ai Code (main session)
Task: Fix patch 96 red #2 (4 compile errors) + install G2 CI compile-gate (v8.5).

Work Log:
- Read AGENTS.md + ci/UMBRA_REPORT_SPEC.md (v8.5 constitution, G1-G3).
- Rebuilt apply-time tree (base 749ca56 + patches 1..96). Confirmed 4 errors present.
- Applied 4 fixes to 96_peer_view_history.py generated content (EXPECTED_TOTAL stays 11):
  1. NekoSettingsActivity onBindViewHolder: LocaleController.getString("UmbraViewHistory", R.string.UmbraViewHistory) → getString(R.string.UmbraViewHistory) (static import provides getString).
  2. UmbraViewHistoryActivity: setVerticalScrollbarEnabled → setVerticalScrollBarEnabled (capital B).
  3. UmbraViewHistoryActivity ListAdapter: added @Override isEnabled(RecyclerView.ViewHolder holder){return true;} (abstract in SelectionAdapter).
  4. UmbraViewHistoryActivity: new UserCell(context) → new UserCell(context, 0, 0, false) (no single-arg ctor).
- G1 verification: no Android SDK in sandbox. Per spec G1 fallback, grep-verified all 14 items: imports resolve, constructor signatures match, method signatures exist, drawables/strings exist. All PASS.
- G2 compile-gate installed in .github/workflows/build.yml:
  - New step "Umbra G2 compile-gate" (id: compile-gate) runs TMessagesProj:compileReleaseJavaWithJavac BEFORE the full build.
  - Build step gated: if: steps.compile-gate.outcome == 'success' (skips full build on compile fail, saves ~4 min).
  - §7 increment step gated: if: failure() && steps.compile-gate.outcome == 'success' (COMPILE-FAIL does NOT burn §7 ceiling).
  - No continue-on-error on compile-gate: a compile failure makes the job red (all subsequent if: success() steps skipped).
- Re-applied patches 1..96 to fresh clone: 11 edits + 2 new files asserted. All 4 fixes verified in generated files.
- Self-test: 15/15 fixtures pass. YAML: 28 steps, valid.

Stage Summary:
- Forward commit on top of e8e7d1b. Awaiting push + CI.
- If CI goes green: verify bundle bytes (sha256, apksigner, aapt: vc=1256, package=one.umbra.app).
- If CI goes red on COMPILE-FAIL: §7 counter NOT incremented (G2). Fix + push again.
- If CI goes red post-compile: §7 counter increments (ceiling 2).
