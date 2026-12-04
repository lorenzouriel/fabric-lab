> **MCP Validated:** 2026-12-03

# fabric-cicd Python Library

> **Purpose**: Deploy Fabric items from a Git-exported directory to a target workspace with `fabric-cicd`, including `parameter.yml`, the `find_replace` exclusion checklist, shell-only deployment rules, and Git-integration limits
> **Confidence**: 0.90 (first-party repo docs; no formal GA declaration exists, see Status)

## Overview

`fabric-cicd` is a Microsoft-owned, MIT-licensed Python library that wraps the Fabric REST APIs for code-first deployment. It reads a local repository directory of Git-exported items and creates or updates them in a target workspace. All facts below were checked at **fabric-cicd 1.5.0** (PyPI upload 2026-12-02); this surface moves fast, so re-check against the release you pin.

Governing rules from the docs home page:

- Every deployment is a **full deployment**; commit diffs are not considered.
- Only item types that support source control and public create/update APIs are supported.
- Deployment targets the tenant of the identity running the code.
- `token_credential` is a **required** keyword argument; the implicit Default Credential fallback and implicit Fabric-notebook auth "are no longer supported". (Passing a `DefaultAzureCredential()` instance explicitly is still seen in a Learn tutorial; prefer `AzureCliCredential` or `ClientSecretCredential`.)
- Python: trust PyPI and the docs site (3.9 to 3.14). Several Learn pages quote older, conflicting ranges.
- Fabric deployment plans are not supported by fabric-cicd.

### Status

Not documented as of 2026-12-03: any GA or preview label for the library, and any support policy or SLA. PyPI publishes no `Development Status` classifier. Defensible framing only: Microsoft-owned, post-1.0 (v1.0.0 on 2026-04-20; the earliest changelog entry is "Initial public preview release"), described by a Learn tutorial as "official".

## When to Use

| Situation | Use fabric-cicd? |
|-----------|------------------|
| Promote notebooks, pipelines, models, reports across workspaces from a pipeline (GitHub Actions, Azure DevOps) | Yes. Target workspace needs no Git connection |
| Need per-environment substitution of IDs and connection strings | Yes, via `parameter.yml` (with limits below) |
| Create workspaces, capacities, connections, tenant settings, RBAC | No. Not Fabric items; see [Terraform Fabric Provider](terraform-fabric-provider.md) |
| Portal-driven promotion with approval gates | Use [Deployment Pipelines](deployment-pipelines.md) instead |

## Supported Item Types

34 types at 1.5.0, verbatim from the docs home page: ApacheAirflowJob, CopyJob, CosmosDBDatabase, DataAgent, DataBuildToolJob (added v1.1.0), DataPipeline, Dataflow, Environment, Eventhouse, Eventstream, GraphModel, GraphQLApi, KQLDashboard, KQLDatabase, KQLQueryset, Lakehouse, Map, MirroredAzureDatabricksCatalog, MirroredDatabase, MLExperiment, MountedDataFactory, Notebook, Ontology, OrgApp, OrgAppAudience, PaginatedReport, Reflex, Report, SemanticModel, SparkJobDefinition, SQLDatabase, UserDataFunction, VariableLibrary, Warehouse.

Notes: Activator ships under the legacy name `Reflex` in this list (the docs headings say "Activator"). `KQLDatabase` and `OrgAppAudience` live in a `.children` folder under their parent. No authoritative page lists *unsupported* types; anything absent from the list (for example Datamart, classic Dashboard, SQL analytics endpoint, MLModel) is unsupported by inference only.

## Implementation

```python
from azure.identity import AzureCliCredential
from fabric_cicd import FabricWorkspace, publish_all_items, unpublish_all_orphan_items

target = FabricWorkspace(              # all arguments are keyword-only
    workspace_id="<target-workspace-guid>",   # or workspace_name=
    environment="PROD",                # must match a key in parameter.yml
    repository_directory="./workspace",
    item_type_in_scope=["Notebook", "DataPipeline", "Lakehouse"],
    token_credential=AzureCliCredential(),
)
publish_all_items(target)
unpublish_all_orphan_items(target)     # DELETES in-scope-type items absent from the repo
```

