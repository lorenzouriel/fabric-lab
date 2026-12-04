> **MCP Validated:** 2026-12-03

# Mirroring

> **Purpose**: Zero-ETL replication of external databases into OneLake as Delta tables; what it exposes, what it costs, and when to use something else
> **Confidence**: 0.80 (several load-bearing Learn pages carry `ai-usage: ai-assisted`; see Confidence Notes)

## Overview

Mirroring continuously replicates a source into OneLake as Delta tables with no pipeline to build. Fabric runs a replicator that "immediately merges incoming changes into the target delta table"; changes can be published as fast as every 15 seconds. A mirrored table is therefore a **current-state merged replica**, not a change log. Three approaches exist: **database mirroring** (data copied), **metadata mirroring** (catalog only; data stays at source and is reached via OneLake shortcuts) and **open mirroring** (any producer writes change files to a landing zone).

## Supported Sources (Learn source table, 2026-12-03)

Status key: Learn's source table publishes "(preview)" labels (MySQL, Dremio, SharePoint List). It never states the rest are GA -- "generally available" below is an inference from label absence.

| Source | Type | Status |
|--------|------|--------|
| Azure SQL Database, Azure SQL Managed Instance, SQL Server | Database | GA |
| Azure Cosmos DB (NoSQL API only) | Database | GA |
| Azure Database for PostgreSQL | Database | GA |
| Azure Database for MySQL | Database | Preview |
| Oracle, SAP, Google BigQuery | Database | GA |
| Snowflake | Database + metadata | GA |
| SharePoint List | Database + metadata | Preview |
| Azure Databricks (Unity Catalog) | Metadata only | GA |
| Dremio catalog | Metadata only | Preview |
| Open mirrored databases | Open | GA |
| Fabric SQL database | Database, automatic, cannot be turned off | GA |

- Azure Monitor appears in a troubleshooting table but not in the source table; type and status not documented in Microsoft Learn as of 2026-12-03.
- Exact per-source GA dates: not documented in Microsoft Learn as of 2026-12-03 (blog posts only; not verified).
- **Cosmos DB for MongoDB vCore** is supported by neither mirroring (the Cosmos matrix lists "DocumentDB (vCore-based): No" and RU-based MongoDB: No) nor, per the connector pages reviewed, either Eventstream CDC connector (MongoDB CDC offers Atlas and self-managed; Azure Cosmos DB CDC is NoSQL API only). The CDC half is read from absence in the wizard options.
- Per-source limit pages for Oracle, Snowflake, SQL Server, SAP, BigQuery, PostgreSQL, MySQL, SQL MI and others were not reviewed. Limits below are **Azure SQL Database-specific unless stated**; they differ per source (for example `varchar(max)` is 1 MB for SQL sources, 2 MB for Cosmos DB).

## Per-Table Selection

Supported for Azure SQL Database at configuration time: disable **Mirror all data** and pick tables. Changeable later via **Configure replication**.

| Behaviour | Documented outcome |
|-----------|--------------------|
| Remove a table from mirroring | "no longer replicated and its data is deleted from OneLake"; re-adding implies a fresh seed |
| Source table dropped, selective mode | Mirrored table stays, monitoring shows "source table doesn't exist" until you remove it |
| Source table dropped, Mirror all data | Mirrored table is deleted too |
| More than 1,000 tables | Hard cap. With Mirror all data, the first 1,000 sorted by schema then table name win; the rest are not mirrored |
| Cosmos DB | Container-level selection |
| Views | Not replicated by core mirroring |

## Cost and CU Model

| Item | Rule |
|------|------|
| Replication compute | Free and not charged to capacity on provisioned **F2 or higher**. F0 is charged (meter values not verified here) |
| Storage | Free up to 1 TB per CU purchased (F64 = 64 TB), exclusively for mirroring; billed beyond that **or when the capacity is paused** |
| Scaling capacity down | May create a storage charge because the free allowance shrinks |
| Querying (SQL, Power BI, Spark) and direct OneLake reads | Normal consumption rates |
| Ingress | Not charged. Cross-region source to capacity incurs egress |

Wording drift: the extended-capabilities pages say flatly "storage for mirroring is free", omitting the cap and the paused exception. The overview is more complete and governs.

## Paused Capacity and Stop/Start

- A running capacity is required. Paused or deleted: mirroring stops, nothing replicates, and the mirrored item cannot be listed or accessed. Storage is still billed while paused.
- On resume, status shows Paused and you must select **Resume replication**. After a long pause mirroring "might not resume from its stopping point and reseeds data from the beginning" (releases source log space).
- **Stop/start is not a pause.** Starting mirroring "reseeds all the tables, effectively starting from scratch." Stop replication leaves OneLake files as is.
- Throttled capacity: replication continues once capacity recovers. Any DDL on a mirrored table restarts that table's snapshot.

## Change Metadata Columns (qualifier-critical)

