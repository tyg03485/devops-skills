---
name: infra-conventions-discover
description: Find the scattered infrastructure-as-code conventions in a set of repos (layer and repo ownership, standard vs legacy structure, naming patterns, IP address plan, required labels, module and state rules) and write them into one private conventions file with a source for every rule. Use when the user asks where a naming or CIDR rule lives, when no conventions file exists yet for iac-change or iac-review, or when the user wants the conventions refreshed after a migration. Do not use to make or review a change; use iac-change or iac-review for that.
license: Apache-2.0
metadata:
  version: "0.1.0"
---

# Discover infrastructure conventions

Teams that split infrastructure code across layered repos usually do have rules for
naming, IP ranges and where things belong. The rules are just spread over
READMEs, variable validations, CI policies, module code and people's heads,
and half the tree is mid-migration from an old layout to a new one. This
skill collects them into one file that the other skills read.

The output is **private**. It describes one organisation's estate, so it
never goes into a public repo, an issue, or a chat outside the team.

## Inputs to ask for (only if not obvious)

1. The local paths of the infra repos to scan (they are usually siblings in
   one directory). Don't clone anything; work on what is already checked out.
2. Where to write the result. Default: `.agents/infra-conventions.md` in the
   user's private platform or docs repo, or
   `${DEVOPS_SKILLS_CONFIG:-~/.config/devops-skills}/infra-conventions.md`
   if they keep it outside git.
3. Whether an existing conventions file should be refreshed rather than
   replaced. If one exists, read it first and keep what is still true.

## Method

Work read-only. Prefer `rg` (ripgrep) and `git log`; never run `apply`,
never edit the scanned repos.

### 1. Map repos and layers

For each repo (or layer) record its tool facts: which IaC tool and version
floor, whether the dependency lock file is committed, where plans run.
Then record: what it provisions, its state backend and key layout,
how it consumes other layers (remote state, data sources, outputs passed via
CI, a shared variables repo), and how changes are applied (CI pipeline,
a pull-request automation bot such as Atlantis, a person). Useful signals:

- State backend settings and remote-state reads or data lookups show the
  dependency graph between layers.
- CI pipeline definitions, PR automation configs and wrapper or
  orchestration configs (for example Terragrunt dependency blocks or linked
  stacks) show apply order, cross-layer interfaces and which directories are
  live.
- `CODEOWNERS` shows who owns each layer.

Draw the order as a short list, for example
`foundation -> network -> shared platform (clusters) -> services`, and note
which outputs cross each boundary.

### 2. Tell the standard structure from the legacy one

Structure migrations are where "it works" and "it's right" diverge. Collect
evidence, don't guess:

- Docs and ADRs that say "new", "v2", "deprecated", "legacy", "do not add".
- Directory pairs that look like two generations (`modules/` vs `modules-v2/`,
  `envs/` vs `live/`, per-env dirs vs workspaces, raw resources vs a
  wrapper module).
- `git log --since=6.months --format='%ad %s' --date=short -- <dir>` per
  candidate directory: where new resources land now is usually the standard.
- Declarative move, import and forget instructions, and migration scripts,
  which show what is being moved and to where.
- CI that still plans a directory vs CI that skips it.

For each area (for example networking, clusters, buckets, IAM) write:
standard location, legacy location, migration status, and the rule
"new resources go to X; edits to existing legacy resources go to Y until
they move". If the evidence conflicts, say so and ask the user.

### 3. Naming

Look in this order, because enforced rules beat written ones:

1. `validation` blocks on variables (regexes), and naming `locals` or a
   naming module that composes names from env/region/purpose.
2. Policy-as-code and linter rules the CI runs (for example tflint rules,
   OPA/conftest, Sentinel, Checkov).
3. READMEs and contributing guides.
4. Observed names: sample real names per resource type and infer the
   pattern. Mark inferred patterns as `inferred` with three examples.

Record per resource type: pattern, the limits the cloud imposes (length,
allowed characters, global uniqueness; check the provider's current naming
rules), and who enforces it.

### 4. IP address plan

- Find the registry if there is one (an IPAM tool, a YAML/JSON file, a
  spreadsheet the docs link to). If it is outside the repos, record where it
  is and ask the user for an export.
- Inventory every range in code with the bundled scanner, run from this
  skill's folder:
  `python3 scripts/cidr_check.py --scan <repo> [--scan <repo2>] --report`
  It lists ranges that appear in more than one file (references or reuse).
- Write the plan as supernets per environment / region / purpose, plus the
  special-purpose ranges that bite later: Kubernetes pod and service ranges,
  control-plane ranges, private-service / private-link NAT ranges, peering
  allocations, VPN and on-prem ranges that must never overlap.
- Also produce an allocation file in the format `cidr_check.py --allocated`
  reads (`<cidr> <label>`, `[parent]` on blocks meant to be carved up), so
  iac-change can check new ranges mechanically.

### 5. Everything else that a reviewer would check

How secrets are kept out of state and plan artifacts and who may read
those artifacts; the drift policy (who reconciles, scheduled drift checks,
which "ignore changes" uses are allowed); which policy engine runs and on
what; how unmanaged (hand-made) objects are found and adopted. Required labels/tags, Kubernetes workload rules (Pod Security levels,
registries, resource policy, required labels; look in chart defaults,
admission policies and namespace labels), module sources and version pinning, provider version
policy, state layout, secrets handling, regions allowed, deletion protection
defaults, and the change process (who plans, who applies, required reviews).

## Output

Write the file using `references/conventions-template.md` as the skeleton.
Rules:

- Every rule has a **source**: `repo/path:line`, a doc URL, a commit, or
  "user said on <date>". No source, no rule.
- Mark each rule `enforced` (CI or validation fails without it),
  `documented`, or `inferred`.
- Put contradictions and unknowns in an **Open questions** list instead of
  picking a side.
- Date the file and list the repos and commits scanned.

Then show the user a short summary: the layer map, the standard-vs-legacy
table, and the open questions. Ask them to review before other skills rely
on it. Do not commit it for them unless they ask.

## Never

- Write the conventions, real CIDRs, account/project IDs or repo names into
  a public location, including this skills repo: they describe one
  organisation's estate.
- Treat one example as a rule: inferred patterns stay marked inferred until
  someone confirms them.
- Edit or reformat the scanned repos: discovery is read-only.
