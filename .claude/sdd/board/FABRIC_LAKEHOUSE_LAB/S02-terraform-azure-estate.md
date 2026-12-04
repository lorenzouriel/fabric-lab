---
id: S02
feature: FABRIC_LAKEHOUSE_LAB
title: "Terraform the Azure estate, the Fabric capacity, and three workspaces"
status: backlog
depends_on: [S01]
agent: ci-cd-specialist
files: [infra/terraform/, infra/modules/azure-sql/, infra/modules/adls/]
updated: 2026-12-04
---

## Description

Provisions everything below Fabric's item layer from Terraform with **zero portal steps** (AT-016):
the Azure SQL source, ADLS Gen2 landing, identity/RBAC, the Fabric **capacity**, and the three
workspaces. Prerequisite for S03 (needs a database to seed) and S04 (needs a workspace to hold the
mirror). Carries ADR-9's cross-provider split.

## Actual Plan

1. `infra/terraform/{providers,variables,main,outputs}.tf` — pin `hashicorp/azurerm` **>= 5.16**
   and `microsoft/fabric` **>= 1.15**; remote state backend.
2. `infra/modules/azure-sql/*.tf` — Azure SQL Database, firewall rules, **mirroring-capable** tier.
   Set the server's **primary** identity to a SAMI (UAMI is still preview). **Do not enable CDC** —
   per ADR-10 a CDC-enabled database *cannot be mirrored*, so there is no `sp_cdc_enable_db`
   anywhere in this story.
3. `infra/modules/adls/*.tf` — ADLS Gen2 with `landing/{parquet,csv,xlsx}/` containers.
4. `infra/terraform/identity.tf` — SPN, role assignments, Key Vault references. Workspace identity
   gets **Network Contributor** (needed later for M2's streaming vNet gateway).
5. `infra/terraform/sources.tf` — module calls, **plus `azurerm_fabric_capacity`** at SKU **F4**
   (ADR-15: Eventstream's documented floor; F2 would cap the lab at M1). Trial capacity is not
   supported by the provider — do not offer it as a variable.
6. `infra/terraform/fabric.tf` — `data.fabric_capacity` reading the capacity S02 just created, then
   three `fabric_workspace` resources (`ws_dev`, `ws_test`, `ws_prod`) bound to it, plus
   `fabric_workspace_role_assignment` with `principal = { id, type }` and `role = "Admin"`.
   The Fabric provider **cannot create a capacity** (`fabric_capacity` is a data source only).
7. `infra/terraform/outputs.tf` — emit exactly the values `workspaces/parameter.yml` consumes in
   S09: workspace ids, capacity id, SQL FQDN, ADLS account. This is ADR-9's documented handoff.
8. `tests/integration/test_terraform_idempotency.py` — AT-016: `terraform apply` twice; the second
   run reports **0 changes**. Pytest, matching S01's `conftest.py` fixtures.

**Note for the build agent:** any resource flagged `preview = true` in `microsoft/fabric` 1.15.1
(15 of them) must set that flag explicitly; `fabric_activator` is the resource name, **not**
`fabric_reflex`.

## Architecture

```text
terraform apply
   │
   ├─▶ azurerm: Azure SQL (SAMI primary, NO CDC) ─┐
   ├─▶ azurerm: ADLS Gen2 landing/               ─┤
   ├─▶ azurerm: SPN + RBAC + Key Vault           ─┤
   └─▶ azurerm_fabric_capacity  [F4]             ─┘
              │
              ▼  data.fabric_capacity
       fabric_workspace × 3  (dev / test / prod)
              │
              ▼
       outputs.tf ──▶ (S09) workspaces/parameter.yml
```

## Acceptance Criteria

- [ ] `terraform apply` from a clean state creates the full estate with **0 portal steps** (AT-016)
- [ ] A second `terraform apply` reports **0 changes**, asserted by `test_terraform_idempotency.py`
- [ ] Capacity is created by **`azurerm_fabric_capacity`**, never by `microsoft/fabric`; SKU is F4
- [ ] **No CDC is enabled anywhere** — `grep -ri "sp_cdc_enable\|enable_cdc" infra/ platform/` returns nothing
- [ ] `outputs.tf` emits every value `parameter.yml` needs; no output is unused and none is missing
- [ ] Every `microsoft/fabric` resource requiring it sets `preview = true` explicitly
- [ ] `terraform validate` and `terraform fmt -check` pass in CI
