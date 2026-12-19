# AWS traps for Terraform changes

> **Adapter: concrete examples, not recommendations.** Written 2026-12.
> Product names, configuration keys, syntax and lifecycle status in this file
> go out of date. Before using anything here, check it against the current
> documentation for the version in use; where they differ, the documentation
> wins. The skill's method does not depend on this file; it only saves lookup
> time for the products named.

Provider behaviour changes between major versions of `hashicorp/aws`.
Check the docs for the version pinned in the repo.

## VPC and subnets

- Subnets are per Availability Zone. A "regional" tier is a set of subnets,
  one per AZ, each with its own CIDR from the plan.
- Secondary VPC CIDRs: `aws_vpc_ipv4_cidr_block_association`. Commonly used
  for EKS pod IPs from 100.64.0.0/10 with VPC CNI custom networking.
- Don't mix inline and standalone rules for the same object:
  - route tables: inline `route` blocks vs `aws_route`;
  - security groups: inline `ingress`/`egress` vs
    `aws_vpc_security_group_ingress_rule` / `_egress_rule` (or the older
    `aws_security_group_rule`).
  Mixing makes each apply remove what the other added. Use what the repo
  already uses in the standard structure.
- Transit Gateway / peering routes are a cross-layer contract; changes to
  propagation or route tables usually belong to the network layer.

## EKS

- With the VPC CNI, every pod takes a VPC IP. Subnet size limits pod count;
  check free IPs before adding nodes. Prefix delegation raises pods per node
  but needs contiguous /28 blocks free in the subnet.
- Cluster access: access entries (`aws_eks_access_entry` +
  `aws_eks_access_policy_association`) vs the `aws-auth` ConfigMap, selected by
  `access_config.authentication_mode`. Follow the mode the clusters use;
  don't add a second mechanism.
- Pod IAM: IRSA (OIDC provider + role trust on `system:serviceaccount:<ns>:<sa>`)
  or EKS Pod Identity (`aws_eks_pod_identity_association`). Use the one the
  conventions file names.
- Managed node groups: changes to launch template version roll nodes; some
  arguments force a new node group. Read the plan.
- Upgrades are one minor version at a time, control plane before nodes and
  add-ons.

## PrivateLink (the PSC equivalent)

- Producer: an NLB (or GWLB) fronted by `aws_vpc_endpoint_service`, with
  `acceptance_required` and `aws_vpc_endpoint_service_allowed_principal` to
  control consumers.
- Consumer: `aws_vpc_endpoint` with `vpc_endpoint_type = "Interface"`, subnet
  per AZ, security group, and `private_dns_enabled` or an explicit DNS record.
- S3 and DynamoDB also have **Gateway** endpoints (route-table based, free);
  don't replace one with the other without checking consumers.

## S3

- Bucket names are global. Renaming means a new bucket and a data copy.
- Since provider v4, bucket settings are separate resources
  (`aws_s3_bucket_versioning`, `_server_side_encryption_configuration`,
  `_public_access_block`, `_ownership_controls`, `_lifecycle_configuration`,
  `_policy`). Don't also set them inline.
- Defaults to expect in review: public access block all true, ownership
  `BucketOwnerEnforced` (ACLs off), encryption on, versioning per data class.

## IAM

- `aws_iam_policy_attachment` is **exclusive**: it owns every attachment of
  that policy in the account and detaches the ones made elsewhere. Use
  `aws_iam_role_policy_attachment` / `_user_` / `_group_` instead.
- `*_exclusive` resources (for example role policy attachments exclusive)
  are authoritative by design; only where the layer owns the full set.
- Trust policies are where cross-account and workload access is decided;
  review them with the same care as permissions.
- Multi-account: providers with `assume_role`; take account IDs from outputs
  or a shared lookup, not literals.
