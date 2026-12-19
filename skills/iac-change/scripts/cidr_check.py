#!/usr/bin/env python3
"""Check IP ranges for overlaps and for fit inside an address plan.

Three ways to give it ranges (combine freely):
  --allocated FILE   lines of "<cidr> <label...>"; '#' starts a comment.
                     This is your existing allocation registry (keep it private).
                     Put "[parent]" in the label of a block that is meant to be
                     carved up (a VPC range, an environment supernet); every
                     other line is treated as a leaf allocation.
  --scan DIR         find CIDR-looking strings in *.tf / *.tfvars / *.hcl / *.yaml
                     under DIR and treat each as allocated, labelled file:line.
  --new CIDR[=label] ranges you want to add (repeatable).

  --within CIDR      (repeatable) every new range must sit inside one of these,
                     e.g. the supernet for an environment or region.

Examples:
  python3 cidr_check.py --scan ../network-repo --new 10.40.0.0/20=gke-pods
  python3 cidr_check.py --allocated ~/.config/devops-skills/ip-plan.txt \
      --within 10.40.0.0/14 --new 10.41.16.0/24
  python3 cidr_check.py --scan . --report      # list ranges defined in more than one file

Exit codes: 0 clean, 1 conflict found, 2 usage error.
Standard library only. Existing ranges are not checked against each other,
because nested ranges (a subnet inside its VPC range) are normal; --report
lists ranges that appear in more than one file instead.
"""
from __future__ import annotations

import argparse
import ipaddress
import os
import re
import sys
from typing import Iterable

CIDR_RE = re.compile(r"(?<![\d.])((?:\d{1,3}\.){3}\d{1,3}/\d{1,2})(?![\d.])")
SCAN_EXT = (".tf", ".tfvars", ".hcl", ".yaml", ".yml", ".json")
SKIP_DIRS = {".git", ".terraform", "node_modules", ".terragrunt-cache"}
# Ranges that are almost always "any" or documentation, not allocations.
IGNORE = {ipaddress.ip_network("0.0.0.0/0")}

Net = ipaddress.IPv4Network


def parse_net(s: str) -> Net | None:
    try:
        n = ipaddress.ip_network(s.strip(), strict=False)
    except ValueError:
        return None
    if not isinstance(n, ipaddress.IPv4Network) or n in IGNORE:
        return None
    return n


def load_allocated(path: str) -> list[tuple[Net, str]]:
    out = []
    with open(os.path.expanduser(path), encoding="utf-8") as fh:
        for i, line in enumerate(fh, 1):
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split(None, 1)
            n = parse_net(parts[0])
            if n is None:
                print(f"warning: {path}:{i}: not a CIDR: {parts[0]}", file=sys.stderr)
                continue
            out.append((n, parts[1] if len(parts) > 1 else f"{os.path.basename(path)}:{i}"))
    return out


def scan(root: str) -> list[tuple[Net, str]]:
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if not fn.endswith(SCAN_EXT):
                continue
            p = os.path.join(dirpath, fn)
            try:
                with open(p, encoding="utf-8", errors="ignore") as fh:
                    for i, line in enumerate(fh, 1):
                        for m in CIDR_RE.finditer(line):
                            n = parse_net(m.group(1))
                            if n is not None and n.prefixlen < 32:
                                out.append((n, f"scan:{os.path.relpath(p, root)}:{i}"))
            except OSError:
                continue
    return out


def overlaps(a: Net, b: Net) -> bool:
    return a.overlaps(b)


def relation(a: Net, b: Net) -> str:
    if a == b:
        return "identical"
    if a.subnet_of(b):
        return "inside"
    if b.subnet_of(a):
        return "contains"
    return "overlaps"


