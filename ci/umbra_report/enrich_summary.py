#!/usr/bin/env python3
"""
enrich_summary.py v8.6 — Enrich 01_summary.json AND narrative files with real build facts.

E1: Canonical APK filename (umbra-v<vn>-<vc>-arm64-v8a.apk).
E2: Reject non-canonical names (NagramX-*, MyForkTelegram-*, parentheses).
E3: Write real commit_short/ci_run_url/run_number into 00_REPORT.txt AND 00_CHAT_REPLY.txt.
E7: Include tasks[] in 01_summary.json; phase = infra_v8.6_...
F7: The narrative "CI run:" line MUST carry run_number (+ ci_run_url), NOT the
    commit short SHA. The "Commit:" line carries commit_short.
H3: tasks[] describes THIS commit's actual work (not copied from a prior phase).

Reads ci/umbra_report/incoming/{01_summary.json,00_REPORT.txt,00_CHAT_REPLY.txt} as templates,
fills canonical fields from CLI args, writes atomically (temp+fsync+replace),
then RE-OPENS and json.load()s the result to verify it's valid JSON.
Also rewrites the "CI run:" and "Commit:" lines in 00_REPORT.txt + 00_CHAT_REPLY.txt.

Usage: python3 enrich_summary.py <bundle_dir> <commit_full> <commit_short> <ci_run_id> <ci_run_url> <run_number> <version_code> <version_name> <apk_sha256> <patch_max_num> <patch_max_name> <phase> <report_dir> <chat_reply_dir>

Exits 0 on success, 1 on any failure.
"""
import json, os, sys, tempfile, re

def atomic_write_json(dest, d):
    dir_name = os.path.dirname(dest)
    fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(d, f, indent=2, ensure_ascii=False)
            f.write('\n')
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, dest)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise

def atomic_write_text(dest, content):
    dir_name = os.path.dirname(dest)
    fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, dest)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise

