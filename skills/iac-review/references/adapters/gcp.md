# GCP traps for Terraform changes

> **Adapter: concrete examples, not recommendations.** Written 2026-12.
> Product names, configuration keys, syntax and lifecycle status in this file
> go out of date. Before using anything here, check it against the current
> documentation for the version in use; where they differ, the documentation
> wins. The skill's method does not depend on this file; it only saves lookup
> time for the products named.

Provider behaviour changes between major versions of `hashicorp/google`.
Check the docs for the version pinned in the repo before relying on a
default listed here.

## VPC and subnets

- Shared VPC: subnets live in the **host** project. Service projects need
  `roles/compute.networkUser` on the subnet (or project), and GKE in a
  service project also needs the GKE service agent to hold
  `roles/container.hostServiceAgentUser` on the host project.
- Secondary ranges (`secondary_ip_range` on `google_compute_subnetwork`) feed
  GKE pods and services. Adding a range is in place; changing or removing a
  range a cluster uses is not possible while the cluster uses it.
- Changing `ip_cidr_range` to a *larger* range that contains the old one can be
  done in place (expand); any other change forces replacement of the subnet,
  which takes down everything in it. Read the plan.
- Firewall: classic `google_compute_firewall` rules and network firewall
  policies evaluate in a defined order; follow whichever the conventions
  file says is standard. GKE creates its own rules; don't fight them in code.

## GKE

- VPC-native clusters take pod and service ranges by **name** from the subnet
  (`ip_allocation_policy`). Size the pod range from max pods per node:
  the default 110 pods/node reserves a /24 per node, so a /20 pod range fits
  16 nodes. Additional pod ranges can be added later if the cluster allows it.
- Prefer `remove_default_node_pool = true` with separate
  `google_container_node_pool` resources, so node changes don't touch the
  cluster resource.
- Many `node_config` fields force node pool recreation. Check the plan for
  `forces replacement` and plan a surge or blue/green pool when it does.
- `deletion_protection` defaults to `true` on clusters in recent provider
  versions; a plan that must delete a cluster fails until it is set false in
  a separate, reviewed apply.
- Workload Identity: cluster `workload_identity_config.workload_pool =
  "<project>.svc.id.goog"`, node pool `workload_metadata_config.mode =
  "GKE_METADATA"`, then grant roles to the Google service account and bind
  `roles/iam.workloadIdentityUser` for
  `serviceAccount:<project>.svc.id.goog[<namespace>/<ksa>]` (or grant roles to
  the Kubernetes principal directly where the team uses that form).
- Private clusters: the control-plane range (`master_ipv4_cidr_block`, a /28)
  is one of the special ranges that must not overlap anything, including
  peered and on-prem networks. Newer clusters may use a PSC-based control
  plane instead; follow the existing clusters.
- Sandbox node pools (gVisor) are a node pool setting
  (`sandbox_config`); workloads opt in with a RuntimeClass.

## Private Service Connect (PSC) and Private Services Access (PSA)

They are different things and both use address ranges.

- **PSC producer**: an internal load balancer forwarding rule, plus
  `google_compute_service_attachment` whose `nat_subnets` point at a subnet
  with `purpose = "PRIVATE_SERVICE_CONNECT"`. That NAT subnet is dedicated;
  size it for the number of consumer connections. Control who may connect
  with `connection_preference = "ACCEPT_MANUAL"` and `consumer_accept_lists`.
- **PSC consumer**: an internal `google_compute_address` plus a
  `google_compute_forwarding_rule` whose `target` is the service attachment
  URI (no backend service). Add a DNS record for the endpoint.
- **PSC for Google APIs**: a global address with
  `purpose = "PRIVATE_SERVICE_CONNECT"` and a global forwarding rule targeting
  `all-apis` or `vpc-sc`.
- **PSA** (Cloud SQL private IP, Memorystore and similar): a
  `google_compute_global_address` with `purpose = "VPC_PEERING"` and a
  `google_service_networking_connection`. The allocated range becomes a
  peering; it must not overlap anything reachable from the VPC, and
  shrinking it later is hard. Usually owned by the network layer.

## Cloud Storage

- Bucket names are global and permanent. Changing `name` or `location`
  forces replacement, which deletes the data unless `force_destroy = false`
  stops it (it should be false).
- Standard defaults: `uniform_bucket_level_access = true`,
  `public_access_prevention = "enforced"`, versioning or retention as the
  data class requires. A locked retention policy is irreversible.
- IAM on buckets: `google_storage_bucket_iam_member` is additive;
  `_iam_binding` owns all members of one role; `_iam_policy` owns everything.
  Use member unless this layer owns the whole bucket policy.

## IAM in general

- `google_project_iam_policy` replaces the whole project policy and can lock
  everyone out, including the pipeline. Almost never correct.
- `google_*_iam_binding` is authoritative for one role: it removes members
  granted by other layers or by hand.
- `google_*_iam_member` is additive. Default to it.
- Prefer groups and service accounts as members; avoid user principals in
  code.
- IAM conditions change the identity of the binding; changing one shows as
  remove + add.