`unpublish_all_orphan_items` only touches types in `item_type_in_scope`; Learn warns not to call it after a narrowed selective deploy. Unpublish is opt-in per type for Lakehouse, Warehouse, SQLDatabase, Eventhouse, CosmosDBDatabase and GraphModel via `enable_<type>_unpublish` flags. `repository_directory` holds item folders named `<item-name>.<item-type>` plus `parameter.yml` (the only non-committed file allowed).

## Configuration: parameter.yml

Documented top-level keys are `extend`, `find_replace`, `key_value_replace`, `spark_pool`, `semantic_model_binding`; all optional. (The validator also accepts a sixth, deprecated and undocumented `gateway_binding`, which emits a deprecation warning.) The `environment` passed to `FabricWorkspace` selects the key inside each `replace_value` map.

```yaml
find_replace:
  - find_value: "<dev-lakehouse-guid>"
    replace_value:
      PPE: "<ppe-lakehouse-guid>"
      PROD: "$items.Lakehouse.my_lakehouse.$id"   # resolved in the target workspace
    item_type: "Notebook"                          # optional filters, case-sensitive
    item_name: "my_notebook"
  - find_value: "<dev-workspace-guid>"
    replace_value:
      PROD: "$workspace.$id"

key_value_replace:             # JSONPath verbatim from the docs' DataPipeline case
  - find_key: $.properties.activities[?(@.name=="Copy Data")].typeProperties.source.datasetSettings.externalReferences.connection
    replace_value:
      PROD: "<prod-connection-guid>"
    item_type: "DataPipeline"
    item_name: "Example Pipeline"
```

- `find_replace`: `find_value` and `replace_value` required; `is_regex`, `ignore_case` (find_replace only), and filters `item_type`, `item_name`, `file_path` optional. `find_value` supports `$workspace.*` only and cannot combine with `is_regex: "true"`.
- `key_value_replace`: `find_key` is a JSONPath with no variables; `replace_value` allows variables. All 11 documented `find_key` values use filter expressions (`[?(@.name=="...")]`); no documented example uses an array index.
- Variables: `$workspace.$id`, `$workspace.$name`, `$items.<Type>.<Name>.$id`, plus `$sqlendpoint`, `$sqlendpointid`, `$queryserviceuri`; `$sqlendpointfqdn` is new in 1.5.0. Item types and names are case-sensitive.
- `$ENV:NAME` substitution requires the `enable_environment_variable_replacement` feature flag; an unset variable leaves the token unchanged.
- `.platform` files are intentionally excluded from parameterization.
- `semantic_model_binding` binds **one** connection per model; failures only log unless `enable_strict_semantic_model_binding` is set.

### find_replace exclusion checklist (9 item types at 1.5.0)

`find_replace` is **not applied** to these item types. Use this as a checklist; an incomplete list ships a broken deployment.

- [ ] Activator (`Reflex` in source control)
- [ ] Cosmos DB Database
- [ ] Environment
- [ ] Eventhouse
- [ ] KQL Database
- [ ] ML Experiment
- [ ] Mounted Data Factory
- [ ] SQL Database
- [ ] Warehouse

