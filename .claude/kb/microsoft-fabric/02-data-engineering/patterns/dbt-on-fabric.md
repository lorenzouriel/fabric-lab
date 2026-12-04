> **MCP Validated:** 2026-12-03

# dbt on Fabric

> **Purpose**: Choosing and configuring dbt adapters for Fabric Warehouse and Lakehouse, running dbt natively or externally, and guarding integrity the Warehouse does not enforce
> **Confidence**: 0.85 (adapter source, PyPI and Learn dbt Job pages are authoritative; `dbt-fabricspark` profile keys, several Warehouse limits and the dbt-core-layer "one adapter per run" rest on dbt Labs docs or inference and are labelled)

## Overview

Fabric has two dbt adapters, one per engine, and a native **dbt Job** item in Data Factory (stated GA on Learn; dbt Fusion 2.0.0 inside it is Preview, Warehouse and Snowflake only). Three traps dominate: Learn's `profiles.yml` example is stale, the dbt Job's project-location rules depend on the Git provider, and Warehouse keys are not enforced.

## When to Use

| Situation | Choice |
|-----------|--------|
| T-SQL transformations into a Warehouse | `dbt-fabric` |
| Spark transformations into a Lakehouse | `dbt-fabricspark` |
| Declarative SQL-only lakehouse chain, no dbt tests | consider [MLVs](../concepts/materialized-lake-views.md) (authors' judgement; no Microsoft comparison exists) |
| Scheduled run inside Fabric, no CI runner | native dbt Job |
| Fusion, custom runtime, or full control of versions | external runner (CI, Airflow Job) |

Engine trade-offs: [Lakehouse vs Warehouse](../../03-architecture-patterns/patterns/lakehouse-vs-warehouse.md).

## Implementation

### Adapter split

| | `dbt-fabric` | `dbt-fabricspark` |
|---|---|---|
| Target | Warehouse (T-SQL) | Lakehouse (Spark, via Livy API) |
| Profile `type` | `fabric` | `fabricspark` |
| Latest on PyPI (2026-12-03) | 1.12.0 (needs dbt-core >= 1.12) | 1.13.14 (dbt-core >= 1.8.0) |
| In dbt Job runtime V1.0 | 1.10.0 (dbt-core 1.11, Python 3.12) | 1.12.2 |
| Unsupported | read-only SQL analytics endpoint | Warehouse |

The Job runtime **lags PyPI**; a project that works locally on 1.12.0 may meet the older adapter in the native job.

### One adapter per run

Documented at the dbt-core layer: a profile "consists of _targets_"; the selected `target` "must be one of the targets you define in your profile" and "specifies the type of warehouse you are connecting to" -- one profile, one target, one `type`. The native dbt Job matches: "The **Change adapter** control in **Adapter settings** lets you change the adapter and connection used by the dbt Job" (singular, one control per job item). Consequence for a project that spans Lakehouse and Warehouse: use **two dbt projects (or two profiles and two invocations)**, and two job items. A Warehouse model may still read Lakehouse data via shortcuts or three-part names; reading across targets is not one run writing to both.

### Working `profiles.yml` (dbt-fabric 1.12.x, Warehouse)

**Learn's own example is stale and will fail.** `/fabric/data-warehouse/tutorial-setup-dbt` (`ms.date` 2024-09-04) tells you to install ODBC Driver 18, set `driver: ODBC Driver 18 for SQL Server`, and put the **SQL analytics endpoint** in `host`. The dbt-fabric **1.10+ series** uses the **bundled `mssql-python` driver**: there is **no ODBC install and no `driver:` key** (no `driver` or `port` field in the credentials class). The SQL analytics endpoint is **read-only**, so it is unsupported for dbt -- dbt Labs: "SQL analytics endpoints are read-only and so are not appropriate for Transformation workloads, use a Warehouse instead." This is a documented limitation, **not an adapter-side guard**: v1.12.0 contains no analytics-endpoint check and fails at write time, not at connect time. `host` must be the **Warehouse** connection-string host. (docs.getdbt.com's Fabric page is equally stale -- it still documents `driver`, `port: 1433` and ODBC Driver 18.)

