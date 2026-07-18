#!/usr/bin/env bash
# ci/umbra_check_expr_length.sh — v8.7 patch 107: guard against GitHub's 21000-char expression limit.
#
# GitHub Actions rejects a workflow file at ingestion if ANY single ${{ }} expression OR
# any run: block scalar exceeds 21000 chars. CRITICAL: GitHub counts the run: block
# scalar RAW — INCLUDING the YAML common indentation (10 spaces/line typical), NOT the
# PyYAML-stripped value. The pre-patch-107 guard measured PyYAML-stripped and false-passed
# the Pack step (stripped=20993, raw=24683) — causing build #186 to fail at validation.
#
# This scanner measures BOTH:
#   1. Every ${{ }} expression (raw text, char length).
#   2. Every run: block scalar RAW (with YAML indentation, as GitHub counts it).
# Fails hard if ANY is >= limit (default 21000).
#
# Usage: ci/umbra_check_expr_length.sh <workflow.yml>
# Exit 0 if all under limit; 1 if any >= limit.
set -euo pipefail

FILE="${1:?usage: umbra_check_expr_length.sh <workflow.yml>}"
[ -f "$FILE" ] || { echo "FILE_NOT_FOUND: $FILE" >&2; exit 2; }

LIMIT="${UMBRA_EXPR_LIMIT:-21000}"

python3 - "$FILE" "$LIMIT" <<'PYEOF'
import sys, re
path = sys.argv[1]
limit = int(sys.argv[2])

with open(path, encoding="utf-8") as f:
    lines = f.readlines()

raw = "".join(lines)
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
    all_items.append((length, line_num, "expr", full[:70]))
    if length >= limit:
        violations.append((length, line_num, "expr", full[:70]))
    i = end + 2

# 2. Scan every run: | block scalar RAW (WITH YAML indentation — what GitHub counts).
#    Find each "run: |" line, then collect all subsequent lines that are blank OR
#    indented more than the run: | line's indent. Measure the RAW joined length.
run_re = re.compile(r'^(\s+)run:\s*\|')
name_re = re.compile(r'^\s+-\s+name:\s+(.+)$')
for li, line in enumerate(lines):
    m = run_re.match(line)
    if not m:
        continue
    run_indent = len(m.group(1))
    # find the step name (search backwards up to 15 lines)
    sname = "(no name)"
    for j in range(li, max(li-15, 0), -1):
        nm = name_re.match(lines[j])
        if nm:
            sname = nm.group(1).strip()[:50]
            break
    # collect raw block scalar content (blank OR indented > run_indent)
    content_lines = []
    k = li + 1
    while k < len(lines):
        ln = lines[k]
        if ln.strip() == "":
            content_lines.append(ln); k += 1; continue
        line_indent = len(ln) - len(ln.lstrip())
        if line_indent > run_indent:
            content_lines.append(ln); k += 1
        else:
            break
    raw_block = "".join(content_lines)
    raw_len = len(raw_block)
    all_items.append((raw_len, li+1, "run:RAW", sname))
    if raw_len >= limit:
        violations.append((raw_len, li+1, "run:RAW", sname))

all_items.sort(key=lambda x: -x[0])
print("Scanned: " + str(len(all_items)) + " items (${{}} expressions + run: blocks RAW) in " + path)
print("GitHub limit: " + str(limit) + " chars (RAW with YAML indent for run: blocks)")
print()
print("TOP 8 by length:")
print("  rank | len    | line | type     | preview")
for rank, (length, ln, typ, prev) in enumerate(all_items[:8], 1):
    print("  " + str(rank).rjust(4) + " | " + str(length).rjust(6) + " | L" + str(ln).rjust(4) + " | " + typ.ljust(8) + " | " + prev[:55])

if violations:
    print()
    print("VIOLATIONS (>= " + str(limit) + "):")
    for length, ln, typ, prev in violations:
        print("  " + typ + " at L" + str(ln) + ": " + str(length) + " chars — " + prev[:55])
    print()
    print("EXPR_LENGTH_CHECK: FAIL — " + str(len(violations)) + " violation(s) >= limit " + str(limit))
    sys.exit(1)
else:
    print()
    print("EXPR_LENGTH_CHECK: PASS — all under " + str(limit))
    sys.exit(0)
PYEOF
