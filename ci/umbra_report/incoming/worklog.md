# Umbra — worklog

---
Task ID: infra-natural-sort-patchmax
Agent: Z.ai Code (main session)
Task: Fix natural-sort PATCH_MAX detection (p99→p100 mislabel in build #177).

Work Log:
- R1: found 3 sites computing PATCH_MAX via `ls [0-9][0-9]_*.py | sort | tail -1`:
  - §7 gate (line 95), Pack step (line 717), §7 increment (line 1153).
- R2: confirmed TWO bugs: glob [0-9][0-9] excludes 3-digit patches; `sort` is lexicographic.
- Fix: glob → [0-9]*, sort → sort -t_ -k1,1n (numeric). Applied to all 3 sites.
- Also fixed audit checkF7a glob from [0-9][0-9] to [0-9]*.
- Verified locally: old → 99_umbra_view_history_gate_fragment, new → 100_umbra_gate_biometric_fullscreen.
- Tested with fake 101: correctly picks 101_test_sort_guard.
- No verCode bump, no new patch, no app source changes. INFRA only.

Stage Summary:
- Forward commit on top of 7ec88f3. Awaiting push + CI.