| Mode | Change-metadata columns on the mirrored table |
|------|-----------------------------------------------|
| **Core** mirroring | None documented. Applies to **core mirroring only** |
| CDF extended capability **enabled** | Statement above is false: CDF reads add `_change_type`, `_commit_version`, `_commit_timestamp` |
| Open mirroring | `__rowMarker__` is a **landing-zone input contract**, not an output column you read |

- The core-mirroring negative is **partly absence-of-evidence**: no Learn page says "no change-metadata columns", and none states `__rowMarker__` is dropped from the target. It is inferred from merge semantics and from Microsoft selling CDF as a separate paid feature.
- `__rowMarker__` values are `0` Insert, `1` Update, `2` Delete, `4` Upsert. **There is no `3`.** Unmarked initial-load files are treated as inserts.

## CDF Extended Capability

- Optional, **paid** add-on; enabled **per mirrored database**, not per table. Available for all mirroring sources including open mirroring partners.
- Rate: **3 CU-hours** on the `DataMovementIncrementalCopy` meter, reported per mirrored database item. Learn gives no unit denominator, and the same figure is listed for Mirroring views.
- Billed for incremental replication work and user-error failures; not for idle time or system-error iterations.
- **Does not backfill**: only changes after enablement are captured. It adds `_change_data` files, so storage grows and `VACUUM` retention limits how far back you can read.
- **GA/Preview status of the CDF capability is documented nowhere.** Adversarial verification found no page stating CDF is GA (or Preview); do not assert GA.
- A **Lakehouse shortcut is required to query CDF from Spark/notebooks** (and currently Copy Job), not for all consumption. The **Mirrored Database Change Feed** connector streams CDF into Eventstream, which can "route to destinations such as Eventhouse or set up Activator alerts", with no shortcut: **Preview** (stated only on the mirroring CDF page, `ai-usage: ai-assisted`). Data pipelines have no native incremental copy from CDF.

## CDC Mutual Exclusion

**CDC-enabled Azure SQL Database cannot be mirrored.** This is a database-level limitation (whole database, matching the scope of `sys.sp_cdc_enable_db`), not table- or column-level. The Eventstream Azure SQL CDC page says the converse: "Don't enable mirroring in your Azure SQL database." Verified for Azure SQL Database only; **SQL MI and SQL Server 2025 were not checked.** Synapse Link for SQL, delayed transaction durability and a database already mirrored in another workspace also block it.

## Decision Table

| Need | Mirroring | Eventstream CDC | Copy activity |
|------|-----------|-----------------|---------------|
| Effort | No pipeline; pick tables | Configure connector and stream | Author and schedule pipeline |
| Landing shape | Delta, current state (CDF optional) | Stream; DeltaFlow is Preview and schema-associated | Whatever the sink is |
| Latency | Seconds to minutes (15 s publish floor) | Streaming | Schedule-bound |
| Row-level change history | Only with paid CDF | Yes, as events | Only via your own watermark |
| Same Azure SQL DB | Excludes CDC | Requires CDC; excludes mirroring | Neutral |
| Cost | Compute free on F2+; CDF paid | Eventstream consumption | Pipeline CU |
| Pick when | Replica, minimal ops | Event-driven, sub-minute reactions | Unsupported source, transforms, batch |

Rows beyond the exclusion and CDF facts are authors' judgement, not Learn statements. Eventstream restrictions on Lakehouse destinations are scoped to the existing (non-schema-aware) experience and are not repeated here.

## Common Mistakes

### Wrong

```text
"Mirrored tables never have change-metadata columns."
"The Lakehouse shortcut is required to consume mirrored CDF."
"Enable CDC on Azure SQL, then mirror it."
"__rowMarker__ tells me the operation on a mirrored row."
"Pausing the capacity stops mirroring cost."
```

### Correct

```text
Core mirroring documents none; with CDF enabled, read _change_type etc.
Shortcut is needed for Spark/Copy Job; Eventstream connector (Preview) needs none.
Pick one per database: CDC (Eventstream) or mirroring.
__rowMarker__ is what a producer writes into the Open Mirroring landing zone.
Paused capacity still bills mirroring storage; stop/start reseeds all tables.
```

## Confidence Notes

- Pages marked `ai-usage: ai-assisted`: Azure SQL limitations (CDC exclusion), Mirroring CDF, extended-capabilities billing (3 CU-hours), Fabric Delta CDF (column names). Claims on them are quoted but less independently corroborated.
- That a *mirrored* table's CDF read returns exactly the three columns is inferred from the generic Delta CDF page; no Mirroring page names them.
- Open mirroring partner count: not asserted (page changes frequently).

## Related

- [Shortcuts](shortcuts.md)
- [Mirroring Setup (pattern)](../patterns/mirroring-setup.md)
- [Incremental Load](../patterns/incremental-load.md)
- [Slowly Changing Dimensions](../../04-data-warehouse/patterns/slowly-changing-dimensions.md)
