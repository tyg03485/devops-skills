#!/usr/bin/env python3
"""Check every skills/*/SKILL.md against the portable Agent Skills rules.

- frontmatter has name (== folder name, lowercase-hyphen, <= 64 chars) and
  description (<= 1024 chars)
- only portable keys, plus `hooks` on skills whose metadata says
  `harness: claude-code`
- body <= 500 lines
- every references/... and scripts/... path mentioned in the body exists
Standard library only (simple frontmatter parser, no YAML dependency).
"""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PORTABLE = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def parse(path):
    text = open(path, encoding="utf-8").read()
    if not text.startswith("---\n"):
        return None, None, "missing frontmatter"
    end = text.index("\n---\n", 4)
    fm_text, body = text[4:end], text[end + 5:]
    fm = {}
    key = None
    for line in fm_text.splitlines():
        m = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if m:
            key = m.group(1)
            fm[key] = m.group(2).strip().strip('"').strip("'")
        elif key and line.startswith(" "):
            fm[key] += "\n" + line
    return fm, body, None


def main():
    errors = []
    sdir = os.path.join(ROOT, "skills")
    count = 0
    for name in sorted(os.listdir(sdir)):
        path = os.path.join(sdir, name, "SKILL.md")
        if not os.path.isfile(path):
            continue
        count += 1
        fm, body, err = parse(path)
        where = f"skills/{name}/SKILL.md"
        if err:
            errors.append(f"{where}: {err}")
            continue
        if fm.get("name") != name:
            errors.append(f"{where}: name '{fm.get('name')}' != folder '{name}'")
        if not NAME_RE.match(name) or len(name) > 64:
            errors.append(f"{where}: bad skill name")
        desc = fm.get("description", "")
        if not desc:
            errors.append(f"{where}: missing description")
        elif len(desc) > 1024:
            errors.append(f"{where}: description {len(desc)} chars > 1024")
        claude_only = "harness: claude-code" in fm.get("metadata", "")
        for k in fm:
            if k not in PORTABLE and not (k == "hooks" and claude_only):
                errors.append(f"{where}: non-portable frontmatter key '{k}'")
        n = body.count("\n")
        if n > 500:
            errors.append(f"{where}: body {n} lines > 500")
        for ref in set(re.findall(r"\b((?:references|scripts)/[A-Za-z0-9_.-]+)", body)):
            if not os.path.exists(os.path.join(sdir, name, ref)):
                errors.append(f"{where}: mentions {ref}, which does not exist")
    for e in errors:
        print(e)
    print(f"{'FAIL' if errors else 'OK'}: {count} skills, {len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
