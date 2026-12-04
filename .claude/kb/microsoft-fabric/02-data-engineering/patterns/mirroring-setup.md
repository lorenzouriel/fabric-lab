> **MCP Validated:** 2026-12-03

# Mirroring Setup with Change Data Feed

> **Purpose**: End-to-end procedure to mirror an Azure SQL Database, enable the paid change data feed (CDF), expose it through a Lakehouse shortcut and read row-level changes from PySpark
> **Confidence**: 0.75 (CDF pages are `ai-usage: ai-assisted`; the three CDF columns are documented on the generic Fabric Delta CDF page, not on a Mirroring page)

## Overview

Core mirroring gives a merged current-state replica with no change-metadata columns. The CDF extended capability adds row-level change records readable through Delta `readChangeFeed`. This pattern covers Azure SQL Database as the source. Concepts, costs and limits are in [Mirroring](../concepts/mirroring.md).

## When to Use

- You need inserts, updates and deletes as rows (for history building or incremental downstream loads) from a mirrored source, and can pay the CDF add-on (3 CU-hours rate; unit denominator undocumented).
- You read from Spark/notebooks. For Eventstream, Eventhouse or Activator routing use the Mirrored Database Change Feed connector (Preview) instead; it needs no shortcut.
- Skip CDF if a current-state replica suffices. Skip mirroring if you must enable CDC on the same Azure SQL database (they are mutually exclusive).

## Implementation

### Step 1: Prerequisites

| Requirement | Detail |
|-------------|--------|
| Capacity | Running Fabric capacity (F2 or higher, or trial) |
| Workspace role | Admin or Member |
| Tenant settings | "Service principals can call Fabric public APIs" and "Users can access data stored in OneLake with apps external to Fabric" |
| Source type | Writable primary Azure SQL Database; same Entra tenant as the workspace |
| Server identity | SAMI or UAMI enabled and set as the server's **primary** identity (UAMI is preview) |
| Source permissions | `SELECT`, `ALTER ANY EXTERNAL MIRROR`, `VIEW DATABASE PERFORMANCE STATE`, `VIEW DATABASE SECURITY STATE`. Entra server principals are **preview** for Azure SQL Database |
| Other blockers | Delayed transaction durability enabled; Synapse Link for SQL; already mirrored in another workspace |

```sql
-- Documented on Learn (azure-sql-database-tutorial, ms.date 2026-10-08).
-- Step 1, in [master] -- SQL auth, or FROM EXTERNAL PROVIDER for Entra/SPN/workspace identity:
CREATE LOGIN [fabric_login] WITH PASSWORD = '<strong password>';
-- CREATE LOGIN [bob@contoso.com] FROM EXTERNAL PROVIDER;

-- Step 2, in the user database to be mirrored:
CREATE USER [fabric_user] FOR LOGIN [fabric_login];
GRANT SELECT, ALTER ANY EXTERNAL MIRROR, VIEW DATABASE PERFORMANCE STATE, VIEW DATABASE SECURITY STATE TO [fabric_user];
```

### Step 2: CDC mutual-exclusion check (do this first)

CDC-enabled Azure SQL Database cannot be mirrored, a whole-database rule. Confirm CDC is off before creating the mirror and do not run CDC scripts (for example `sys.sp_cdc_enable_db`) against a mirrored database. Verified for Azure SQL Database only; SQL MI and SQL Server 2025 not checked.

```sql
-- sys.databases.is_cdc_enabled: bit, "1 = Database is enabled for change data
-- capture" (sys.databases catalog view, ms.date 2026-04-27; in scope for Azure SQL DB).
SELECT name, is_cdc_enabled FROM sys.databases WHERE name = DB_NAME();
```

### Step 3: Create the mirror and select tables

1. In the workspace, create a mirrored database for Azure SQL Database and connect with the principal above.
2. On **Configure mirroring**, turn **Mirror all data** off and tick individual tables (maximum 1,000; with Mirror all data the first 1,000 alphabetically win and the rest are silently not mirrored).
3. Start mirroring and wait for tables to reach running status.
4. Change the selection later with **Configure replication**. Removing a table deletes its data from OneLake; re-adding means a new seed.

Excluded by core mirroring: views, tables with `json`/`vector` columns, clustered columnstore, temporal/ledger history, Always Encrypted, in-memory, graph and external tables. A DDL change reseeds that table; `SWITCH PARTITION` and `ALTER PRIMARY KEY` are disallowed.

### Step 4: Enable CDF **before** changes you need

CDF does not backfill. Enable it before the workload whose history you need starts writing.

