> **MCP Validated:** 2026-12-03

# Terraform Fabric Provider

> **Purpose**: Provision the stable Fabric platform (capacity, workspaces, RBAC, Git wiring) with Terraform, and divide responsibility with `fabric-cicd`
> **Confidence**: 0.90 (first-party registry and repo docs; support posture and `azurerm` resource verified, HCL composition is synthesised and not applied end to end)

## Overview

Versions checked on 2026-12-03: **`microsoft/fabric` 1.15.1** (published 2026-11-11; 71 resources, 136 data sources) and **`hashicorp/azurerm` 5.16.0**. Learn's tutorial still pins `microsoft/fabric` 1.12.0, so Learn samples lag the registry. Terraform required version: `>= 1.8, < 2.0` (1.11+ preferred per the provider docs).

### Capacity provisioning is cross-provider (key takeaway)

- `microsoft/fabric` 1.15.1 has **zero capacity resources**. `fabric_capacity` and `fabric_capacities` exist as **data sources only**.
- `hashicorp/azurerm` 5.16.0 has resource **`azurerm_fabric_capacity`** ("Manages a Fabric Capacity").
- So zero-portal-step provisioning **is** achievable: **azurerm creates the capacity, `data.fabric_capacity` consumes it.** A config using only the Fabric provider cannot create one.
- Trial capacity is explicitly unsupported by the Fabric provider; only self-provisioned Azure Fabric capacity works.
- Misquote warning: Learn's text is *"manages workspaces, capacities, connections, Git links, and RBAC through the Fabric REST APIs"*. The standalone phrase "manages capacities" is not verbatim anywhere, and the Fabric provider does not create capacities (Learn's own HCL only reads one via a data source).

### Support posture

- README: the provider is "an open-source project that is **NOT covered by the Microsoft Fabric or Microsoft support policies**"; maintainers "will respond to the best of their abilities". Pull requests are not accepted at this time; use GitHub Issues.
- Registry tier is **partner** (namespace `microsoft`), not official.
- There is **no provider-wide GA label**. Maturity is per resource: 15 resources at 1.15.1 still need `preview = true` at provider level (Terraform emits a warning when used). A Fabric blog post claims GA, but a blog cannot anchor the claim (secondary source).
- Learn presents the provider as the recommended control-plane tool; that is a recommendation, not a support commitment.
- "Not all Fabric resources support Service Principals yet" (provider docs); no required Fabric/Entra roles are documented in the provider docs.

## When to Use

| Use Terraform for | Why |
|-------------------|-----|
| Capacity (via azurerm), workspaces and settings, domains, connections, tenant settings, RBAC, Git wiring | Stable, provisioned once, benefits from `terraform plan` drift detection |
| Not: notebooks, pipelines, models, reports, Variable Library values | Volatile; flows through Git and [fabric-cicd](fabric-cicd-library.md) |

## Implementation

Generic composition: azurerm creates the capacity, the Fabric provider looks it up and attaches workspaces.

```hcl
terraform {
  required_version = ">= 1.8, < 2.0"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "5.16.0" }
    fabric  = { source = "microsoft/fabric",  version = "1.15.1" }
  }
}

provider "azurerm" {
  features {}
}
provider "fabric" {}   # auth via env (FABRIC_TENANT_ID / FABRIC_CLIENT_ID / FABRIC_CLIENT_SECRET) or Azure CLI

# Plane 1a: capacity, created in Azure.
resource "azurerm_fabric_capacity" "main" {
  name                = "examplecapacity"
  resource_group_name = var.resource_group
  location            = var.location
  administration_members = [var.admin_upn]
  sku {
    name = "F8"
    tier = "Fabric"
  }
}

# Plane 1b: consumed by the Fabric provider (data source, lookup by display name).
data "fabric_capacity" "main" {
  display_name = azurerm_fabric_capacity.main.name
  depends_on   = [azurerm_fabric_capacity.main]
}

resource "fabric_workspace" "dev" {
  display_name = "example-dev"
  capacity_id  = data.fabric_capacity.main.id
}

resource "fabric_workspace_role_assignment" "dev_admin" {
  workspace_id = fabric_workspace.dev.id
  principal    = { id = var.spn_object_id, type = "ServicePrincipal" }
  role         = "Admin"
}

output "dev_workspace_id" { value = fabric_workspace.dev.id }   # feeds fabric-cicd
```

All argument names above are verbatim from the registry docs (`azurerm_fabric_capacity`, `fabric_workspace`, `fabric_workspace_role_assignment`, `data.fabric_capacity`); `display_name` is `fabric_workspace`'s only required argument and `capacity_id` is optional. Two things remain undocumented: that the azurerm capacity `name` always equals the Fabric `display_name` the data source matches on, and the lag between Azure creation and visibility in Fabric (the `depends_on` is a precaution, not a documented requirement). The data source errors on an inactive capacity unless you set `skip_capacity_state_validation`.

## Two Planes, Two Tools

Microsoft's published recommended pattern (Learn end-to-end automation tutorial): *"provision the stable platform once with Terraform, then let volatile items flow continuously through Git and fabric-cicd."* Both tools are optional; Learn also lists portal deployment pipelines, Git integration and the bulk REST API as alternatives. See [Deployment Pipelines](deployment-pipelines.md).

