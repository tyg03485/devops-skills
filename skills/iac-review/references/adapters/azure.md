# Azure traps for Terraform changes

> **Adapter: concrete examples, not recommendations.** Written 2026-12.
> Product names, configuration keys, syntax and lifecycle status in this file
> go out of date. Before using anything here, check it against the current
> documentation for the version in use; where they differ, the documentation
> wins. The skill's method does not depend on this file; it only saves lookup
> time for the products named.

Provider behaviour changes between major versions of `hashicorp/azurerm`.
Check the docs for the version pinned in the repo.

## Virtual networks

- Don't mix inline and standalone definitions for the same object:
  - `azurerm_virtual_network` inline `subnet` blocks vs `azurerm_subnet`;
  - `azurerm_network_security_group` inline `security_rule` vs
    `azurerm_network_security_rule`.
  Each apply would undo the other.
- Subnet delegation (for services that inject into a subnet) makes the
  subnet single-purpose. Plan its size for that service.
- Hub-and-spoke peering and route tables (UDRs) are usually owned by the
  network layer; spokes consume them.

## AKS

- Networking modes decide IP consumption:
  - Azure CNI **overlay**: pods get IPs from a private pod CIDR, not the VNet;
  - Azure CNI (flat / pod subnet): pods take VNet IPs, so subnets must be
    sized for max pods per node times nodes;
  - kubenet: legacy; follow the conventions file if clusters still use it.
- Changes to `default_node_pool` often force recreation; set
  `temporary_name_for_rotation` so the provider can rotate instead of
  rebuild. Keep workloads on additional `azurerm_kubernetes_cluster_node_pool`
  resources.
- Workload identity: `oidc_issuer_enabled` and `workload_identity_enabled` on
  the cluster, a user-assigned identity, and a federated identity credential
  for `system:serviceaccount:<ns>:<sa>`.

## Private Link / Private Endpoint (the PSC equivalent)

- Consumer: `azurerm_private_endpoint` with a `private_service_connection` to
  the target resource and subresource, plus a `private_dns_zone_group` pointing
  at the right `privatelink.*` private DNS zone, which must be linked to every
  VNet that resolves it. Missing DNS is the usual reason "it connects by IP
  but not by name".
- Producer: `azurerm_private_link_service` behind a Standard internal load
  balancer, with visibility and auto-approval lists.
- After a private endpoint exists, turn off public network access on the
  target resource in the same change set, or say why not.

## Storage accounts

- Names are global, 3-24 lowercase letters and digits.
- Defaults to expect in review: `public_network_access_enabled = false` or
  network rules default deny, `allow_nested_items_to_be_public = false`,
  minimum TLS version set, shared key access disabled where the workload can
  use Entra ID auth.

## RBAC and identity

- `azurerm_role_assignment` is additive; the scope string decides blast
  radius (management group > subscription > resource group > resource).
- `azuread_group` with `members` set is authoritative over membership;
  `azuread_group_member` is additive.
- Prefer user-assigned managed identities for workloads that are recreated,
  so role assignments survive.
- Resource locks (`azurerm_management_lock`) block deletes, including from
  Terraform; a plan that must delete a locked resource needs the lock removed
  in a separate reviewed change.
