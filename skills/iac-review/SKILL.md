---
name: iac-review
description: Review a Terraform or OpenTofu change (a git diff, branch or pull request, optionally with its plan JSON) in a layered multi-repo estate on GCP, AWS or Azure. Checks that the change sits in the owning layer and the standard (new) structure rather than legacy, follows the team's naming, IP plan and labels, and flags blast radius from the plan (deletes, replaces, authoritative IAM), state and refactor mistakes, and cross-layer ordering. Use when the user asks to review, check or sanity-check infra code or a plan. Read-only; never applies.
license: Apache-2.0
metadata:
  version: "0.1.0"
---

# Review an infrastructure change

The question is not "does it plan" but "is it the change we would want
merged": right place, right shape, nothing surprising in the plan.

Separate three kinds of finding in everything you write:

- **Convention**: breaks a rule in the conventions file (cite the section).
- **Risk**: the plan or code can cause an outage, data loss or access loss.
- **Judgment**: your opinion as a reviewer; label it as such.

## 0. Gather inputs

1. The diff: `git diff <base>...HEAD` in each repo the change touches (ask
   for the base branch if not obvious). For a PR, read its description for
   intent and linked PRs.
2. The plan, if available: `terraform show -json <planfile> > plan.json`, or
   the plan output from CI. If there is no plan, say the blast-radius part is
   based on code only.
3. The private conventions file: `.agents/infra-conventions.md` in the repo
   or a parent, else
   `${DEVOPS_SKILLS_CONFIG:-~/.config/devops-skills}/infra-conventions.md`.
   Without it, run only the general checks and say convention checks were
   skipped; offer **infra-conventions-discover**.

## 1. Run the mechanical checks

From this skill's folder:

```bash
python3 scripts/plan_risk.py plan.json            # deletes, replaces, authoritative IAM
python3 scripts/cidr_check.py --allocated <allocation file> --within <supernet> \
  --new <each new cidr>=<label> --scan <each infra repo>   # overlaps, out-of-plan ranges
```

Also run what CI runs if it is quick and read-only: `terraform fmt -check
-diff`, `terraform validate`, `tflint`, and policy checks the repo has
(conftest, checkov, trivy config). Report failures; don't fix them in review.

## 2. Walk the checklist

Use `references/review-checklist.md`. Go section by section; skip sections
the diff does not touch. For each finding record file:line, what is wrong,
why it matters, and the smallest fix.

The highest-value checks, in order:

1. **Placement**: is every new resource in the layer and repo the layer map
   assigns, and in the standard location for that area? A new resource in a
   legacy directory is a finding even if it plans cleanly.
2. **Single owner**: is anything now declared in two states (search the
   other repos for the same resource name or cloud name)? Is a migration
   missing its `removed`/`import` half?
3. **Plan blast radius**: every `replace` and `delete` must be explained by
   the diff. Unexplained ones are drift or a forced replacement the author
   didn't notice.
4. **IAM**: authoritative resources, broad roles, user principals,
   conditions removed.
5. **Network**: ranges from the plan, no overlaps, special ranges (pods,
   services, control plane, private-service NAT, peering) respected,
   firewall/NSG/security-group changes scoped.
6. **Conventions**: names, labels/tags, module source and version, provider
   version, region.
7. **Cross-layer order**: if the change spans repos, is the apply order
   written down and correct (producer first)?

Cloud-specific traps are listed in the iac-change skill's references
(`gcp.md`, `aws.md`, `azure.md`); if that skill is installed, read the one
that applies.

## 3. Report

```
Verdict: approve | approve with nits | changes requested | blocked
Plan: create N, update N, replace N, delete N  (or: no plan available)

Blocking
1. [risk|convention] path/file.tf:LINE - what, why, fix
Non-blocking
2. [judgment] ...
Questions for the author
- ...
Not checked
- e.g. no plan; conventions file missing section 4
```

- **blocked**: data loss, access loss or outage is likely, or the change
  is in the wrong layer.
- **changes requested**: convention breaks or unexplained plan entries.
- Keep the report to what the author must act on. Praise is optional; one
  line at most.
- Cite the conventions section for every convention finding, so the author
  can check the rule rather than trust you.

## Never

- Apply, push, approve or comment on the PR unless the user asks for that
  specific action.
- Present a judgment call as a rule.
- Quote internal names or ranges from the conventions file into a public
  place.
