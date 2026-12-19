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
- [ ] Renames inside one state use a declarative move (e.g. `moved` blocks), not a state edit.
- [ ] Adoption uses a declarative import, and the plan shows no changes after it.
- [ ] Removal-without-destroy uses a declarative forget, not a delete.
- [ ] Cross-state moves come as a pair of changes with the order written down.
- [ ] Repeated resources are keyed by stable names, not list positions.

## B2. Versions, drift and proof
- [ ] No provider, module or tool-version change, and no lock-file change,
      mixed into a functional change.
- [ ] Drift the apply would revert is listed separately and intended.
- [ ] No blanket "ignore changes"; non-blocking checks are not treated as gates.
- [ ] Consumer plans rest on real upstream outputs, not placeholders or mocks.
- [ ] Refactors: plan shows moves/imports/forgets and zero deletes/replaces;
      move instructions are not inside a module being deleted.
- [ ] Objects that already exist unmanaged are adopted, not created again.

## C. Plan blast radius
- [ ] Every replace/delete is explained by the diff (run plan_risk.py).
- [ ] Replaces on networks, clusters, node pools, data stores, keys and
      identities have a migration or downtime plan.
- [ ] Create-before-destroy ordering where a replace would otherwise cause downtime
      and the name allows two copies.
- [ ] Deletion protection and destroy guards kept on
      stateful resources.
- [ ] No unexplained drift being "fixed" by this apply.

## D. IAM and access
- [ ] No replace-all (authoritative) access bindings unless the layer owns the
      whole policy; grants are additive.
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
- [ ] Private service connectivity comes with its name resolution, and public
      access is turned off where it should be.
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
- [ ] No secrets, keys, tokens or real credentials in code or variable files;
      secrets kept out of plan and state where the tool version allows.
- [ ] Format check, validation, linters and policy checks pass.

## H. Rollout
- [ ] Apply order across layers/PRs stated (producer first).
- [ ] Consumers that need a follow-up change are named.
- [ ] Rollback is described for anything stateful or network-facing.
