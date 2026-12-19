#!/usr/bin/env python3
"""Summarise the risky parts of a Terraform/OpenTofu plan.

Reads the JSON form of a saved plan and prints a Markdown report of:
  * deletes and replaces (with the attributes that force the replace)
  * authoritative IAM resources being created or changed
  * changes to resource types that usually carry a large blast radius
  * imports, moves (address changes) and forgets, so refactors can be checked
    against "moves/imports only, zero destroys"
  * drift detected since the last apply, kept apart from the diff
  * no-op / read-only plans, so "nothing to do" is explicit

Usage:
  terraform plan -out=tfplan && terraform show -json tfplan > plan.json
  python3 plan_risk.py plan.json            # Markdown report
  python3 plan_risk.py plan.json --json     # machine-readable
  python3 plan_risk.py plan.json --fail-on high   # exit 1 if any high finding

Standard library only. Works on plans from any provider; the provider-specific
lists below are heuristics, not a complete catalogue.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Any

# Resources that REPLACE the whole IAM policy or membership of a scope.
# Creating or changing one of these can silently remove grants that were
# made elsewhere (another layer, the console, another team).
AUTHORITATIVE_IAM = [
    re.compile(r"^google_.*_iam_policy$"),
    re.compile(r"^google_.*_iam_binding$"),
    re.compile(r"^google_.*_iam_audit_config$"),
    re.compile(r"^aws_iam_policy_attachment$"),
    re.compile(r"^aws_iam_.*_exclusive$"),
    re.compile(r"^azuread_group$"),  # 'members' on the group is authoritative
]

# Types where a delete/replace usually means an outage or data loss.
HIGH_BLAST_RADIUS = [
    # networks and connectivity
    r"_network$", r"_subnetwork$", r"^aws_vpc$", r"^aws_subnet$",
    r"^azurerm_virtual_network$", r"^azurerm_subnet$",
    r"_router$", r"_nat$", r"_vpn_", r"_interconnect", r"peering",
    r"service_attachment", r"forwarding_rule", r"vpc_endpoint",
    r"private_endpoint", r"private_link", r"_dns_", r"route53",
    # clusters and node pools
    r"container_cluster$", r"container_node_pool$", r"^aws_eks_",
    r"^azurerm_kubernetes_cluster",
    # data
    r"storage_bucket$", r"^aws_s3_bucket$", r"storage_account$",
    r"sql_database", r"^aws_db_", r"^aws_rds_", r"postgresql", r"mysql",
    r"redis", r"memorystore", r"elasticache", r"bigquery_dataset", r"spanner",
    r"dynamodb_table", r"cosmosdb", r"filestore", r"_disk$", r"ebs_volume",
    # keys and identity
    r"kms_", r"key_vault", r"service_account$", r"^aws_iam_role$",
    r"workload_identity", r"user_assigned_identity",
]
HIGH_BLAST_RADIUS_RE = [re.compile(p) for p in HIGH_BLAST_RADIUS]

SEVERITY_ORDER = {"high": 3, "medium": 2, "low": 1, "info": 0}


def _matches(patterns: list[re.Pattern[str]], rtype: str) -> bool:
    return any(p.search(rtype) for p in patterns)


def _replace_paths(change: dict[str, Any]) -> list[str]:
    paths = change.get("replace_paths") or []
    out = []
    for p in paths:
        out.append(".".join(str(x) for x in p))
    return out


def analyse(plan: dict[str, Any]) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    counts = {"create": 0, "update": 0, "delete": 0, "replace": 0, "no-op": 0, "read": 0,
              "import": 0, "move": 0, "forget": 0}
    refactors: list[dict[str, Any]] = []

    for rc in plan.get("resource_changes", []) or []:
        change = rc.get("change", {})
        actions = change.get("actions", [])
        addr = rc.get("address", "?")
        reason = rc.get("action_reason")
        if change.get("importing") is not None:
            counts["import"] += 1
            refactors.append({"kind": "import", "address": addr,
                              "detail": f"id {change['importing'].get('id', '?')}; then {'/'.join(actions)}"})
        if rc.get("previous_address"):
            counts["move"] += 1
            refactors.append({"kind": "move", "address": addr,
                              "detail": f"from {rc['previous_address']}; then {'/'.join(actions)}"})
        if "forget" in actions:  # newer Terraform/OpenTofu versions; verify for yours
            counts["forget"] += 1
            refactors.append({"kind": "forget", "address": addr, "detail": "removed from state, object kept"})
            continue
        rtype = rc.get("type", "")
        mode = rc.get("mode", "managed")
        if mode == "data":
            counts["read"] += 1
            continue

        if actions == ["no-op"]:
            counts["no-op"] += 1
            continue
        if "delete" in actions and "create" in actions:
            kind = "replace"
        elif actions == ["delete"]:
            kind = "delete"
        elif actions == ["create"]:
            kind = "create"
        elif actions == ["update"]:
            kind = "update"
        elif actions == ["read"]:
            counts["read"] += 1
            continue
        else:
            kind = "/".join(actions)
        counts[kind] = counts.get(kind, 0) + 1

        big = _matches(HIGH_BLAST_RADIUS_RE, rtype)
        authoritative = _matches(AUTHORITATIVE_IAM, rtype)

        if kind in ("delete", "replace"):
            sev = "high" if big else "medium"
            detail = ""
            if kind == "replace":
                rp = _replace_paths(rc.get("change", {}))
                order = "create-before-destroy" if actions[0] == "create" else "destroy-before-create"
                detail = f"{order}; forced by: {', '.join(rp) if rp else 'unknown (check plan)'}"
            if reason:
                detail = (detail + "; " if detail else "") + f"reason: {reason}"
            findings.append({
                "severity": sev, "kind": kind, "address": addr, "type": rtype,
                "why": ("high blast-radius type; " if big else "") + (detail or "resource removed"),
            })
        if authoritative and kind in ("create", "update", "replace"):
            findings.append({
                "severity": "high", "kind": "authoritative-iam", "address": addr, "type": rtype,
                "why": "authoritative IAM resource: replaces grants managed elsewhere; prefer additive member/attachment resources unless this layer truly owns the whole policy",
            })
        if kind == "update" and big:
            findings.append({
                "severity": "low", "kind": "update", "address": addr, "type": rtype,
                "why": "in-place update to a high blast-radius type; read the attribute diff",
            })

    # Changes made outside the IaC tool since the last apply. Applying this plan
    # may silently revert them, so they are reported apart from the diff.
    for rc in plan.get("resource_drift", []) or []:
        findings.append({
            "severity": "info", "kind": "drift", "address": rc.get("address", "?"),
            "type": rc.get("type", ""), "why": "changed outside the IaC tool since the last apply; applying this plan may revert it",
        })

    findings.sort(key=lambda f: -SEVERITY_ORDER.get(f["severity"], 0))
    return {"counts": counts, "findings": findings, "refactors": refactors,
            "terraform_version": plan.get("terraform_version", "?")}


def to_markdown(result: dict[str, Any]) -> str:
    c = result["counts"]
    lines = [
        "## Plan risk summary",
        "",
        f"create {c.get('create', 0)}, update {c.get('update', 0)}, replace {c.get('replace', 0)}, "
        f"delete {c.get('delete', 0)}, unchanged {c.get('no-op', 0)}, data reads {c.get('read', 0)}; "
        f"import {c.get('import', 0)}, move {c.get('move', 0)}, forget {c.get('forget', 0)} "
        f"(tool version {result['terraform_version']})",
        "",
    ]
    if result.get("refactors"):
        lines += ["### Refactors", "", "| Kind | Address | Detail |", "|---|---|---|"]
        for r in result["refactors"]:
            lines.append(f"| {r['kind']} | `{r['address']}` | {r['detail']} |")
        destroys = c.get("delete", 0) + c.get("replace", 0)
        lines += ["", "Refactor check: " + ("PASS, zero deletes/replaces" if destroys == 0
                  else f"{destroys} delete/replace actions alongside refactors; explain each"), ""]
    if not result["findings"]:
        lines.append("No risky changes detected by the heuristics. Still read the attribute diff.")
        return "\n".join(lines)
    lines += ["### Findings", "", "| Severity | Kind | Address | Why |", "|---|---|---|---|"]
    for f in result["findings"]:
        why = f["why"].replace("|", "\\|")
        lines.append(f"| {f['severity']} | {f['kind']} | `{f['address']}` | {why} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan_json", help="output of `terraform show -json <planfile>` ('-' for stdin)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of Markdown")
    ap.add_argument("--fail-on", choices=["high", "medium", "low"], help="exit 1 if a finding at or above this severity exists")
    args = ap.parse_args(argv)

    raw = sys.stdin.read() if args.plan_json == "-" else open(args.plan_json, encoding="utf-8").read()
    try:
        plan = json.loads(raw)
    except json.JSONDecodeError as e:
        print(f"not JSON: {e}. Did you pass the binary plan file instead of `terraform show -json` output?", file=sys.stderr)
        return 2
    result = analyse(plan)
    print(json.dumps(result, indent=2) if args.json else to_markdown(result))

    if args.fail_on:
        threshold = SEVERITY_ORDER[args.fail_on]
        if any(SEVERITY_ORDER[f["severity"]] >= threshold for f in result["findings"]):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
