# Terraform / OpenTofu mapping

> **Adapter: concrete examples, not recommendations.** Written 2026-12.
> Product names, configuration keys, syntax and lifecycle status in this file
> go out of date. Before using anything here, check it against the current
> documentation for the version in use; where they differ, the documentation
> wins. The skill's method does not depend on this file; it only saves lookup
> time for the products named.

## Read-only verification commands

```bash
terraform fmt -check -diff      # report formatting; fix by editing only the files you changed
terraform init -backend=false   # or the repo's init wrapper, when a real plan isn't possible
terraform validate
terraform plan -out=tfplan      # only with read-only credentials and the user's go-ahead
terraform show -json tfplan > plan.json
terraform state list            # read-only: where is this object managed today?
```

OpenTofu uses the same subcommands with `tofu`.

## Declarative refactor constructs

| Goal (skill wording) | Construct | Since (to confirm) |
|---|---|---|
| declarative move / rename inside one state | `moved { from = ... to = ... }` | Terraform 1.1 |
| declarative import of an existing object | `import { to = ... id = ... }` | Terraform 1.5 |
| forget an object without destroying it | `removed { from = ... lifecycle { destroy = false } }` | Terraform 1.7 |

Without the last one, forgetting needs a reviewed `terraform state rm` run
by a human.

## Cross-layer reads

`terraform_remote_state` data sources and `data "<type>"` lookups by name
show which layer reads which. A lookup that reads a higher layer is a smell.

## Authoritative (replace-all) access resources

Creating or changing these replaces grants made elsewhere:

- Google provider: `google_*_iam_policy`, `google_*_iam_binding`,
  `google_*_iam_audit_config` (additive: `google_*_iam_member`).
- AWS provider: `aws_iam_policy_attachment` (exclusive across the account),
  `*_exclusive` resources (additive: `aws_iam_role_policy_attachment` and
  similar).
- Azure AD provider: `azuread_group` with `members` (additive:
  `azuread_group_member`).

`plan_risk.py` flags these patterns; keep its list in sync with this file.

## Common CI and policy tools

Formatting and validation as above; linters and policy-as-code that repos
often run on Terraform: `tflint`, `conftest`/OPA, `checkov`, `trivy config`,
Sentinel (Terraform Cloud/Enterprise). Run whatever the repo's CI runs.

## Newer constructs (verify for your version)

- Identity-based import (importing by resource identity attributes instead
  of an opaque ID) and bulk discovery of unmanaged objects (`terraform query`
  with list resources) in recent Terraform releases.
- Write-only arguments and ephemeral resources/values keep secrets out of
  plan and state in recent Terraform releases.
- HashiCorp's newer Terraform Policy (tfpolicy) evaluates plans, and can
  evaluate unchanged resources too; separate violations a diff introduces
  from ones already present.

## Commands that are not read-only

- `terraform test` creates real resources unless tests use plan mode or
  mocks.
- `terraform init -upgrade` rewrites `.terraform.lock.hcl`.
- `terraform plan` takes the state lock (use `-lock=false` only when the team
  allows it for read-only checks).
- `terraform plan -refresh-only` shows drift without proposing changes.
- `terraform plan -detailed-exitcode` exit code 2 = changes present (drift
  checks in CI).
