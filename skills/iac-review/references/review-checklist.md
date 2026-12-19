# Infrastructure change review checklist

Tick only what the diff touches. "C" = check against the conventions file.

## A. Placement and structure (C)
- [ ] Each new resource is in the repo/layer that owns its kind of object.
- [ ] It is in the **standard** location for its area, not the legacy one.
- [ ] Edits to legacy resources stay where the resource is managed today,
      unless this change is the migration.
- [ ] No lower layer reads a higher layer (remote state / data lookups).
- [ ] No new directory copies a legacy layout next to the standard one.
- [ ] Uses the shared module where one exists; call style matches the newest
      neighbours.

## B. State ownership and refactors
- [ ] Nothing is declared in two states (same address or same cloud name in
      another repo).
- [ ] Renames inside one state use `moved` blocks.
- [ ] Adoption uses `import` blocks, and the plan shows no changes after import.
- [ ] Removal-without-destroy uses `removed` with `destroy = false`.
- [ ] Cross-state moves come as a pair of changes with the order written down.
- [ ] `for_each` keys are stable strings, not list indexes.

## C. Plan blast radius
- [ ] Every replace/delete is explained by the diff (run plan_risk.py).
- [ ] Replaces on networks, clusters, node pools, data stores, keys and
      identities have a migration or downtime plan.
- [ ] `create_before_destroy` where a replace would otherwise cause downtime
      and the name allows two copies.
- [ ] Deletion protection / `prevent_destroy` / `force_destroy = false` kept on
      stateful resources.
- [ ] No unexplained drift being "fixed" by this apply.

## D. IAM and access
- [ ] No authoritative IAM (`*_iam_policy`, `*_iam_binding`,
      `aws_iam_policy_attachment`, `*_exclusive`, `azuread_group.members`) unless
      the layer owns the whole policy.
- [ ] Least privilege: no primitive/owner/admin roles where a narrower one
      exists; scope is the smallest resource that works.
- [ ] Members are groups or workload identities, not individual users (C).
- [ ] Workload identity bindings name the exact namespace/service account.
- [ ] Trust policies and cross-account / cross-project grants reviewed.

## E. Network (C)
- [ ] New ranges come from the IP plan; cidr_check.py shows no conflicts.
- [ ] Kubernetes pod/service ranges sized for max nodes x pods per node.
- [ ] Special ranges respected: control plane, private-service / private-link
      NAT, peering allocations, VPN / on-prem.
- [ ] Firewall / NSG / security-group rules: source and port as narrow as the
      need; no 0.0.0.0/0 ingress without a reason in the PR.
- [ ] Private connectivity (PSC / PrivateLink / Private Endpoint) comes with
      its DNS, and public access is turned off where it should be.
- [ ] Inline vs standalone rule resources not mixed for one object.

## F. Data stores
- [ ] Public access prevented; encryption set (CMK where the data class needs it).
- [ ] Versioning, retention, backups and lifecycle match the data class.
- [ ] Name/location changes that force replacement are intended.

## G. Conventions and hygiene (C)
- [ ] Names follow the pattern / naming helper; cloud length and uniqueness
      limits respected.
- [ ] Required labels/tags present.
- [ ] Module and provider versions pinned the way the repo pins them.
- [ ] Region / location allowed.
- [ ] No secrets, keys, tokens or real credentials in code or tfvars.
- [ ] `terraform fmt`, `validate`, linters and policy checks pass.

## H. Rollout
- [ ] Apply order across layers/PRs stated (producer first).
- [ ] Consumers that need a follow-up change are named.
- [ ] Rollback is described for anything stateful or network-facing.
