#!/usr/bin/env python3
"""Check every skills/*/SKILL.md against the portable Agent Skills rules.

- frontmatter has name (== folder name, lowercase-hyphen, <= 64 chars) and
  description (<= 1024 chars)
- only portable keys, plus `hooks` on skills whose metadata says
  `harness: claude-code`
- body <= 500 lines
- every references/... and scripts/... path mentioned in the body exists
- in the body and method references (not references/adapters/), any
  mechanism/mode name from tools/concept_terms.txt appears only as an example
  in its paragraph, list item or table row ("e.g.", "for example", "such as", "example"), never as the
  answer, so skills stay valid when new mechanisms appear
- every references/adapters/*.md starts with the dated "Adapter:" notice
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


def load_terms():
    path = os.path.join(ROOT, "tools", "concept_terms.txt")
    out = []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(re.compile(line, re.I))
    return out


EXAMPLE_MARK = re.compile(r"\be\.g\.|\bfor example\b|\bsuch as\b|\bexamples?\b", re.I)


BLOCK_START = re.compile(r"^\s*(?:[-*|#>]|\d+\.)")


def blocks(text):
    """Split into paragraphs, list items and table rows."""
    cur = []
    for line in text.splitlines():
        if not line.strip() or BLOCK_START.match(line):
            if cur:
                yield "\n".join(cur)
            cur = [line] if line.strip() else []
        else:
            cur.append(line)
    if cur:
        yield "\n".join(cur)


def term_hits(text, terms):
    """Concept terms used outside an example context (per paragraph/item)."""
    hits = set()
    for block in blocks(text):
        if EXAMPLE_MARK.search(block):
            continue
        for t in terms:
            for m in t.finditer(block):
                hits.add(m.group(0).lower().strip())
    return sorted(hits)


def main():
    errors = []
    terms = load_terms()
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
        for ref in set(re.findall(r"\b((?:references|scripts)/[A-Za-z0-9_./-]+[A-Za-z0-9_-])", body)):
            if not os.path.exists(os.path.join(sdir, name, ref)):
                errors.append(f"{where}: mentions {ref}, which does not exist")
        hits = term_hits(body, terms)
        if hits:
            errors.append(f"{where}: names mechanisms outside an example context: {', '.join(hits)}")
        refdir = os.path.join(sdir, name, "references")
        for dirpath, _, files in os.walk(refdir):
            for fn in files:
                if not fn.endswith(".md"):
                    continue
                rp = os.path.join(dirpath, fn)
                rel = os.path.relpath(rp, ROOT)
                text = open(rp, encoding="utf-8").read()
                if os.sep + "adapters" + os.sep in rp:
                    if not re.search(r"\*\*Adapter: .*Written \d{4}-\d{2}", text):
                        errors.append(f"{rel}: adapter file lacks the dated 'Adapter:' notice")
                    continue
                hits = term_hits(text, terms)
                if hits:
                    errors.append(f"{rel}: names mechanisms outside an example context: {', '.join(hits)} (frame as an example or move to references/adapters/)")
    for e in errors:
        print(e)
    print(f"{'FAIL' if errors else 'OK'}: {count} skills, {len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
