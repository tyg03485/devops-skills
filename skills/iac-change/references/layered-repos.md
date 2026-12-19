# Layered infrastructure-as-code estates: how changes should flow

## Typical layers

| Layer | Owns | Changes |
|---|---|---|
| Foundation / landing zone | org policies, folders/OUs/management groups, projects/accounts/subscriptions, billing, central logging | rare, high review |
| Network | VPCs/VNets, subnets and secondary ranges, routing, NAT, firewalls/NSGs, DNS zones, private connectivity, peering, VPN/interconnect | occasional, high blast radius |
| Platform | Kubernetes clusters and node pools, shared databases and caches, registries, shared KMS | regular |
| Service | per-service buckets, databases, queues, IAM for workloads | frequent, low blast radius |

The exact split differs per team; the conventions file is the authority.

## Rules of thumb

1. **One owner per object.** Every cloud object is declared in exactly one
   state. If two states declare it, the second apply "fixes" the first.
2. **Dependencies point down the stack.** Services read platform outputs,
   platform reads network outputs. A lower layer never reads a higher one;
   if it seems to need to, the object is in the wrong layer.
3. **Interfaces are outputs.** Cross-layer values travel as outputs
   (remote state, a data source by name, or a generated variables file). A
   pasted ID is an undeclared dependency that breaks on recreate.
4. **Producer first.** For a cross-layer change, the producing layer's PR
   applies before the consumer's PR is planned. Write the order down.
5. **Blast radius matches the layer.** Changes that a service team could
   make in their layer should not require touching the network layer.
   If they do every time, the boundary is wrong; raise it, don't hack it.
6. **Migration = two states, one owner at a time.** Moving an object
   between states is forget-without-destroy in the old one, then import
   in the new one. Never declare it in both, even briefly.

## Smells a reviewer should catch

- A remote-state read or data lookup that reads a *higher* layer.
- The same resource address or the same cloud name declared in two repos.
- Hard-coded self links, ARNs, resource IDs, IP addresses that exist as an
  output somewhere.
- A new directory that copies a legacy layout next to the standard one.
- Repeated resources keyed by list position (reordering recreates things).
- Environment differences expressed as copy-pasted directories when the
  standard structure uses one module with per-env inputs (or the reverse).
- Provider or module versions that float.

## Moving from legacy to standard structure

1. Freeze changes to the object in the legacy state.
2. Change 1 (new location): declare the object plus a declarative import.
   Plan shows the import and **no** changes. Fix attribute differences until
   it does.
3. Change 2 (legacy location): replace the declaration with a declarative
   forget-without-destroy. Plan shows "no longer managed", **no** destroy.
4. Apply change 2, then change 1 (or the order your tooling needs, as long as
   no apply happens while both declare the object).
5. Update consumers to read the new layer's outputs.

If the tool version lacks declarative forget, the legacy side needs a
reviewed imperative state removal run by a human.