```yaml
my_project:
  target: dev
  outputs:
    dev:
      type: fabric
      authentication: CLI            # default is ActiveDirectoryDefault; CLI per Learn and dbt Labs
      host: <warehouse-connection-string-host>   # Warehouse endpoint, NOT the analytics endpoint
      database: <warehouse-name>
      schema: dbo
      threads: 4
    prod:
      type: fabric
      authentication: ServicePrincipal           # -> ActiveDirectoryServicePrincipal
      tenant_id: "{{ env_var('AZURE_TENANT_ID') }}"
      client_id: "{{ env_var('AZURE_CLIENT_ID') }}"
      client_secret: "{{ env_var('AZURE_CLIENT_SECRET') }}"
      workspace_id: "<workspace-guid>"           # alternative to host
      database: <warehouse-name>
      schema: dbo
      threads: 4
      query_timeout: 30
```

- Required: `database`, `schema`. "Either `host` or `workspace_id` must be provided"; with `workspace_id` the adapter calls the Fabric API for the connection string. `server` is an alias for `host`.
- Adapter-source auth modes dbt Labs does not document: `token_credential` (needs `credential_class`) and `workload_identity`. Managed Identity "is not supported at this time" (dbt Labs).
- The identity must be a Fabric **workspace admin** for database-level work (dbt Labs).

### `dbt-fabricspark` profile (community tier)

Keys come from docs.getdbt.com only. **Re-verify against `microsoft/dbt-fabricspark` source before copying.** Within Livy submission, only `session-jobs` mode is supported; the adapter also offers `method: session` (in-process PySpark) and `livy_mode: local`.

```yaml
my_project:
  target: dev
  outputs:
    dev:
      type: fabricspark
      method: livy
      endpoint: https://api.fabric.microsoft.com/v1
      workspaceid: <WORKSPACE_ID>
      lakehouseid: <LAKEHOUSE_ID>
      lakehouse: <LAKEHOUSE_NAME>
      schema: <SCHEMA_NAME>
      threads: 1
      authentication: CLI            # CLI | SPN | fabric_notebook | token_credential
```

### Native dbt Job: where `dbt_project.yml` must live

The rule is **path-specific**. Do not state "must be at repo root" without "for GitHub".

| Path | `dbt_project.yml` location | Auth | Source `ms.date` |
|------|---------------------------|------|------------------|
| **GitHub-connected run** | **Repository root.** "Fabric doesn't currently support dbt projects located in a subdirectory"; no subdirectory setting documented | **Classic PAT only** | 04/20/2026 (run page), 08/19/2026 (overview) |
| **Azure DevOps** | **Any folder.** "Point the dbt Job to the folder that holds `dbt_project.yml`. One repository can hold several dbt projects." Set via **Folder path** (blank = repo root) | Entra ID / service principal | 11/16/2026 |

So a monorepo with a nested dbt project **can** use the native job, via Azure DevOps. On the ADO path you cannot edit project files inside Fabric.

**5,000-file limit.** "You can't currently import dbt projects with more than 5,000 files." It is an **import** limit. Its documented escape hatch is the **GitHub-connected run path** ("or split it into smaller projects"). It and the root-folder rule belong to **mutually exclusive paths and never co-apply**; neither ADO page mentions a file limit.

Other dbt Job notes: no build caching; `dbt docs generate` writes artifacts to OneLake but Fabric does not render them; triggers are schedule, manual, or the dbt job activity in a pipeline; Warehouse auth is Microsoft Entra (OAuth); workspace Contributor or higher plus read/write on the target. `fabric-cicd` deploys it as `DataBuildToolJob` (since v1.1.0); no Terraform provider resource for it exists at v1.15.1.

### Warehouse keys are `NOT ENFORCED`: assert them with a test