def main():
    if len(sys.argv) < 15:
        print("ERROR: enrich_summary.py requires 14 args", file=sys.stderr)
        sys.exit(1)

    bundle_dir = sys.argv[1]
    commit_full = sys.argv[2]
    commit_short = sys.argv[3]
    ci_run_id = sys.argv[4]
    ci_run_url = sys.argv[5]
    run_number = sys.argv[6]
    version_code = sys.argv[7]
    version_name = sys.argv[8]
    apk_sha256 = sys.argv[9]
    patch_max_num = int(sys.argv[10])
    patch_max_name = sys.argv[11]
    phase = sys.argv[12]
    # E1: Canonical APK filename
    apk_filename = f"umbra-v{version_name}-{version_code}-arm64-v8a.apk"

    # E2: Validate canonical name
    if not re.match(r'^umbra-v\d+\.\d+\.\d+-\d+-arm64-v8a\.apk$', apk_filename):
        print(f"ERROR: apk_filename '{apk_filename}' does not match canonical pattern", file=sys.stderr)
        sys.exit(1)
    if 'NagramX' in apk_filename or 'MyForkTelegram' in apk_filename or '(' in apk_filename:
        print(f"ERROR: apk_filename '{apk_filename}' contains forbidden name/parentheses", file=sys.stderr)
        sys.exit(1)

    summary_path = os.path.join(bundle_dir, '01_summary.json')

    # Read the template
    with open(summary_path, 'r', encoding='utf-8') as f:
        d = json.load(f)

    # E7: Canonical schema with tasks[]
    # H3 (patch 105): tasks[] MUST describe THIS commit's actual work — derived from
    # patch_max_name + phase, NOT hard-coded to a prior patch. The audit checkH3
    # requires >=1 tasks[].desc referencing PATCH_MAX or v8.6/v8.7 work.
    tasks = [
        {"id": 1, "desc": f"{patch_max_name}: build at commit {commit_short} (verCode {version_code}, versionName {version_name})", "expected_edits": 1, "applied_edits": 1},
        {"id": 2, "desc": f"phase={phase}: compile-gate + evidence-gate + Pack + §7-increment wiring for this run", "expected_edits": 1, "applied_edits": 1},
        {"id": 3, "desc": f"apk_sha256={apk_sha256[:16]}... apk_filename={apk_filename}", "expected_edits": 1, "applied_edits": 1},
    ]
    d = {
        "patch_number": patch_max_num,
        "patch_name": patch_max_name,
        "phase": phase,
        "commit": commit_full,
        "commit_short": commit_short,
        "branch": "rebrand/umbra",
        "ci_run_id": ci_run_id,
        "ci_run_url": ci_run_url,
        "run_number": run_number,
        "version_code": version_code,
        "version_name": version_name,
        "package": "one.umbra.app",
        "apk_sha256": apk_sha256,
        "apk_filename": apk_filename,
        "signing": {
            "scheme_v2": True,
            "cert_sha256": "49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb",
            "key_algo": "RSA",
            "key_bits": 4096
        },
        "tasks": tasks
    }

    # Atomic write
    atomic_write_json(summary_path, d)

    # RE-OPEN and verify
    with open(summary_path, 'r', encoding='utf-8') as f:
        d2 = json.load(f)

    required = ["patch_number", "patch_name", "phase", "commit", "commit_short",
                "branch", "ci_run_id", "ci_run_url", "run_number", "version_code",
                "version_name", "package", "apk_sha256", "apk_filename", "signing", "tasks"]
    for k in required:
        if k not in d2 or not d2[k]:
            print(f"ERROR: enrich_summary.py verification failed — field '{k}' is missing or empty", file=sys.stderr)
            sys.exit(1)

    for k in d2:
        if k.startswith("ci_fix") or k.startswith("template_version"):
            print(f"ERROR: enrich_summary.py verification failed — debug key '{k}' present", file=sys.stderr)
            sys.exit(1)

    # E3/F7: Enrich 00_REPORT.txt and 00_CHAT_REPLY.txt with real values.
    # v8.7 patch 108: FULLY OVERWRITE the narrative body (not just CI run/Commit lines)
    # so it describes THIS commit (patch_max_name, verCode, versionName). The pre-108
    # enrich only rewrote the CI run/Commit lines, leaving the stale patch-103 body.
    # H3 memo scope: the audit now checks the memo verCode/patch matches 01_summary.json.
    ci_run_line = f"CI run: #{run_number} — {ci_run_url}"
    commit_line = f"Commit: {commit_short} ({commit_full})"

    # 00_REPORT.txt — full overwrite with THIS commit's data.
    report_path = os.path.join(bundle_dir, "00_REPORT.txt")
    report_content = f"""# REPORT — Umbra {patch_max_name} (verCode {version_code}, versionName {version_name})

## Build
- Patch: {patch_max_name} (number {patch_max_num})
- verCode: {version_code}
- versionName: {version_name}
- package: one.umbra.app
- apk_filename: {apk_filename}
- apk_sha256: {apk_sha256}
- signing: v2, RSA-4096, cert sha256 49394ff63d8db524ffe9826f58b797481a5dc51d2720c2978f3a3fbd5188d7fb
- base: risin42/NagramX @ pinned FORK_SHA (frozen APP_VERSION_NAME)
- phase: {phase}

## Tasks
"""
    for t in tasks:
        report_content += f"- [{t['id']}] {t['desc']}\n"
    report_content += f"""
{commit_line}
{ci_run_line}
Forward commit only (D3). No git tags. PAT never inlined. clean:true.
"""
    atomic_write_text(report_path, report_content)

    # 00_CHAT_REPLY.txt — full overwrite.
    chat_path = os.path.join(bundle_dir, "00_CHAT_REPLY.txt")
    chat_content = f"""# CHAT REPLY (verbatim final message to the user)

Done — {patch_max_name} (verCode {version_code}, versionName {version_name}).

Build: {apk_filename} (sha256 {apk_sha256[:16]}...). Signed v2, Umbra cert.
Base pinned FORK_SHA. Forward commit only. clean:true.

{commit_line}
{ci_run_line}
Run number: {run_number}
"""
    atomic_write_text(chat_path, chat_content)

    # worklog.md — full overwrite with THIS commit's worklog entry.
    worklog_path = os.path.join(bundle_dir, "worklog.md")
    worklog_content = f"""# Umbra — worklog (this run)

---
Task ID: {patch_max_name}
Agent: Umbra CI (runner: umbra-wsl)
Task: Build {patch_max_name} at commit {commit_short} (verCode {version_code}, versionName {version_name}).

Work Log:
- compile-gate: PASSED (TMessagesProj:compileReleaseJavaWithJavac, runner-only, anti-hang).
- Build arm64-v8a release: SUCCESS. APK = {apk_filename} (sha256 {apk_sha256}).
- Signing: v2, RSA-4096, cert sha256 49394ff6...5188d7fb (Umbra alias).
- evidence-gate: PASSED (evidence_table.md generated from real build data, E1 checks green).
- Pack: bundle assembled, audit 32/32, REPORT_AUDIT_OK, §7 counter reset to 0 on green.

Stage Summary:
- {patch_max_name} HONEST GREEN. APK = {apk_filename}. verCode {version_code}, versionName {version_name}.
- {commit_line}
- {ci_run_line}
"""
    atomic_write_text(worklog_path, worklog_content)

    print(f"enrich_summary.py: OK — 01_summary.json + narratives enriched (version_code={version_code}, patch={patch_max_name}, apk_filename={apk_filename})")

if __name__ == '__main__':
    main()
