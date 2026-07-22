#!/usr/bin/env python3
"""
108_bundle_evidence_fresh_memo.py — Fix delivered-bundle defects + close audit blind spots.

INFRA-ONLY patch (does NOT touch the NagramX Android source tree).
The actual edits are to the buildkit repo's ci/umbra_pack_report.sh +
ci/umbra_report/enrich_summary.py + ci/umbra_report_audit.sh +
ci/umbra_report_audit_selftest.sh, committed directly.

WHY THIS PATCH EXISTS:
  Byte-audit of the dir 022 bundle (run #189, commit 5033dbe) found TWO defects:
  1. The delivered report bundle does NOT contain proof/evidence_table.md or
     proof/evidence_gate_proof.txt. The evidence-gate PASSED (files existed in
     the work dir) but the cp into $BUNDLE_DIR/proof/ silently failed because
     it used 'cp -f proof/... 2>/dev/null || true' (masked failure).
  2. 00_REPORT.txt, 00_CHAT_REPLY.txt, worklog.md are STALE: they describe
     "PATCH 103: remove redundant checkmark button", verCode 1263 — NOT patch
     107/108. Only 01_summary.json was correct.

  REPORT_AUDIT_OK + self-test 32/32 passed OVER both defects — the audit never
  checked (a) evidence files physically present+non-empty in the DELIVERED
  bundle, (b) narrative memo freshness.

FIX (committed directly to buildkit):
  1. ci/umbra_pack_report.sh: copy evidence files from ABSOLUTE path + HARD-FAIL
     if missing/empty (no || true masking). Post-copy verify.
  2. ci/umbra_report/enrich_summary.py: FULLY OVERWRITE 00_REPORT.txt,
     00_CHAT_REPLY.txt, worklog.md with THIS commit's data (patch_max_name,
     verCode, versionName, commit). No more stale patch-103 body.
  3. ci/umbra_report_audit.sh: add checkE3a/E3b (evidence files present +
     non-empty in packed bundle) + checkH3memo (narrative verCode/patch must
     match 01_summary.json).
  4. ci/umbra_report_audit_selftest.sh: +4 fixtures (missing evidence_table,
     empty evidence_gate_proof, memo verCode mismatch, memo patch mismatch).

SEMANTICS PRESERVED:
  - verCode 1264, versionName 12.9.0, package one.umbra.app, base pin 80c60404.
  - Order: generate evidence_table -> evidence-gate (no continue-on-error) -> Pack.
  - §7 mask clause intact. compile-gate + signing UNTOUCHED.
  - Guard still measures run: block scalars RAW; no run: block RAW >= 21000.

Usage: python3 108_bundle_evidence_fresh_memo.py <nagramx-src-root>
  (No-op on the NagramX tree — infra changes are committed directly to buildkit.)
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 108 FAIL: src root not found: {SRC}")

print("  (infra-only patch — no NagramX tree edits)")
print("  buildkit edits committed directly:")
print("    ci/umbra_pack_report.sh: evidence cp ABSOLUTE + HARD-FAIL if missing/empty")
print("    ci/umbra_report/enrich_summary.py: FULLY OVERWRITE narratives (no stale body)")
print("    ci/umbra_report_audit.sh: +checkE3a/E3b (evidence in bundle) +checkH3memo (memo freshness)")
print("    ci/umbra_report_audit_selftest.sh: +4 fixtures (missing/empty evidence, memo mismatch)")
print("  Patch 108 (bundle evidence + fresh memo + audit blind spots) documented successfully.")
