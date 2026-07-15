#!/usr/bin/env python3
"""
enrich_summary.py — Enrich 01_summary.json with real build facts.

Reads ci/umbra_report/incoming/01_summary.json as the schema template,
fills canonical fields from CLI args, writes atomically (temp+fsync+replace),
then RE-OPENS and json.load()s the result to verify it's valid JSON.

Usage: python3 enrich_summary.py <dest> <commit_full> <commit_short> <ci_run_id> <ci_run_url> <run_number> <version_code> <version_name> <apk_sha256> <apk_filename> <patch_max_num> <patch_max_name> <phase>

Exits 0 on success, 1 on any failure (including JSON parse error after write).
"""
import json, os, sys, tempfile

def main():
    if len(sys.argv) < 14:
        print("ERROR: enrich_summary.py requires 13 args", file=sys.stderr)
        sys.exit(1)

    dest = sys.argv[1]
    commit_full = sys.argv[2]
    commit_short = sys.argv[3]
    ci_run_id = sys.argv[4]
    ci_run_url = sys.argv[5]
    run_number = sys.argv[6]
    version_code = sys.argv[7]
    version_name = sys.argv[8]
    apk_sha256 = sys.argv[9]
    apk_filename = sys.argv[10]
    patch_max_num = int(sys.argv[11])
    patch_max_name = sys.argv[12]
    phase = sys.argv[13]

    # Read the template
    with open(dest, 'r', encoding='utf-8') as f:
        d = json.load(f)

    # Overwrite with canonical schema — NO debug keys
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
        }
    }

    # Atomic write: temp file in same dir, fsync, os.replace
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

    # RE-OPEN and verify the written file parses
    with open(dest, 'r', encoding='utf-8') as f:
        d2 = json.load(f)

    # Verify required fields are non-empty
    required = ["patch_number", "patch_name", "phase", "commit", "commit_short",
                "branch", "ci_run_id", "ci_run_url", "run_number", "version_code",
                "version_name", "package", "apk_sha256", "apk_filename"]
    for k in required:
        if k not in d2 or not d2[k]:
            print(f"ERROR: enrich_summary.py verification failed — field '{k}' is missing or empty", file=sys.stderr)
            sys.exit(1)

    # Verify no debug keys
    for k in d2:
        if k.startswith("ci_fix"):
            print(f"ERROR: enrich_summary.py verification failed — debug key '{k}' present", file=sys.stderr)
            sys.exit(1)

    print(f"enrich_summary.py: OK — 01_summary.json enriched and verified (version_code={version_code}, patch={patch_max_name})")

if __name__ == '__main__':
    main()
