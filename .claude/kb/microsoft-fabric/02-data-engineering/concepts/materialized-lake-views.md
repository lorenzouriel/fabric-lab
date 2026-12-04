> **MCP Validated:** 2026-12-03

# Materialized Lake Views

> **Purpose**: What a Fabric materialized lake view (MLV) is, how declarative refresh works, its documented limits, and when to choose it over a notebook or dbt
> **Confidence**: 0.85 (all limits from Microsoft Learn, but both load-bearing MLV pages carry `ai-usage: ai-assisted`; GA label for the feature as a whole is not clearly stated, see Status; MLV-vs-dbt guidance is authors' judgement)

## Overview

An MLV is a Spark SQL `SELECT` that Fabric persists "as a Delta table in your lakehouse" and keeps fresh by itself. Once materialized it "acts like a standard lakehouse table in terms of storage, access patterns, and security". Fabric derives the dependency graph (lineage) from the definitions and refreshes upstream views before downstream ones, so you do not write orchestration.

## Status (read before citing GA)

| Item | Position |
|------|----------|
| Learn What's-new | `September 2026 \| Materialized lake views (Generally Available)` |
| Community claim of a **March 2026** GA | **Unverified.** Both originating blog URLs return HTTP 403 and no Microsoft page showing a March row could be read. Do not cite a blog as authoritative |
| Preview banner on core docs | None on the overview page |
| Current status label on the overview page | Not clearly stated; the only dated GA marker is the What's-new row |
| Still **Preview** (named by Learn) | PySpark authoring, `REFRESH_HINT`, event-triggered refresh, Refresh Materialized Lake View activity in Data Factory pipelines |

## What It Is (and Is Not)

| Compared with | Difference |
|---------------|-----------|
| Plain view | An MLV's result is persisted (materialized) as Delta and refreshed on a schedule or on demand. The plain-view side is the general SQL meaning, not restated in the verified notes |
| Delta table you write | No `INSERT`/`UPDATE`/`DELETE` against an MLV; "data is populated only by the `SELECT` query in the definition". No time-travel in the defining query |
| Notebook-built table | Refresh order, retries and constraint checks are managed by Fabric. Learn: "don't orchestrate their refresh from a notebook" |

## Where MLVs Live

- **Lakehouse only**, with **lakehouse schemas enabled** (prerequisite); Contributor or higher on the workspace.
- Authoring is **Spark SQL** (quickstart: New > New notebook > Create with Spark SQL) or PySpark (Preview). It is not a Warehouse or T-SQL surface.
- Identifier can be `workspace.lakehouse.schema.name`; names are lowercased; all-uppercase schema names are unsupported.
- **Warehouse source:** "you must create a table shortcut in your lakehouse" first.
- Lineage treats **all shortcuts as source entities**: it will not trace through a shortcut into the source item.
- Whether T-SQL reads of an MLV through the SQL analytics endpoint behave like any lakehouse table is not established in the verified notes.

```sql
CREATE SCHEMA IF NOT EXISTS silver;

CREATE MATERIALIZED LAKE VIEW IF NOT EXISTS silver.cleaned_order_data
(
    CONSTRAINT positive_qty CHECK (quantity > 0) ON MISMATCH DROP
)
AS
SELECT o.order_id, o.order_date, o.product_id, p.product_name,
       o.quantity, o.quantity * p.price AS revenue
FROM bronze.orders o
JOIN bronze.products p ON o.product_id = p.product_id;
```

Grammar also allows `OR REPLACE` (`CREATE OR REPLACE` is the documented way to update a view), `PARTITIONED BY`, `COMMENT`, `TBLPROPERTIES`, a `REFRESH_HINT` block, and `USING OneLake_Files` file ingestion with `OPTIONS`/`schema_mode`/`refresh_mode`. Related statements: `SHOW MATERIALIZED LAKE VIEWS <IN|FROM> <schema>`, `SHOW CREATE`, `ALTER ... RENAME TO`, `DROP`, `REFRESH MATERIALIZED LAKE VIEW <name> FULL`.

## Dependency-Ordered Refresh and Lineage

- A scheduled run "refreshes views in dependency order, so downstream views always read fresh data from their upstream views". Independent branches run in parallel.
- **Standard lineage:** current lakehouse plus one level of cross-lakehouse parents. **Extended lineage:** full recursive chain across lakehouses, including other workspaces.
- Extended lineage needs read access upstream; an inaccessible dependency shows as a **faulted node** and "the lineage refresh won't run".
- "Since when" cross-workspace lineage exists: not documented in Microsoft Learn as of 2026-12-03.

| Trigger | Status |
|---------|--------|
| Time-based schedule (minute to monthly) | GA; **5-minute minimum effective interval** |
| On demand (UI, three ad-hoc lineage modes) | Documented |
| REST job type `RefreshMaterializedLakeViews` on the Lakehouse | Documented |
| Event-triggered (OneLake or Notebook/Pipeline job events) | **Preview**; depends on auto-created "FMLV Refresh" Notebook and Activator items; no private link |
| Data Factory refresh activity | **Preview**; refreshes all MLVs in the lakehouse, no per-MLV selection |

Run rules: a run fails after **24 hours**; a refresh that starts while another is in progress is **skipped**; failure e-mail is available **only for time-based schedules**.

## Refresh Strategy and Limits

Per run Fabric picks no refresh, incremental, or full.

| Rule | Detail |
|------|--------|
| CDF required for incremental | `delta.enableChangeDataFeed=true` on **all** source tables; otherwise only no-refresh or full |
| Updates/deletes in sources | Incremental only with a row-identity `REFRESH_HINT` (Preview); else full |
| Always full | PySpark-defined MLVs; non-Delta source tables |
| Incremental SQL subset | Deterministic expressions only; **no `DISTINCT`, no window functions**, no `rand()`/`uuid()`/`current_timestamp()` |
| Joins | Outer/semi/anti joins stay incremental only while the opposite-side table is unchanged |
| Unsupported construct | Does not block creation; it forces full refresh |

Hard limits: no DML, no time travel, **no UDFs**, no temporary views as sources, session-level `spark.conf.set` not applied on scheduled refresh (set at lakehouse or workspace level), file ingestion CSV/Parquet only with no spaces in paths. Do not alter the `_mlv_system` schema.

**Constraints:** `CONSTRAINT <n> CHECK (<expr>) ON MISMATCH DROP | FAIL`; `DROP` silently removes the row, `FAIL` stops the refresh; **default is `FAIL`**. Only deterministic built-in functions are allowed in constraints.

## MLV vs Notebook vs dbt

| Reach for | When |
|-----------|------|
| **MLV** | Microsoft's fit list: medallion bronze-silver-gold defined in SQL, frequent aggregations, complex joins, uniform quality rules, reporting datasets |
| **Spark notebook** | Microsoft: non-SQL logic (ML inference, API calls, complex Python), one-off queries. Also anything needing UDFs or DML |
| **Real-Time Intelligence** | Microsoft: not MLVs for sub-second streaming |
| **dbt model** | **No Microsoft page compares MLV to dbt** (not documented in Microsoft Learn as of 2026-12-03). Authors' judgement: choose dbt for Warehouse targets, tests, or multi-engine projects; MLV buys declarative lineage ordering and built-in constraints at the cost of the limits above |

dbt job in Fabric Data Factory is listed GA (September 2026) in What's new.

## Common Mistakes

### Wrong

```text
Scheduling a notebook to refresh each MLV in turn, or assuming incremental refresh
without enabling change data feed on every source table.
```

### Correct

```text
Rely on lineage plus one schedule; set delta.enableChangeDataFeed=true on sources;
expect full refresh for DISTINCT, window functions, PySpark definitions, non-Delta sources.
```

Also wrong: citing a March 2026 GA date from a blog; pointing an MLV directly at a Warehouse table (create a shortcut first).

## Related

- [Lakehouse](lakehouse.md)
- [Shortcuts](shortcuts.md)
- [Spark Notebooks](spark-notebooks.md)
- [dbt on Fabric](../patterns/dbt-on-fabric.md)
- [Medallion on Fabric](../../03-architecture-patterns/patterns/medallion-fabric.md)
- [Lakehouse vs Warehouse](../../03-architecture-patterns/patterns/lakehouse-vs-warehouse.md)
