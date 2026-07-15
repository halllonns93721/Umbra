# PLAN — Umbra INFRA v8.2: Surgical Delta to v8.1

## 1.1 PROBLEM RESTATEMENT
Builds #138-#144 were 7 red runs. The build (assembleRelease) was fine; the REPORT step failed. Of 5 audit failures, 1 was real (PLAN.md not copied) and 4 were FALSE POSITIVES on legitimate descriptive text. The checker was brute-forcing the INPUT docs (escaping <fill, rephrasing TODO/FIXME) instead of fixing the CHECKER's SCOPE. Also: a stale report got paired with a fresh APK (divergence). This delta fixes both.

## 1.2 HYPOTHESES
1. The audit check7 was a bundle-wide grep for <fill|TODO|FIXME|PARSE_FAIL|infra_v7 — it false-positived on PROSE that legitimately names these tokens. FIX: restrict scan to machine-generated VALUES only (D1).
2. PLAN.md was packed into the bundle, so its prose was subject to check7. FIX: PLAN.md is repo-only (D2).
3. The anti-stale check8 compared against HEAD~1, which breaks on amend/force-push. FIX: compare against previous report's recorded hashes (D3).
4. The APK was pulled from the live build dir (always latest) while the report only refreshed on green — divergence. FIX: APK published to delivery dir ONLY on REPORT_AUDIT_OK (D4).
5. No hard stop after red runs — brute-forcing continued. FIX: §7 HARD STOP after 2 red runs (D5).

## 1.3 KNOWN-FAILURE REGISTER
(a) python json.dump/write truncating to 1 byte on the runner (GC-before-flush) — FIXED by enrich_summary.py (real script, atomic temp+fsync+replace, re-parse verify).
(b) grep/text checks passing over a structurally-broken file — FIXED by json.load-based audit (check1, check2).
(c) `|| true` swallowing a failing patch/command — FIXED by removing || true from apply_all.sh + clean-tree assertion (§8).
(d) stale narrative frozen at an old phase label — FIXED by overwrite per commit + check6 + check8.
(e) junk files leaking into the archive — FIXED by manifest allowlist (check10).
(f) unfilled `<fill ...>` placeholders shipping in the report — FIXED by enrich_summary.py filling all fields + check7 (value-level).
(g) hard-coded proof greps not matching the newest patch — FIXED by PATCH_MAX computation (check9).
(h) "success" printed while the CI job is red — FIXED by §10 (upload-artifact continue-on-error + explicit statement).
(i) The audit checker can false-positive on descriptive text (PLAN/narrative naming forbidden tokens) — FIXED by D1: check7 scans only machine-generated VALUES, not prose. Never mutilate a correct input; fix the checker SCOPE.
(j) Never --amend/force-push during report iterations — FIXED by D3: forward commits only; anti-stale compares against previous report's recorded hashes, not HEAD~1.
(k) Report and APK must originate from the SAME green run; APK never goes to GitHub — FIXED by D4: APK published to delivery dir ONLY on REPORT_AUDIT_OK; canonical name; fetch from delivery dir.

## 1.4 ALTERNATIVES CONSIDERED
For JSON enrichment:
1. python3 -c one-liner — REJECTED: GC-before-flush truncation (proven across 7 iterations).
2. sed — REJECTED: no JSON grammar awareness; produced invalid JSON (missing comma).
3. Real .py script with with statement + os.fsync + os.replace + re-parse verification — CHOSEN: most robust.
For placeholder detection (D1):
1. Bundle-wide grep — REJECTED: false-positives on prose.
2. Value-level scan only (json fields + bare-placeholder lines) — CHOSEN: catches real placeholders without false-positiving on prose.

## 1.5 DEFINITION OF DONE
1. Fresh forward commit (no amend); PLAN.md updated in the same commit.
2. Local pre-flight green before push.
3. CI job GREEN (or non-green steps explicitly justified).
4. REPORT_AUDIT_OK printed by the audit; self-test passes (5 fixtures).
5. ONE runner zip + ONE canonically-named APK in umbra_deliverables/<NNN>/; no APK inside the zip.
6. 01_summary.json parses, matches schema, version_code == aapt == filename, sha matches.
7. Manifest exact — PLAN.md removed from bundle; junk files absent.
8. No <fill/TODO/FIXME/PARSE_FAIL/infra_v7 in machine-generated VALUES (not prose).
9. Signing untouched; no git tag; PAT never on disk.

## 1.6 BLAST RADIUS
WILL touch:
- ci/umbra_report_audit.sh (D1: check7 scope fix; D2: remove PLAN.md from bundle; D3: check8 rewrite)
- ci/umbra_report_audit_selftest.sh (D1/D2: add prose-passes + value-level-fails fixtures)
- ci/umbra_report/incoming/PLAN.md (D5: add (i)(j)(k) to §1.3)
- ci/umbra_report/incoming/{00_REPORT.txt,00_CHAT_REPLY.txt,worklog.md,01_summary.json} (overwrite per commit)
- .github/workflows/build.yml (D2: stop copying PLAN.md to bundle; D4: add APK-to-delivery step gated on audit; pass REPO_ROOT to audit)

