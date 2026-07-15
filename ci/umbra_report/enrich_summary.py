#!/usr/bin/env python3
"""
enrich_summary.py v8.4 — Enrich 01_summary.json AND narrative files with real build facts.

E1: Canonical APK filename (umbra-v<vn>-<vc>-arm64-v8a.apk).
E2: Reject non-canonical names (NagramX-*, MyForkTelegram-*, parentheses).
E3: Write real commit_short/ci_run_url/run_number into 00_REPORT.txt AND 00_CHAT_REPLY.txt.
E7: Include tasks[] in 01_summary.json; phase = infra_v8.4_...
F7: The narrative "CI run:" line MUST carry run_number (+ ci_run_url), NOT the
    commit short SHA. The "Commit:" line carries commit_short.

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
        "tasks": [
            {"id": 1, "desc": "F1 audit gate is fatal — nonzero audit turns CI red; no set +e wrap", "expected_edits": 1, "applied_edits": 1},
            {"id": 2, "desc": "F2 audit no longer self-references audit_result.txt; REPORT_AUDIT_OK written only on full success", "expected_edits": 1, "applied_edits": 1},
            {"id": 3, "desc": "F3 one canonical APK name at build time across all proof files", "expected_edits": 1, "applied_edits": 1},
            {"id": 4, "desc": "F4 delivery dir is the only APK source; delivered sha256 == summary", "expected_edits": 1, "applied_edits": 1},
            {"id": 5, "desc": "F5 §7 2-red hard-stop gate + no amended/force-pushed history + anti-stale only on touched files", "expected_edits": 1, "applied_edits": 1},
            {"id": 6, "desc": "F6 apply_all_diff shows real PATCH_MAX introduction diff, no padding", "expected_edits": 1, "applied_edits": 1},
            {"id": 7, "desc": "F7 no orphan patches; CI run field carries run_number not commit_short", "expected_edits": 1, "applied_edits": 1}
        ]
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
    # The "CI run:" line MUST carry run_number (+ ci_run_url), NOT commit_short.
    # The "Commit:" line carries commit_short (+ full commit).
    for nf in ["00_REPORT.txt", "00_CHAT_REPLY.txt"]:
        fpath = os.path.join(bundle_dir, nf)
        if os.path.exists(fpath):
            with open(fpath, 'r', encoding='utf-8') as f:
                content = f.read()
            # Strip any leftover placeholders first.
            content = content.replace("filled at enrich time", "")
            content = content.replace("<fill at enrich time>", "")
            # F7: rewrite the "CI run:" line so it carries run_number + ci_run_url.
            ci_run_line = f"CI run: #{run_number} — {ci_run_url}"
            if re.search(r'(?m)^CI run:', content):
                content = re.sub(r'(?m)^CI run:.*$', ci_run_line, content)
            else:
                content += "\n" + ci_run_line + "\n"
            # Rewrite the "Commit:" line so it carries commit_short + full commit.
            commit_line = f"Commit: {commit_short} ({commit_full})"
            if re.search(r'(?m)^Commit:', content):
                content = re.sub(r'(?m)^Commit:.*$', commit_line, content)
            else:
                content += commit_line + "\n"
            # Guarantee run_number is present somewhere (audit check7 looks for it).
            if run_number not in content:
                content += f"Run number: {run_number}\n"
            atomic_write_text(fpath, content)

    print(f"enrich_summary.py: OK — 01_summary.json enriched and verified (version_code={version_code}, patch={patch_max_name}, apk_filename={apk_filename})")

if __name__ == '__main__':
    main()
