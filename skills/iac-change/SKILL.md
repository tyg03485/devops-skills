---
name: iac-change
description: Make a Terraform or OpenTofu change the right way in a layered, multi-repo setup on GCP, AWS or Azure - find which repo and layer owns the resource, follow the standard (new) structure rather than the legacy one, apply the team's naming and IP plan, and stop at a reviewed plan. Use when the user asks to add, change, move or remove cloud infrastructure in Terraform (networks, subnets, Kubernetes clusters and node pools, private connectivity such as PSC or PrivateLink or Private Endpoint, buckets, IAM). Never applies. For reviewing an existing diff use iac-review.
license: Apache-2.0
metadata:
  version: "0.1.0"
---

# Make an infrastructure change

In a layered estate there are many edits that *work* (plan is clean, apply
succeeds) and few that are *right*: in the owning layer, in the standard
structure, using the shared modules and names, with nothing duplicated
across states. This skill is about the second kind.

You never run `apply`, `destroy`, `state rm/mv`, `import` against real state,
or anything that changes cloud resources. You stop at a plan and a summary.

## 0. Load the private conventions

Look for, in order:

1. `.agents/infra-conventions.md` in the current repo or the nearest parent;
2. `${DEVOPS_SKILLS_CONFIG:-~/.config/devops-skills}/infra-conventions.md`.

Read it fully. It holds the layer map, the standard-vs-legacy table, naming
patterns, the IP plan and the change process. If none exists, say so and
offer to run **infra-conventions-discover** first. You may continue without
it only for a throwaway or personal repo, and you must say every naming or
placement choice is unverified.

Rules from the conventions file beat general best practice. If the user's
request contradicts the file, point at the rule and ask.

## 1. Pin down the change

Restate it in one or two lines and classify it:

- **add** a resource, **modify** one, **move/rename** (refactor), **remove**;
- **single-layer** or **cross-layer** (for example a new subnet in the
  network layer that a cluster in the platform layer will use).

Ask only for what you cannot find: environment(s), region(s), sizing, the
consumer of the resource.

## 2. Find the owner before you write anything

1. Search every checked-out infra repo for the resource and its name:
   `rg -n '<name>|<resource type>' <repos>` and look at how similar resources
   are declared.
2. Use the layer map to decide which repo and directory should own it.
3. Check the standard-vs-legacy table for that area:
   - new resource -> standard location, always;
   - existing resource still in legacy -> edit it where it lives now, unless
     the user wants to move it as part of this change (then it is a
     refactor; see step 5);
   - area mid-migration -> confirm where the resource is managed **today**
     (`terraform state list` in both candidates, read-only). Declaring it in
     the new place while the old state still manages it makes two states
     fight over one object.
4. Read `references/layered-repos.md` if the change crosses layers.

Tell the user where the change goes and why, citing the conventions rule,
before writing code when the placement is not obvious.

## 3. Write the change

- Prefer the team's shared modules over raw resources; copy the call style
  of the newest neighbours in the standard location, not the oldest.
- Names: compose them with the naming helper or the pattern from the
  conventions file. Check cloud limits (length, global uniqueness).
- IP ranges: pick from the plan, then check mechanically from this skill's
  folder:
  `python3 scripts/cidr_check.py --allocated <allocation file> --within <supernet> --new <cidr>=<label>`
  plus `--scan <repo>` for every repo that declares ranges. Exit code 1 means
  conflict; "check by hand" lines need a human look.
- Labels/tags: every required key from the conventions file.
- Values that another layer owns (network self links, subnet IDs, cluster
  endpoints, KMS keys) come from that layer's outputs or a data lookup by
  name, never a pasted ID.
- Pin module and provider versions the way the repo already does.
- No secrets in `.tf` or `.tfvars`; reference the secret manager the repo
  uses.
- Cloud-specific traps: read the matching file before touching those
  resources: `references/gcp.md`, `references/aws.md`, `references/azure.md`.

## 4. Verify locally, read-only

Run what the repo's CI runs, in the directory you changed:

```bash
terraform fmt -check -diff      # report; fix by editing, not by `fmt` on unrelated files
terraform init -backend=false   # or the repo's init wrapper, if plan is not possible
terraform validate
terraform plan -out=tfplan      # only with read-only credentials and if the user allows it
terraform show -json tfplan > plan.json
python3 scripts/plan_risk.py plan.json
```

If plan needs credentials you don't have, stop after `validate` and say the
plan must run in CI or by the user. Never point plan at a state you were not
asked to touch.

Read the plan yourself, not just the risk summary: every `replace` must be
explained by the change you made; anything else is drift or a mistake.

## 5. Refactors and moves

- Within one state: `moved` blocks, not `terraform state mv`.
- Adopting an existing object: `import` blocks (Terraform 1.5+), planned
  first.
- Dropping from code without destroying: `removed` blocks with
  `lifecycle { destroy = false }` (Terraform 1.7+).
- Across states (legacy repo -> standard repo): `removed` in the old state
  and `import` in the new one, in two PRs with the order spelled out. Say
  which PR must apply first.

## 6. Hand off

Reply with:

1. **Where** the change lives and the conventions rule that put it there.
2. **What** changed (files) and the plan counts (create/update/replace/delete).
3. **Risks** from `plan_risk.py` and your own reading, plus anything you
   could not verify (no plan run, unknown consumer).
4. **Apply order** if more than one layer or PR is involved.

Then suggest running **iac-review** on the diff.

## Never

- Apply, destroy, import or move real state.
- Put a new resource in a legacy location because "that's where the others
  are" without the conventions file saying so.
- Use authoritative IAM resources (`*_iam_policy`, `*_iam_binding`,
  exclusive attachments) unless the layer owns that whole policy.
- Hardcode IDs that another layer exports.