def check_new(new: list[tuple[Net, str]], allocated: list[tuple[Net, str]],
              within: list[Net]) -> tuple[list[str], list[str]]:
    """Return (conflicts, checks).

    conflicts: the new range is identical to, or contains, an existing range,
               or sits outside --within. Always wrong.
    A new range inside an existing one is:
      * fine if the enclosing range is a --within range or labelled [parent];
      * a conflict if it came from --allocated (a leaf allocation);
      * a check-by-hand item if it came from --scan (we can't tell).
    """
    conflicts: list[str] = []
    checks: list[str] = []
    for n, label in new:
        if not n.is_private and not n.subnet_of(ipaddress.ip_network("100.64.0.0/10")):
            checks.append(f"{n} ({label}): not RFC1918 / CGNAT space; confirm this is intended")
        if within and not any(n.subnet_of(w) for w in within):
            conflicts.append(f"{n} ({label}): outside every --within range ({', '.join(map(str, within))})")
        scanned_parents = []
        for m, mlabel in allocated:
            if not overlaps(n, m):
                continue
            rel = relation(n, m)
            if rel != "inside":
                conflicts.append(f"{n} ({label}) {rel} {m} ({mlabel})")
            elif "[parent]" in mlabel or m in within:
                continue
            elif mlabel.startswith("scan:"):
                scanned_parents.append((m, mlabel))
            else:
                conflicts.append(f"{n} ({label}) is inside leaf allocation {m} ({mlabel})")
        if scanned_parents:
            m, mlabel = max(scanned_parents, key=lambda x: x[0].prefixlen)
            others = len(scanned_parents) - 1
            checks.append(f"{n} ({label}) is inside {m} ({mlabel})"
                          + (f" and {others} other enclosing range(s)" if others else "")
                          + ": fine only if that is a parent block, not a leaf subnet")
    for i, (a, la) in enumerate(new):
        for b, lb in new[i + 1:]:
            if overlaps(a, b):
                conflicts.append(f"{a} ({la}) {relation(a, b)} {b} ({lb}) [both new]")
    return conflicts, checks


def report_existing(allocated: Iterable[tuple[Net, str]]) -> list[str]:
    # Two CIDR blocks can't partially overlap: they are either disjoint or one
    # contains the other. Nesting is normal (subnet inside its VPC range), so
    # the useful signal is the SAME range appearing in different files, which
    # is either a reference (fine) or an accidental reuse (not fine).
    by_net: dict[Net, set[str]] = {}
    for n, label in allocated:
        src = label.rsplit(":", 1)[0].removeprefix("scan:") if label.startswith("scan:") else label
        by_net.setdefault(n, set()).add(src)
    out = []
    for n in sorted(by_net, key=lambda x: (int(x.network_address), x.prefixlen)):
        if len(by_net[n]) > 1:
            out.append(f"{n} appears in {len(by_net[n])} files: {', '.join(sorted(by_net[n]))}")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--allocated", action="append", default=[])
    ap.add_argument("--scan", action="append", default=[])
    ap.add_argument("--new", action="append", default=[])
    ap.add_argument("--within", action="append", default=[])
    ap.add_argument("--report", action="store_true", help="also list ranges that appear in more than one file")
    args = ap.parse_args(argv)

    allocated: list[tuple[Net, str]] = []
    for f in args.allocated:
        allocated += load_allocated(f)
    for d in args.scan:
        allocated += scan(d)

    new: list[tuple[Net, str]] = []
    for s in args.new:
        cidr, _, label = s.partition("=")
        n = parse_net(cidr)
        if n is None:
            print(f"error: --new {s}: not an IPv4 CIDR", file=sys.stderr)
            return 2
        if str(n) != cidr.strip():
            print(f"note: {cidr} normalised to {n} (host bits were set)", file=sys.stderr)
        new.append((n, label or "new"))

    within = []
    for s in args.within:
        n = parse_net(s)
        if n is None:
            print(f"error: --within {s}: not an IPv4 CIDR", file=sys.stderr)
            return 2
        within.append(n)

    if not new and not args.report:
        print("nothing to check: pass --new and/or --report", file=sys.stderr)
        return 2

    print(f"existing ranges loaded: {len(allocated)}")
    rc = 0
    if new:
        conflicts, checks = check_new(new, allocated, within)
        if conflicts:
            rc = 1
            print("CONFLICTS:")
            for p in conflicts:
                print(f"  - {p}")
        if checks:
            print("CHECK BY HAND:")
            for p in checks:
                print(f"  - {p}")
        if not conflicts:
            print("OK: no new range equals or contains a loaded range"
                  + (" and all fit --within" if within else ""))
            for n, label in new:
                print(f"  - {n} ({label}): {n.num_addresses} addresses")
    if args.report:
        partial = report_existing(allocated)
        print(f"ranges defined in more than one file (reference or reuse?): {len(partial)}")
        for p in partial:
            print(f"  - {p}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
