#!/usr/bin/env bash
# ci/umbra_check_expr_length.sh — v8.7: guard against GitHub's 21000-char expression limit.
#
# GitHub Actions rejects a workflow file at ingestion if ANY single ${{ }} expression OR
# any run: block (evaluated as one interpolated string) exceeds 21000 chars. actionlint
# does NOT catch this. This scanner is the real guard.
#
# Usage: ci/umbra_check_expr_length.sh <workflow.yml>
# Exit 0 if all expressions/run-blocks are under the limit; 1 if any exceed it.
# Prints: rank | length | line | type | preview, sorted by length descending.
set -euo pipefail

FILE="${1:?usage: umbra_check_expr_length.sh <workflow.yml>}"
[ -f "$FILE" ] || { echo "FILE_NOT_FOUND: $FILE" >&2; exit 2; }

LIMIT="${UMBRA_EXPR_LIMIT:-21000}"

python3 - "$FILE" "$LIMIT" <<'PYEOF'
import sys, yaml
path = sys.argv[1]
limit = int(sys.argv[2])

with open(path, encoding="utf-8") as f:
    raw = f.read()

violations = []
all_items = []

# 1. Scan raw text for ${{ }} expressions (non-nested, first-match greedy).
i = 0
while i < len(raw):
    idx = raw.find("${{", i)
    if idx == -1:
        break
    end = raw.find("}}", idx + 3)
    if end == -1:
        break
    full = raw[idx:end+2]
    line_num = raw.count("\n", 0, idx) + 1
    col = idx - (raw.rfind("\n", 0, idx) + 1) + 1
    length = len(full)
    all_items.append((length, line_num, col, "expr", full[:70]))
    if length > limit:
        violations.append((length, line_num, col, "expr", full[:70]))
    i = end + 2

# 2. Scan each run: block (GitHub counts the whole interpolated run string).
d = yaml.safe_load(raw)
if d and "jobs" in d:
    for jname, job in d.get("jobs", {}).items():
        for idx, step in enumerate(job.get("steps", [])):
            if not isinstance(step, dict):
                continue
            run = step.get("run")
            if not run:
                continue
            length = len(run)
            sname = step.get("name", "(no name)")[:50]
            sid = step.get("id", "(no id)")
            all_items.append((length, idx, 0, "run:" + sid, sname))
            if length > limit:
                violations.append((length, idx, 0, "run:" + sid, sname))

all_items.sort(key=lambda x: -x[0])
print("Scanned: " + str(len(all_items)) + " expressions/run-blocks in " + path)
print("GitHub limit: " + str(limit) + " chars per expression/run-block")
print()
print("TOP 5 by length:")
print("  rank | len    | line/step | type        | preview")
for rank, (length, ln, col, typ, prev) in enumerate(all_items[:5], 1):
    print("  " + str(rank).rjust(4) + " | " + str(length).rjust(6) + " | " + str(ln).rjust(9) + " | " + typ.ljust(11) + " | " + prev[:60])

if violations:
    print()
    print("VIOLATIONS (over " + str(limit) + "):")
    for length, ln, col, typ, prev in violations:
        print("  " + typ + " at line/step " + str(ln) + ": " + str(length) + " chars — " + prev[:60])
    print()
    print("EXPR_LENGTH_CHECK: FAIL — " + str(len(violations)) + " violation(s) over limit " + str(limit))
    sys.exit(1)
else:
    print()
    print("EXPR_LENGTH_CHECK: PASS — all under " + str(limit))
    sys.exit(0)
PYEOF