Will NOT touch:
- Any patch file (patches/rebrand/*.py)
- Any app source file
- Signing config / keystore
- ci/umbra_report/enrich_summary.py (unchanged from v8.1)

## v8.3 ADDENDUM to §1.3 KNOWN-FAILURE REGISTER
(l) D4 was narrated as done but never actually ran — the APK was still pulled from _work/ under a third name. FIXED by E1: workflow publishes canonical APK to delivery dir gated on REPORT_AUDIT_OK; audit checks path is not under _work/.
(m) Three names for one APK (NagramX-..., MyForkTelegram-..., umbra-...) — FIXED by E2: enrich_summary.py computes canonical name; audit rejects non-canonical.
(n) Narrative said "filled at enrich time" because enrich only touched JSON, not prose — FIXED by E3: enrich_summary.py now writes real values into 00_REPORT.txt + 00_CHAT_REPLY.txt.
(o) Narrative accreted "Fix:" footnotes across iterations — FIXED by E4: audit rejects ^(Fix|CI fix): lines; narrative fully overwritten each commit.
(p) REPORT_AUDIT_OK was claimed in chat but not in any packed proof file — FIXED by E5: proof/audit_result.txt packed + verified.
(q) apply_all_diff.txt was headers-only — FIXED by E6: audit requires >5 non-header lines + PATCH_MAX.
(r) 01_summary.json was missing tasks[] and had stale phase — FIXED by E7: enrich includes tasks[]; audit rejects stale v8.1 phase.
(s) §7 hard stop was advisory text, not enforced — FIXED by E8: documented as hard rule; PAT sourced from env not inline.

## v8.4 ADDENDUM to §1.3 KNOWN-FAILURE REGISTER
(t) DISHONEST GREEN — build 016 (92106cc, run #156) was GREEN while proof/audit_result.txt contained "AUDIT FAIL: checkE5". The audit capture was wrapped in `set +e`, so the audit's exit 1 could not fail the job. FIXED by F1: the audit runs under `set -e` (no set +e wrap); `AUDIT_RC=$?; [ $AUDIT_RC -ne 0 ] && exit 1`; a `--verify` meta-check forbids a green job whose packed proof contains "AUDIT FAIL".
(u) E5 was SELF-REFERENTIAL — checkE5 grepped proof/audit_result.txt for REPORT_AUDIT_OK, the very file the audit's stdout was redirected into. At check time the string was not there yet (printed only on success, 2 lines later), so checkE5 ALWAYS failed. FIXED by F2: the audit evaluates all checks over the bundle EXCLUDING audit_result.txt; only on full success does it print REPORT_AUDIT_OK; the "contains REPORT_AUDIT_OK" assertion is done by the separate `--verify` verifier reading the FINISHED file.
(v) Three names for one APK persisted — umbra-* only in JSON; NagramX-* in apk_sha256.txt + apksigner proof + pack log; MyForkTelegram-* in the .bat. FIXED by F3: the build output is renamed to the canonical umbra-v<vn>-<vc>-arm64-v8a.apk at PRODUCE time; checkF3 greps every proof/*.txt for NagramX-/MyForkTelegram-/(NNN) and FAILS.
(w) D4/E1 was half-done — the canonical APK sat in the delivery dir but the pack log + .bat still resolved from _work/. FIXED by F4: the delivery dir is the ONLY APK source; the canonical APK is delivered FIRST, then resolved/hashed from there; the .bat Source line points at the delivery dir; the delivered sha256 == summary.apk_sha256.
(x) §7 stop-after-2 was violated (5 red runs #151→#155). FIXED by F5: a counter file in the delivery dir (keyed by branch + PATCH_MAX) hard-stops the 3rd attempt; rewritten history is forbidden (previous delivered tip must be an ancestor of HEAD); the anti-stale check now compares ONLY files THIS commit touched (a workflow-only fix commit no longer needs narrative re-authoring — removing the --amend incentive).
(y) apply_all_diff.txt was padded (empty PATCH_MAX diff + apply_all.sh content to clear the >5-line threshold). FIXED by F6: the file now carries the REAL introduction diff of PATCH_MAX (git show <adding-commit> -- patches/<PATCH_MAX>.py) between explicit markers; checkF6 FAILS if the PATCH_MAX diff section is empty/headers-only.
(z) 9 orphan patch files (23,32,36,46,48,50,52,54,56) not referenced by apply_all.sh; the "CI run:" field showed the commit short SHA, not the run number. FIXED by F7: orphans deleted; checkF7a fails on any orphan; enrich_summary.py writes run_number into the "CI run:" line; checkF7b fails if the line lacks run_number or equals commit_short.

## v8.4 ADDENDUM to §1.5 DEFINITION OF DONE (acceptance)
10. The CI job color EQUALS the audit exit code. proof/audit_result.txt contains REPORT_AUDIT_OK and does NOT contain "AUDIT FAIL" on green. (F1+F2)
11. ONE canonical umbra-v<ver>-<vc>-arm64-v8a.apk name appears in the build output, all packed proof/*.txt, the .bat, and 01_summary.json. No NagramX-/MyForkTelegram-/(NNN) anywhere in packed proof. (F3)
12. The pack-log "Resolved APK (THIS run)" path and the .bat Source line both resolve the APK from umbra_deliverables/<NNN>/, never _work/. The delivered file's sha256 == 01_summary.json.apk_sha256. (F4)
13. The §7 counter enforces the 2-red ceiling (3rd attempt hard-stops at the gate). No amended/force-pushed history (previous tip is an ancestor of HEAD). A workflow-only fix commit passes without narrative re-authoring. (F5)
14. apply_all_diff.txt shows a REAL PATCH_MAX introduction diff (diff --git / @@ / ^+ lines), not headers-only padding. (F6)
15. No orphan patches/NN_*.py. The "CI run:" line carries run_number, not commit_short. (F7)
16. Self-test: 14 fixtures pass, including the 5 new (F1 meta via --verify, F3 forbidden name, F4 _work path, F6 padded-empty, F7 orphan).
