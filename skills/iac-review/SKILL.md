---
name: iac-review
description: Review an infrastructure-as-code change (Terraform, OpenTofu or a similar declarative tool; a git diff, branch or pull request, optionally with its plan in JSON) in a layered multi-repo estate on any cloud. Use whenever the user asks to review, check, sanity-check or approve infra code or a plan, even if they just paste a diff. Checks that the change sits in the owning layer and the standard (new) structure rather than legacy, follows the team's naming, IP plan and labels, and flags blast radius from the plan (deletes, replaces, replace-all access bindings), refactor and drift mistakes, version and lock-file changes, and cross-layer ordering. Read-only; never applies. To write the change, use iac-change.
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
2. The plan, if available, exported as JSON (commands for one tool family
   in `references/adapters/terraform.md`), or the plan output from CI. If there is no plan, say the blast-radius part is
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

Also run what the repo's CI runs if it is quick and read-only: format
check, validation, linters and policy-as-code checks. Report failures; don't
fix them in review.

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
   missing its forget or import half?
3. **Plan blast radius**: every `replace` and `delete` must be explained by
   the diff. Unexplained ones are drift or a forced replacement the author
   didn't notice.
4. **Access**: replace-all bindings, broad roles, individual user principals,
   conditions removed.
5. **Network**: ranges from the plan, no overlaps, special ranges (pods,
   services, control plane, private-service NAT, peering) respected,
   firewall/NSG/security-group changes scoped.
6. **Conventions**: names, labels/tags, module source and version, provider
   version, region.
7. **Cross-layer order**: if the change spans repos, is the apply order
   written down and correct (producer first)?
8. **Versions and lock file**: a provider, module or tool-version change, or
   a lock-file change, inside a functional PR is a finding; ask for it to be
   split out, with upgrade notes and a plan on the same versions CI uses.
9. **Drift vs diff**: separate what the author changed from what the plan
   would revert because someone changed it outside the tool (refresh-only
   plan or the plan's drift section). Flag blanket "ignore changes" settings
   and checks that only warn but are treated as gates.
10. **What the plan proves**: a consumer plan built on placeholder or mocked
    upstream outputs (for example wrapper-tool mock outputs or deferred
    upstream values) proves nothing about the real values; ask for a plan
    after the producer applies, or list it under "Not checked".
11. **Policy results**: separate violations this diff introduces from ones
    already present, and note when the policy engine also evaluates
    unchanged resources.

Classify each risk finding by kind so the author sees the pattern: identity
churn (replace of something others reference), secret exposure, blast
radius, destroy cascade, drift revert, provider/tool upgrade, resources left
in state whose provider was removed.

Dated cloud-specific notes are in `references/adapters/`; read the one that
applies and verify it against current provider docs.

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
  specific action: those act in the user's name.
- Present a judgment call as a rule: authors should be able to check rules,
  and argue with opinions.
- Quote internal names or ranges from the conventions file into a public
  place: they are private by design.
- Paste plan JSON or state into the review: they can hold secrets.