| Artifact | Owner | Reason |
|----------|-------|--------|
| Capacity | Terraform (azurerm resource, Fabric data source) | Azure resource, rarely changes |
| Workspaces, settings, role assignments, domains, tenant settings | Terraform | Stable, drift-detectable |
| Connections (`fabric_connection`) | Terraform | Not source-controlled in many item types; ID is then substituted into items by fabric-cicd `parameter.yml` |
| Workspace Git link (`fabric_workspace_git`) | Terraform, one-time bootstrap | See traps below |
| Notebooks, lakehouses and warehouses (shells), semantic models, reports, pipelines, dataflows | Git + fabric-cicd | Change every sprint |
| Variable Library values | Git + fabric-cicd | Per-environment value sets activated at deploy |
| dbt job item | fabric-cicd (`DataBuildToolJob`) | No Terraform resource exists in 1.15.1 |

**Why mixing causes drift.** **35** of the 71 resources at 1.15.1 accept a `definition` (including `fabric_notebook`, `fabric_data_pipeline`, `fabric_eventstream`, `fabric_lakehouse`, `fabric_semantic_model`, `fabric_variable_library`), so Terraform *can* manage item content, and fabric-cicd does a full publish on every run. **Authors' inference, not documented:** if both write the same item each overwrites the other, and `terraform plan` should then show recurring diffs against Git-driven changes. No Microsoft or provider page states this -- the provider repo never mentions fabric-cicd, and Learn frames `terraform plan` drift detection only against *portal* changes. Pick one writer per item; the split above gives Terraform the platform and fabric-cicd the content. fabric-cicd's `unpublish_all_orphan_items` also deletes in-scope items missing from the repo, so Terraform-managed items of a type in `item_type_in_scope` are at risk.

Handoff: Terraform outputs (for example workspace id or name) feed the fabric-cicd `--workspace_name`/`workspace_id` argument; one SPN can authenticate both, but Terraform reads `FABRIC_*` variables while fabric-cicd's `DefaultAzureCredential` reads `AZURE_*`.

## Configuration

- **Auth keys** (provider block): `tenant_id`, `client_id`; methods `use_cli` (default), `use_dev_cli`, `use_msi`, OIDC (`use_oidc`, `azure_devops_service_connection_id`), client certificate, client secret. Environment variables documented: `FABRIC_ENDPOINT`, `FABRIC_ENVIRONMENT`, `FABRIC_DISABLE_TERRAFORM_PARTNER_ID`, `FABRIC_USE_WORKSPACE_PRIVATE_LINK_ENDPOINT`. Sovereign cloud `environment = "gcchigh"` since 1.15.0, which also removed the `ARM_ENVIRONMENT` fallback.
- **Preview opt-in:** `provider "fabric" { preview = true }` for the 15 preview resources (including `fabric_activator`; there is no `fabric_reflex`).
- **Permissions (Learn):** tenant setting "Service principals can use Fabric APIs" enabled for a group containing the SPN; SPN is capacity contributor or admin to create workspaces on it.
- **State:** use a shared remote backend; `fabric_connection` supports write-only `client_secret_wo` plus `client_secret_wo_version`, but still protect state as sensitive.

## Resource Coverage at 1.15.1 (selected)

Resources: `fabric_workspace`, `fabric_lakehouse`, `fabric_warehouse`, `fabric_notebook`, `fabric_data_pipeline`, `fabric_eventstream`, `fabric_mirrored_database`, `fabric_deployment_pipeline` (+ `_role_assignment`), `fabric_workspace_role_assignment`, `fabric_workspace_git`, `fabric_connection`, `fabric_variable_library`.

Data sources only: capacity, `fabric_lakehouse_table(s)` (preview), datamarts, SQL endpoints, mirrored warehouses. Absent entirely: dbt job, GraphModel.

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Expecting `fabric_capacity` to be a resource | Create with `azurerm_fabric_capacity`; read with the data source |
| Writing "the Fabric provider manages capacities" | Learn says "manages workspaces, capacities, ..."; the provider only reads capacity |
| Treating the provider as Microsoft-supported or GA | README disclaims support; partner tier; per-resource preview flag |
| Using `terraform import` on `fabric_workspace_git` | Not supported; treat as a one-time bootstrap persisted in remote state |
| Passing ADO project/repo names as-is | The API lowercases them; wrap in `lower()` or apply fails with "provider produced inconsistent result after apply" |
| Automating workspace Git link to GitHub with an SPN | Unsupported; Azure DevOps only for the automated flow. For GitHub, a one-time portal link is needed |
| Missing branch or `ado_directory_name` folder before apply | `GitProviderResourceNotFound`; create them first |
| Copying Learn's pinned `1.12.0` | Re-check the registry; 1.15.1 was latest on 2026-12-03 |
| Using a trial capacity | Unsupported by the provider |

## See Also

- [fabric-cicd Library](fabric-cicd-library.md)
- [Azure DevOps Pipeline](azure-devops-pipeline.md)
- [Deployment Pipelines](deployment-pipelines.md)
- [Git Integration](../concepts/git-integration.md)
- [Environment Promotion](../concepts/environment-promotion.md)
