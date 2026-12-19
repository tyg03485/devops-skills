#!/usr/bin/env python3
"""Copy helper scripts from tools/ (and shared adapter notes) into the skills
that bundle them, so every skill folder is self-contained.

  python3 tools/sync_scripts.py           # copy
  python3 tools/sync_scripts.py --check   # exit 1 if any copy differs
"""
import filecmp
import os
import shutil
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SYNC = {
    "cidr_check.py": ["infra-conventions-discover", "iac-change", "iac-review"],
    "plan_risk.py": ["iac-change", "iac-review"],
    "readonly_guard.py": ["readonly-guard"],
    "cost_breakdown.py": ["llm-cost-review"],
}


# Shared reference folders: source skill -> skills that carry a copy.
SHARED_DIRS = {
    os.path.join("iac-change", "references", "adapters"): ["iac-review"],
}


def main():
    check = "--check" in sys.argv[1:]
    stale = []
    for src_rel, skills in SHARED_DIRS.items():
        src_dir = os.path.join(ROOT, "skills", src_rel)
        for fn in sorted(os.listdir(src_dir)):
            src = os.path.join(src_dir, fn)
            for skill in skills:
                dst = os.path.join(ROOT, "skills", skill, "references", "adapters", fn)
                if check:
                    if not os.path.exists(dst) or not filecmp.cmp(src, dst, shallow=False):
                        stale.append(dst)
                    continue
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
    for script, skills in SYNC.items():
        src = os.path.join(ROOT, "tools", script)
        for skill in skills:
            dst = os.path.join(ROOT, "skills", skill, "scripts", script)
            if check:
                if not os.path.exists(dst) or not filecmp.cmp(src, dst, shallow=False):
                    stale.append(dst)
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(src, dst)
            os.chmod(dst, 0o755)
    if check and stale:
        for s in stale:
            print(f"out of sync: {os.path.relpath(s, ROOT)} (run make sync)")
        return 1
    print("scripts in sync" if check else "synced")
    return 0


if __name__ == "__main__":
    sys.exit(main())