- Portal: mirrored database settings (gear), **Delta table management**, tick **Enable delta change data feed**. It is per mirrored database, not per table.
- API: call `POST .../mirroredDatabases/{id}/getDefinition`, decode the Base64 `mirroring.json`, add the property below under `target.typeProperties`, re-encode and `POST .../updateDefinition` (URL prefix elided in the notes).

```json
{"defaultSchema": "dbo", "format": "Delta", "enableDeltaChangeDataFeed": true, "retentionInDays": 1}
```

Billing begins at the mirror level (tables and any views together, one unified charge).

### Step 5: Create the Lakehouse shortcut

A Lakehouse shortcut is required to query CDF from Spark/notebooks; you cannot query CDF directly from the mirrored database item.

1. In a Lakehouse (same or another workspace): **Get data**, **New shortcut**, **Microsoft OneLake**.
2. Pick the mirrored database, tick the tables, **Next**, **Create**.
3. Wait up to a minute for Table API recognition. Shortcut names cannot contain spaces (not recognised as Delta), `%`, `+` or non-Latin characters; Tables-folder shortcuts sit at the top level only.

### Step 6: Read CDF from PySpark

```python
LAKEHOUSE, TABLE = "<lakehouse_name>", "<table_name>"

changes = (
    spark.read.format("delta")
    .option("readChangeFeed", "true")
    .option("startingVersion", 0)          # or startingTimestamp / endingTimestamp
    .table(f"{LAKEHOUSE}.{TABLE}")
)
changes.printSchema()   # confirm _change_type, _commit_version, _commit_timestamp are present

# Drop before-images; keep inserts, after-images, deletes
current_view = changes.filter("_change_type != 'update_preimage'")
current_view.select("_change_type", "_commit_version", "_commit_timestamp", "*").show(20)
```

SQL equivalent: `SELECT * FROM table_changes('<lakehouse_name>.<table_name>', 0)`.

| Column | Documented meaning |
|--------|--------------------|
| `_change_type` | `insert`, `update_preimage`, `update_postimage`, `delete` |
| `_commit_version` | "The Delta table version where the change was committed" |
| `_commit_timestamp` | "The commit timestamp for that table version" |

`UPDATE` and `MERGE` emit both preimage and postimage; `OPTIMIZE`/`REORG` emit nothing. **`_commit_version` is documented only as the Delta table version of the commit.** Docs do not state it is monotonic, increasing or gap-free; validate any ordering or high-water-mark logic empirically.

### Step 7: Verify

```python
from pyspark.sql import functions as F

changes.groupBy("_change_type").count().show()
changes.agg(F.min("_commit_version"), F.max("_commit_version"),
            F.max("_commit_timestamp")).show()

# Make a known source change (UPDATE one row), wait for replication, re-read
# from the last version you saw, and expect one update_preimage + one update_postimage.
last_seen = changes.agg(F.max("_commit_version")).first()[0]
(spark.read.format("delta").option("readChangeFeed", "true")
    .option("startingVersion", last_seen + 1)
    .table(f"{LAKEHOUSE}.{TABLE}").groupBy("_change_type").count().show())
```

Pass criteria: schema shows the three columns, the test update yields a pre/post pair, and rows changed before Step 4 are absent (no backfill). If the columns are missing, CDF may not be enabled or the table name is wrong; whether the read on a mirrored table returns exactly these three columns is inferred, not documented on a Mirroring page.

## Configuration

| Setting | Where | Notes |
|---------|-------|-------|
| `enableDeltaChangeDataFeed` | `target.typeProperties` in `mirroring.json` | Per mirrored database |
| `retentionInDays` | Same; or Delta table management | Vacuum retention: 1 day for mirrors created from the portal after mid-June 2025, 7 days for older ones |
| Mirror all data | Configure mirroring | Off for per-table selection |
| Throttling | Platform | 1 TB of change data per mirrored database per day, then throttled |

## Common Mistakes

| Wrong | Correct |
|-------|---------|
| Enabling CDC on the source "to feed" mirroring | CDC blocks mirroring on Azure SQL Database; mirroring does not use it |
| Querying CDF from the mirrored item | Query through a Lakehouse shortcut, or use the Eventstream connector (Preview) |
| Enabling CDF after the data of interest changed | Enable first; there is no backfill |
| Treating `update_preimage` as a version | Filter it out before building versions |
| Assuming `_commit_version` ordering from docs | Not documented as monotonic or gap-free; verify |
| Expecting `__rowMarker__` in output | It is an Open Mirroring input column only |
| Assuming pausing capacity removes cost | Mirroring storage still bills; stop/start reseeds every table |

## See Also

- [Mirroring (concept)](../concepts/mirroring.md)
- [Shortcuts](../concepts/shortcuts.md)
- [Incremental Load](incremental-load.md)
- [Slowly Changing Dimensions](../../04-data-warehouse/patterns/slowly-changing-dimensions.md)