Warehouse PRIMARY KEY and UNIQUE are `NONCLUSTERED NOT ENFORCED`; FOREIGN KEY is `NOT ENFORCED` and must reference the same database. Per the adapter README the Warehouse "does not enforce those keys during subsequent DML". **The engine will not reject an orphan row**, so referential integrity needs a test. Declared `NOT NULL` in an enforced model contract is the only constraint dbt Labs says is checked at build time.

```sql
-- tests/assert_no_orphan_fk.sql  (singular test: any returned row = failure)
select f.customer_key
from {{ ref('fct_orders') }} as f
left join {{ ref('dim_customer') }} as d
  on f.customer_key = d.customer_key
where f.customer_key is not null
  and d.customer_key is null
```

Use the same shape for uniqueness: `select key from {{ ref('m') }} group by key having count(*) > 1`. dbt's built-in `unique` and `relationships` generic tests compile to plain ANSI SQL valid on T-SQL, and dbt-fabric deliberately does not override them -- it overrides only `accepted_values`, for a documented T-SQL boolean-literal issue, and supplies the T-SQL `top (n)` wrapper via `fabric__get_test_sql`. Residual gap: no primary page asserts this in words, and dbt-fabric's generic-test CI class exercises only `not_null`. The singular tests above stay useful where you need custom failure semantics.

## Configuration

| Setting | Guidance |
|---------|----------|
| `threads` | 4 (4 to 8) for 500+ models or concurrent runs; Fabric DDL holds catalog locks |
| `query_timeout` | 30 recommended in the same case (adapter default 86400 s) |
| `flags: cache_selected_only: true` | In `dbt_project.yml` (or `--no-populate-cache`), same case |
| Incremental default | `merge` (since 1.9.7, dbt Labs); also `append`, `delete+insert`, `microbatch` |
| Materializations | `table` (default), `view`, `table_clone` |
| Seeds | 400-row batches (dbt Labs) |

## Known Limits (Warehouse)

- **Ephemeral models unsupported** (no nested CTEs); `indexes` config ignored; `check` constraints unsupported (all dbt Labs).
- Grants with auto Entra provisioning unsupported (dbt Labs).
- `dbt snapshot` **is** supported on the Warehouse adapter: dbt-fabric ships a full snapshot materialization (`macros/materializations/snapshots/`) and dbt Labs documents one caveat -- "Columns in source tables can not have any constraints. If, for example, any column has a `NOT NULL` constraint, an error will be thrown." Not to be confused with Fabric's own "Warehouse snapshots" (point-in-time copies), a different feature.
- Packages are partial: `dbt_utils` 1.4.1 has Fabric overrides per Microsoft's README (dbt Labs says "not supported"; Microsoft wins); regex-based package tests are not covered; `dbt_artifacts` needs a patch.
- Seven Learn pages used here carry `ai-usage: ai-assisted` (`dbt-job-overview`, `dbt-run-github`, `dbt-run-azure-devops`, `dbt-job-sample-tutorial`, `dbt-v2-public-preview`, `common-dbt-job-patterns`, `whats-new`); weigh their claims accordingly.

## Common Mistakes

### Wrong

```yaml
# copied from Learn's tutorial
driver: ODBC Driver 18 for SQL Server
host: <your SQL analytics endpoint>
```

### Correct

```yaml
# dbt-fabric 1.12.x: no driver key; Warehouse host or workspace_id
host: <warehouse-connection-string-host>
```

Also wrong: one project mixing `fabric` and `fabricspark` outputs in a single run; asserting "the dbt Job needs the repo root" for Azure DevOps; stacking the 5,000-file limit on the root-folder rule; trusting declared FKs to block orphans.

## See Also

- [Materialized Lake Views](../concepts/materialized-lake-views.md)
- [Lakehouse vs Warehouse](../../03-architecture-patterns/patterns/lakehouse-vs-warehouse.md)
- [Medallion on Fabric](../../03-architecture-patterns/patterns/medallion-fabric.md)
- [Warehouse Basics](../../04-data-warehouse/concepts/warehouse-basics.md)
- [Incremental Load](incremental-load.md)
