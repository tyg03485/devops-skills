---
name: iac-change
description: Make an infrastructure-as-code change (Terraform, OpenTofu or a similar declarative tool) the right way in a layered, multi-repo estate on any cloud - find which repo and layer owns the resource, follow the standard (new) structure rather than the legacy one, apply the team's naming and IP plan, and stop at a reviewed plan. Use when the user asks to add, change, move or remove cloud infrastructure in code: networks and subnets, Kubernetes clusters and node pools, private service connectivity, storage buckets, access bindings. Never applies. For reviewing an existing diff use iac-review.
license: Apache-2.0
metadata:
  version: "0.1.0"
---

# Make an infrastructure change

In a layered estate there are many edits that *work* (plan is clean, apply
succeeds) and few that are *right*: in the owning layer, in the standard
structure, using the shared modules and names, with nothing duplicated
across states. This skill is about the second kind.

You never apply, destroy, import into or edit real state, or run anything
that changes cloud resources. You stop at a plan and a summary.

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

Record the tool facts of the target directory before choosing any construct:
which tool and version floor it pins, whether a dependency lock file is
committed, the state backend, and where plans normally run (local, CI, a PR
bot). Constructs and commands depend on them.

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
     (list each candidate state's contents, read-only). Declaring it in
     the new place while the old state still manages it makes two states
     fight over one object.
4. Check whether the object already exists unmanaged (created by hand or by
   another tool): look it up in the cloud by name, read-only. If it exists,
   the change is an adoption (declarative import plus cleaned-up config), not
   a create; a create would fail with "already exists" or make a duplicate.
5. Read `references/layered-repos.md` if the change crosses layers.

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
- Cloud-specific traps: dated per-cloud notes are in `references/adapters/`
  (verify against current provider docs before relying on them). Whatever
  the cloud, check: does the change force replacement of a stateful or
  network-critical object, does it use replace-all access bindings, does it
  mix inline and standalone definitions of the same object, does private
  connectivity come with its name resolution.

## 4. Verify locally, read-only

Run what the repo's CI runs, in the directory you changed: the format
check (report only), validation, and, with read-only credentials and the
user's go-ahead, a plan saved and exported as JSON.

Some "checks" are not read-only. Don't run: tests that create real
resources (allow only plan-mode or mocked tests), dependency upgrades that
rewrite the lock file, or anything that takes the shared state lock for long
when CI may need it.

The saved plan and its JSON, like state, can hold secrets in plain text
(marking a value sensitive only hides it on screen). Never paste, commit or
attach them; delete them when done. Prefer the tool's write-only or
ephemeral value features for secrets where the version supports them. Then, from this skill's
folder: `python3 scripts/plan_risk.py plan.json`. Concrete commands for
common tools are in `references/adapters/terraform.md`.

If plan needs credentials you don't have, stop after validation and say the
plan must run in CI or by the user. Never point plan at a state you were not
asked to touch.

Read the plan yourself, not just the risk summary: every replacement must be
explained by the change you made; anything else is drift or a mistake.

## 5. Refactors and moves

Prefer declarative refactors that are reviewed in a plan over imperative
state edits:

- rename or move inside one state: a declarative move instruction (e.g.
  Terraform `moved` blocks);
- adopt an existing object: a declarative import, planned first (e.g.
  `import` blocks);
- stop managing an object without destroying it: a declarative
  forget-without-destroy (e.g. `removed` blocks with destroy disabled);
- across states (legacy repo -> standard repo): forget in the old state and
  import in the new one, in two changes with the order spelled out.

Check which of these the deployed tool version supports
(`references/adapters/terraform.md` maps them for one tool family). Where one
is missing, the imperative fallback is a human's step, reviewed.

Traps to check:
- a move instruction placed inside a module that the same change deletes is
  never evaluated, so the objects get destroyed; put it in the caller;
- moves across resource types need provider support;
- repeated resources keyed by values known only after apply fail at plan;
- in a shared module that callers pin by version, keep move instructions
  until every caller has upgraded;
- acceptance: the plan shows only moves, imports, forgets or no-ops and zero
  deletes/replaces (`plan_risk.py` prints a refactor check).

Keep provider, module or tool-version upgrades out of a functional change;
they go in their own change with their own plan.

## 6. Hand off

Reply with:

1. **Where** the change lives and the conventions rule that put it there.
2. **What** changed (files) and the plan counts (create/update/replace/delete).
3. **Risks** from `plan_risk.py` and your own reading, plus anything you
   could not verify (no plan run, unknown consumer).
4. **Apply order** if more than one layer or PR is involved.

Then suggest running **iac-review** on the diff.

## Never

- Apply, destroy, import into or edit real state: changes to real
  infrastructure need a human's review and the team's pipeline.
- Put a new resource in a legacy location because "that's where the others
  are" without the conventions file saying so: it deepens the migration debt.
- Use replace-all (authoritative) access bindings (for example the Google
  provider's `_iam_binding` / `_iam_policy` resources) unless the layer owns
  that whole policy; prefer additive grants (e.g. `_iam_member`): they
  silently remove grants made elsewhere.
- Hardcode IDs that another layer exports: the dependency becomes invisible
  and breaks when the producer recreates the object.
- Share plan files, plan JSON or state outside the team: they can contain
  secrets.
