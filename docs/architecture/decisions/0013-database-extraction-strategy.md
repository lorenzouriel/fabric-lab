# 0013. Database extraction strategy

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §6.2, §20.2

## Context

The sources are self-hosted containers with no reliable change column. Only `leads` has
`updated_at`, primary keys are random UUIDs, and streamed rows are dated randomly within the
last 60 days. The data generator that fills them will not be changed.

## Decision

Pipelines for all database sources, with two methods.

| Tables | `load_strategy` | Extract | Append to Bronze |
|---|---|---|---|
| Dimensions | `full` | The whole table | Rows whose key is new or changed |
| Facts | `incremental` | Rows dated within the last 60 days before the last successful run | Rows whose key is new or changed |

- "Changed" means the `_record_hash` differs from the latest Bronze row with the same key.
- The first load of every table is a full read.
- The date column is the registry's `watermark_column`. `order_items` has no date and uses the
  date of its order.
- The dimensions are `customers`, `products`, `employees`, `suppliers`, `stores`, `warehouses`,
  `campaigns`, `social_accounts` and `influencer_partnerships`.

## Alternatives considered

- **Change data capture:** Fabric's Copy job does not offer it for PostgreSQL or MongoDB.
- **Mirroring:** does not fit the hosting. SQL Server Mirroring
  [does not support Linux or Azure VMs](https://learn.microsoft.com/en-us/fabric/mirroring/sql-server-limitations),
  and PostgreSQL Mirroring is documented for
  [Azure Database for PostgreSQL](https://learn.microsoft.com/en-us/fabric/mirroring/azure-database-postgresql).
- **A change column added at the source:** needs changes to the generator.
- **PostgreSQL `xmin` and MongoDB `_id`:** a different mechanism for each database.

## Consequences

- A fact row inserted or updated with a date older than 60 days is missed. After a `generate`
  run, which rewrites history, reload the tables in full.
- Deletes are not captured.
- Dimension tables are read in full on every run.

## Revisit when

A source gains a reliable change column, or starts updating old rows or deleting them.
