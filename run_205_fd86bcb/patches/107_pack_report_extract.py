#!/usr/bin/env python3
"""
107_pack_report_extract.py — Extract Pack step logic to ci/umbra_pack_report.sh
  + fix the expr-length guard to measure RAW (with YAML indent).

INFRA-ONLY patch (does NOT touch the NagramX Android source tree).
The actual edits are to the buildkit repo's .github/workflows/build.yml +
ci/umbra_pack_report.sh + ci/umbra_check_expr_length.sh, committed directly
(same pattern as patches 104/105 and the v8.6.1 D1/D2/D3 fixes).

WHY THIS PATCH EXISTS:
  Build #186 (tip 21f67a3) FAILED at workflow-parse time:
    Invalid workflow file: .github/workflows/build.yml#L1
    (Line: 760, Col: 14): Exceeded max expression length 21000
  Root cause: GitHub counts the run: block scalar RAW (including YAML
  indentation, 10 spaces/line), NOT the PyYAML-stripped value. The Pack
  step's run: block was 20993 chars stripped (under 21000) but 24683 chars
  RAW (over by 3683). The pre-patch-107 guard measured stripped and
  false-passed.

FIX (committed directly to buildkit, not applied to NagramX tree):
  1. Extracted the Pack step's proof-generation + audit + bundle-assembly
     (~390 lines) into ci/umbra_pack_report.sh. The Pack step's run: block
     is now a thin ~12-line call that exports env vars + invokes the script.
     Pack run: block RAW now ~1200 chars (was 24683) — massive headroom.
  2. Fixed ci/umbra_check_expr_length.sh to measure run: blocks RAW (with
     YAML indentation), NOT PyYAML-stripped. This is the guard fix that
     would have caught #186.

SEMANTICS PRESERVED (identical to pre-extraction):
  - evidence_table.md AND evidence_gate_proof.txt still generated, non-empty,
    packed into $BUNDLE_DIR/proof/.
  - Order: generate evidence_table -> evidence-gate (no continue-on-error) -> Pack.
  - §7 mask clause: failure() && compile-gate=='success' && evidence-gate!='failure'.
  - Base pin FORK_SHA=80c60404, verCode 1264, versionName 12.9.0.
  - compile-gate + signing UNTOUCHED.

Usage: python3 107_pack_report_extract.py <nagramx-src-root>
  (No-op on the NagramX tree — infra changes are committed directly to buildkit.)
"""
import sys, os

SRC = sys.argv[1]
if not os.path.isdir(SRC):
    raise SystemExit(f"PATCH 107 FAIL: src root not found: {SRC}")

# No-op on the NagramX tree. The actual edits are to the buildkit repo:
#   .github/workflows/build.yml (Pack step -> thin call to ci/umbra_pack_report.sh)
#   ci/umbra_pack_report.sh (NEW — extracted Pack logic)
#   ci/umbra_check_expr_length.sh (fixed to measure RAW with-indent)
# These are committed directly (same pattern as patches 104/105 + v8.6.1 D1/D2/D3).

print("  (infra-only patch — no NagramX tree edits)")
print("  buildkit edits committed directly:")
print("    .github/workflows/build.yml: Pack step -> thin call to ci/umbra_pack_report.sh")
print("    ci/umbra_pack_report.sh: NEW (extracted Pack logic, ~390 lines)")
print("    ci/umbra_check_expr_length.sh: fixed to measure run: blocks RAW (with YAML indent)")
print("  Patch 107 (Pack extract + guard RAW fix) documented successfully.")