Qualifiers: this is **`find_replace`-specific**, not a property of every parameter type (`key_value_replace`, `spark_pool` and `semantic_model_binding` are documented separately). The list is documented at `/reference/item_types/` on the docs site; the parameterization page carries **no** item-type exclusions. Deployment Plan joins this list in the next release (same note on the `main` docs branch, `DeploymentPlan` in `main`'s `ItemType` enum) but is absent from 1.5.0 and from the 34-type list above. Lakehouse is not on the list but is conditional: `find_replace` applies to definition files only when definition publishing is enabled, not during shell-only publishing.

**Route for excluded types: Variable Library.** Learn recommends Variable Library over `find_replace` for environment-specific values where possible. `VariableLibrary` is itself a supported type and holds per-environment value sets. This is the route to use for the excluded types. How each excluded type consumes Variable Library values is not documented in the research notes as of 2026-12-03.

## Shell-Only Deployment (qualified)

"No DDL" is **false as a blanket statement**. Rule: by default an item deploys as a **shell** (metadata only). Two exceptions run in opposite directions.

| Item | Behaviour |
|------|-----------|
| Lakehouse | Shell-only **by default**. `enable_lakehouse_definition_publish` adds metadata and ALM settings. Even enabled, tables and stored data are **never** deployed. Shortcuts need `enable_shortcut_publish` |
| Warehouse | Shell-only **by default**. **Exception:** `enable_warehouse_definition_publish` deploys "the schema, shared queries, and any pre/post-deployment scripts from Git-exported SQL projects". Stays shell-only with a non-null creation payload or no `.sqlproj` |
| SQL Database | **Unconditionally** shell-only: "Only the item shell is deployed. The SQL database schema (DDL) must be deployed separately using a DACPAC or other tools such as dbt." (dbt-fabric 1.12.0 was current when checked) |
| KQL Database | Table data is not source controlled and may be empty after deployment |
| ML Experiment | Shell only, no definition |

Also not deployed: Notebook and Environment **Resources**. Connections are not source-controlled for DataPipeline, CopyJob, Dataflow, Airflow, MirroredDatabase, PaginatedReport and GraphQLApi, so the connection must pre-exist and its ID be substituted through parameterization. Mirrored Azure SQL databases need manual SAMI grants after deploy.

## Git Integration Limits

- **A service principal cannot automate workspace Git integration against GitHub; Azure DevOps only** (per Learn's end-to-end tutorial). Consequence for an SPN-driven pipeline: either accept a one-time manual portal Git link for a GitHub repo, use Azure DevOps for the workspace link, or skip workspace Git integration. fabric-cicd itself needs no workspace Git link (it reads a local directory), so SPN deployments from GitHub Actions work; only the link is blocked.
- **5,000-file import limit:** this is an *import* limit on the native Fabric dbt Job (`DataBuildToolJob`), not a fabric-cicd limit. Documented escape hatch: connect the project from GitHub to the dbt job for execution (or split the project). The file ceiling (import path) and the repo-root rule (GitHub-connected path) apply to mutually exclusive paths and do not co-apply. See [Git Integration](../concepts/git-integration.md).

## Authentication and Permissions

fabric-cicd docs state no required Fabric or Entra permissions. Per Learn: SPN is **Member or Admin** on each target workspace, and a Fabric admin enables "Service principals can use Fabric APIs". `Permission denied` from the Fabric API usually means the SPN lacks workspace access. Pipeline SPN also needs access to any connections the deployed items use.

## Common Mistakes

### Wrong

```python
FabricWorkspace("<guid>", "PROD", "./workspace")   # positional args: rejected
```

### Correct

```python
FabricWorkspace(workspace_id="<guid>", environment="PROD",
                repository_directory="./workspace", token_credential=cred)
```

| Mistake | Fix |
|---------|-----|
| Relying on `find_replace` for Warehouse, Eventhouse or any of the ten | Use a Variable Library |
| Assuming "Lakehouse/Warehouse deploy their DDL" or "nothing deploys DDL" | Apply the table above; Warehouse needs the flag **and** a `.sqlproj` |
| Expecting incremental deploys | Every run is a full deploy |
| Using `parameter_file_path=` from a Learn sample | Not in the published signature (falls into `**kwargs`) |
| Omitting `token_credential` | Required; no implicit fallback |
| Running orphan cleanup after a narrowed deploy | Deletes in-scope items missing from the repo |

## See Also

- [Terraform Fabric Provider](terraform-fabric-provider.md)
- [Deployment Pipelines](deployment-pipelines.md)
- [Azure DevOps Pipeline](azure-devops-pipeline.md)
- [Git Integration](../concepts/git-integration.md)
- [Environment Promotion](../concepts/environment-promotion.md)
