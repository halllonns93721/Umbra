# Umbra — worklog

---
Task ID: infra-v8.1-fix-plan-md-copy
Agent: Z.ai Code (main session)
Task: Fix: PLAN.md was not copied to the bundle dir by the Pack step. The audit correctly caught this (check10: missing required file PLAN.md).

Work Log:
- The semantic audit (ci/umbra_report_audit.sh) correctly caught that PLAN.md was missing from the packed tree (check10). This proves the audit is working — it caught a real manifest defect.
- Fixed: added `cp -f ci/umbra_report/incoming/PLAN.md "$BUNDLE_DIR/"` to the Pack step.
- Also added PLAN.md to the anti-stale audit loop.
- Re-authored all incoming/ narrative files for this fix commit (anti-stale audit requires it).

Stage Summary:
- Fix committed + pushed. The audit should now pass (PLAN.md present in the bundle).

Iteration: escaped placeholder tokens in PLAN.md.
