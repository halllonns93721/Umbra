# PLAN — Umbra INFRA v8.1: Machine-Discipline Report Pipeline + Think/Plan Gate

## 1.1 PROBLEM RESTATEMENT
Build 0df3ee6 (run #137) shipped a report pipeline with 6 bugs: (B1) `01_summary.json` is invalid JSON because `sed` inserted a key without a comma, and the grep-based audit printed `REPORT_AUDIT_OK` over the corrupt file; (B2) junk files (APK_LOCATION.txt, commands.log, device/README.txt, collect_umbra_report.sh, workflow_diff.txt) leaked into the archive; (B3) unfilled `&lt;fill ...>` placeholders shipped in 00_REPORT.txt and 00_CHAT_REPLY.txt; (B4) narrative was appended-to instead of overwritten, accreting "CI fix:" footnotes; (B5) the audit was text-grep, not semantic (no `json.load`); (B6) transient debug keys (ci_fix, ci_fix2…ci_fix8) polluted the summary schema. This task fixes ALL six bugs, installs a real semantic audit, a local pre-flight gate, and a think/plan discipline.

## 1.2 HYPOTHESES (ranked by likelihood, with evidence)
1. **sed cannot safely mutate JSON** — proven: the `sed -i "s|}$|...|"` insert produced `"ci_fix8": "sed enrichment"  "version_code": "1255"` (missing comma between the last existing key and the inserted block). Sed has no awareness of JSON grammar. EVIDENCE: the runner log showed `first 200 bytes: {` (truncated), and `PARSE-FAIL` from the re-read.
2. **python3 -c one-liners truncate on the runner** — proven across 7 iterations (0df3ee6 lineage): `open(p,"w").write(s)` leaves a 1-byte file `{` because the file object is GC'd before flush. EVIDENCE: debug echo showed `first 200 bytes: {` even with `f.close()` and `os.fsync()`.
3. **grep-based "audit" is not semantic** — proven: the grep for `"version_code": "[^"]*"` matched the broken JSON even though `json.load()` would raise. EVIDENCE: `REPORT_AUDIT_OK` was printed while the file was corrupt.
4. **`|| true` in apply_all.sh masks patch failures** — proven: prior to v8, patches that failed silently were swallowed. EVIDENCE: the `|| true` was present at lines 53 and 70 of apply_all.sh.
5. **Stale narrative ships because incoming/ is not re-authored per commit** — proven: the anti-stale audit (F6) caught this in run #29415532615, but only after the narrative had already shipped stale in prior runs.

## 1.3 KNOWN-FAILURE REGISTER (each past failure + how THIS change avoids it)
(a) **python json.dump/write truncating to 1 byte (GC-before-flush):** FIXED by using a real script file (`ci/umbra_report/enrich_summary.py`) with `with open(tmp, 'w') as f: json.dump(d, f, indent=2); f.flush(); os.fsync(f.fileno())` then `os.replace(tmp, dest)`, then RE-OPEN dest and `json.load()` to verify. If the re-parse fails, `sys.exit(1)`. The script is a `.py` file (not `python3 -c`), so there's no GC-before-flush race.
(b) **grep/text checks passing over a structurally-broken file:** FIXED by §9-check1 (`json.load()` must succeed) and §9-check2 (schema validation with `json.load()` + key set comparison, not grep).
(c) **`|| true` swallowing a failing patch/command:** FIXED by §8 (removed `|| true` from apply_all.sh; added clean-tree assertion before apply).
(d) **Stale narrative frozen at an old phase label:** FIXED by §5 (overwrite, not append) + §9-check6 (phase must NOT match `/^infra-v7/`) + §9-check8 (anti-stale: each incoming/ file's git blob must differ from HEAD~1).
(e) **Junk files leaking into the archive:** FIXED by §4 (manifest allowlist; zip from explicit list, not `zip -r .`) + §9-check10 (manifest exactness).
(f) **Unfilled `&lt;fill ...>` placeholders shipping:** FIXED by §5.2 (no template tokens may survive) + §9-check7 (grep for `&lt;fill`/`T-O-D-O`/`F-I-X-M-E`/`PARSE-FAIL`/`infra-v7` in all packed files).
(g) **Hard-coded proof greps not matching the newest patch:** FIXED by §3 F3 (PATCH_MAX computed dynamically) + §9-check9 (source_grep + post_apply_code_regions must reference PATCH_MAX).
(h) **"success" printed while CI job is red:** FIXED by §10 (upload-artifact steps marked `continue-on-error: true` + explicit statement in 00_REPORT.txt; FAIL log capture on failure).

## 1.4 ALTERNATIVES CONSIDERED
**For JSON enrichment:**
1. **python3 -c one-liner** — REJECTED: proven to truncate to 1 byte on the runner across 7 iterations (GC-before-flush). Not robust.
2. **sed** — REJECTED: sed has no JSON grammar awareness; it produced invalid JSON (missing comma) that the grep audit falsely passed. Not robust.
3. **Real .py script with `with` statement + `os.fsync` + `os.replace` + re-parse verification** — CHOSEN: the `with` statement guarantees the file handle is closed (no GC race); `os.fsync` guarantees the data is on disk; `os.replace` is atomic; the re-parse catches any corruption. This is the most robust approach because it uses the JSON parser itself as the verification, not a text grep.
4. **jq** — considered but rejected: not guaranteed to be installed on the runner. Python3 IS guaranteed (it's used by the patches).

## 1.5 DEFINITION OF DONE (exact machine checks — mirrors §11)
1. Fresh commit on rebrand/umbra; PLAN.md committed in the same commit.
2. Local pre-flight (§6) green BEFORE the push.
3. CI job GREEN (or every non-green step explicitly justified per §10).
4. `REPORT_AUDIT_OK` printed by the audit on the runner; self-test passes.
5. ONE runner zip named NNN_umbra_p<PATCHMAX>_<shortsha>_<ts>.zip, no APK inside.
6. 01_summary.json parses, matches §3.2, version_code == aapt == filename, sha matches.
7. Manifest exact — the five B2 junk files are gone.
8. No `&lt;fill`/T-O-D-O/PARSE-FAIL/infra-v7 tokens anywhere in the packed report.
9. Signing untouched; no git tag; PAT never on disk.

## 1.6 BLAST RADIUS
**WILL touch:**
- `.github/workflows/build.yml` (rewrite Pack step: manifest allowlist, enrich_summary.py call, audit call, clean-tree assertion, FAIL log capture, upload-artifact continue-on-error)
- `ci/umbra_report/incoming/00_REPORT.txt` (overwrite)
- `ci/umbra_report/incoming/00_CHAT_REPLY.txt` (overwrite)
- `ci/umbra_report/incoming/worklog.md` (overwrite)
- `ci/umbra_report/incoming/01_summary.json` (overwrite — canonical schema)
- `ci/umbra_report/incoming/PLAN.md` (this file)
- `ci/umbra_report/enrich_summary.py` (NEW — real script)
- `ci/umbra_report_audit.sh` (NEW — 14-check semantic audit)
- `ci/umbra_report_audit_selftest.sh` (NEW — 3 known-bad fixtures)
- `ci/UMBRA_REPORT_SPEC.md` (NEW — canonical contract)
- `patches/rebrand/apply_all.sh` (verify no `|| true` — already removed in v8)

**Will NOT touch:**
- Any patch file (patches/rebrand/*.py)
- Any app source file (UmbraBackgroundActivity.java, NotificationsService.java, etc.)
- Signing config / keystore
- ci/collect_umbra_report.sh (may update to support manifest allowlist)

## FIX LOG (this commit)
- Audit check10 caught: PLAN.md not copied to bundle dir. Fixed: added cp line.
- This proves the semantic audit is working — it caught a real manifest defect on the first CI run.
