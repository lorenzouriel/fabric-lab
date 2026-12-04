> **MCP Validated:** 2026-12-03

# Eventstream CDC and DeltaFlow

> **Purpose**: Choosing and configuring Fabric Eventstream database CDC connectors, DeltaFlow output, destinations and network reach
> **Confidence**: 0.70 overall (connector, F4 and network facts 0.90; change-metadata values 0.50, see Change-Metadata Contract)

## Overview

Eventstream CDC connectors read a source database's change log (Debezium-based) and emit change events. DeltaFlow (**Preview**) is an optional output transformation that flattens the nested Debezium envelope into tabular rows and manages destination tables and schemas. Enable it by choosing "Analytics-ready events & auto-updated schema" at the schema handling step; the alternative is "Raw CDC events". Several key pages carry `ai-usage: ai-assisted`; treat them as documentation claims, not product-verified behaviour.

## Connectors

Status below is read from the "(preview)" label; no page says "generally available" for an individual connector, so "no label" is an inference.

| Connector | Status in docs | DeltaFlow | Reach |
|-----------|----------------|-----------|-------|
| Azure SQL Database CDC | no Preview label | Yes (Preview) | public, or vNet injection |
| Azure SQL Managed Instance CDC | no Preview label | Yes (Preview) | public endpoint must be on, or vNet injection |
| SQL Server on VM CDC | no Preview label | Yes (Preview) | Azure VM, AWS RDS/RDS Custom, GCP Cloud SQL (not Express on AWS/GCP) |
| PostgreSQL CDC | no Preview label | Yes (Preview) | Azure, Amazon RDS/Aurora, Google Cloud SQL; publicly reachable |
| MySQL CDC | no Preview label | not documented | Azure, Amazon RDS/Aurora, Google Cloud SQL; publicly reachable |
| MongoDB CDC | no Preview label | not documented | Atlas or self-managed |
| Azure Cosmos DB CDC | no Preview label | not documented | NoSQL API only; **deletes not captured** |
| Oracle Database CDC | **Preview** | not documented | on-premises or cloud (12c+, LogMiner, ARCHIVELOG) |
| Mirrored Database Change Feed | **Preview** | **not supported** (stated) | needs change feed enabled on the mirror |

DeltaFlow connectors are exactly four (rows marked Yes). A Fabric blog reportedly claims more; blogs are secondary evidence and the docs win. MongoDB CDC does not support Git integration or deployment pipelines.

## Capacity Floor

Eventstream needs at least **F4**: "Use the Fabric eventstreams feature with at least four capacity units: F4" (a Note phrased as guidance; "requires" is a paraphrase). F2 is excluded.

## Network Reachability

- Default: the source must be publicly accessible and not behind a firewall or vNet.
- Protected network: use **streaming connector virtual network injection**, backed by a *streaming virtual network data gateway*. It is a third gateway type, not the on-premises gateway and not the Power BI vNet gateway. All eight CDC connectors on the vNet list are supported; Mirrored Database Change Feed is not on it.
- Setup: register `Microsoft.MessagingConnectors`; delegate a subnet to "Messaging Connectors"; vNet in the eventstream's region; no overlap with 10.240.0.0/16 or 10.224.0.0/12; at least 16 IPs (/27 minimum suggested); workspace identity with Network Contributor on the vNet.
- On-premises or non-Azure sources: VPN or ExpressRoute into the vNet.
- "Test connection" is not supported through a gateway.
- SQL-family and PostgreSQL connectors accept Basic authentication only.
- Source-side: Azure SQL needs `sys.sp_cdc_enable_db`; PostgreSQL needs `wal_level=logical`, `max_worker_processes >= 16`, restart, and `ALTER ROLE ... WITH REPLICATION`.
- Azure SQL: Eventstream CDC says "Don't enable mirroring"; core mirroring cannot mirror a CDC-enabled Azure SQL Database. Verified for Azure SQL Database only (not MI or SQL Server).

## Change-Metadata Contract (contested)

Microsoft publishes two incompatible vocabularies. Neither is confirmed against a live table.

| Source | Operation values | Metadata columns | Dates |
|--------|------------------|------------------|---------|
| DeltaFlow page (sole source, `ai-assisted`) | `Insert`, `Delete`, `Pre_Update`, `Post_Update` | "the five metadata columns" | 2026-03-09 |
| Four connector pages | `insert`, `update`, `delete` | "change type and timestamp" (two) | ms.date 2026-04-02 / 2026-04-03 / 2025-05-23 / 2026-06-10; republished 2026-09-29 or 2026-11-24 |

The DeltaFlow page names the five as `__dbz_operation`, `__dbz_timestamp`, `__dbz_server`, `__dbz_schema`, `__dbz_table`. Case-sensitivity is stated nowhere. By republication date (`updated_at` 2026-09-29/2026-11-24) recency favours the lowercase three-value list; by author-set `ms.date` it does **not** -- the SQL Server on VM page is still stamped 2025-05-23, nine months older than the DeltaFlow page. The five-column page is the only one naming columns at all, and the only `ai-assisted` page of the five. The `__dbz_timestamp` data type is not documented in Microsoft Learn as of 2026-12-03 (examples show ISO-8601 UTC strings).

**Practical rule:** compare case-insensitively (KQL `=~`), accept both the 3-column and 5-column shapes, and treat `Pre_Update` as a before-image to filter out. Confirm once against a live table before relying on either.

**Update ordering:** an update arrives as two rows (`Pre_Update`, `Post_Update`) sharing one timestamp, with no LSN, sequence or transaction-id column documented. A consumer cannot order an update pair, or two same-instant updates, by timestamp alone. Delivery is at-least-once, so consumers must tolerate duplicates. An initial snapshot row appears as `Insert`.

Raw mode emits the nested Debezium envelope (`op`, `ts_ms`, `before`, `after`, `source`). The full set of raw `op` values is not documented in Microsoft Learn as of 2026-12-03 (only `"op": "c"` appears); do not switch on raw `op` without live confirmation.

## Destinations

| Destination | CDC suitability |
|-------------|-----------------|
| Eventhouse | Documented target for DeltaFlow auto-table creation and schema evolution |
| Custom endpoint, derived stream | Listed in the schema-association restriction below |
| Lakehouse | **Not recommended for CDC** (durable guidance) |
| Activator | **Not** in the legacy schema-association supported set. Reaching it via a derived stream is an inference, not documented. The mirroring CDF page (`ai-assisted`) says this connector can "route to destinations such as Eventhouse or set up Activator alerts" (Preview); the connector's own page never mentions Activator |

**Durable guidance (independent of any destination list):** "using a lakehouse to receive such streaming data, such as database CDC data, isn't recommended." Reason: the Lakehouse table schema is fixed from the first record; extra columns are silently dropped and missing ones null-filled. Microsoft suggests Eventhouse with OneLake availability.

**Scoped restriction:** "only the Eventhouse, custom endpoint, and derived stream destinations support Eventstreams with associated schemas" appears only in the **existing (legacy) Eventstream experience**; each occurrence is followed by "The procedures in this section apply to the existing Eventstream experience." Under **schema-aware Eventstreams (Preview)** no destination list is published, so Lakehouse support there is not documented in Microsoft Learn as of 2026-12-03.

## Schema Evolution

DeltaFlow documents **additive** changes (new columns, new tables): it updates registered schemas and adjusts destination tables, documented for Eventhouse. Column drop, rename and type change are not documented in Microsoft Learn as of 2026-12-03. Do not edit auto-discovered schemas in the registry editor.

## Other Limits

Max message 1 MB; max retention 90 days; at-least-once delivery. No throughput figure is published.

## Decision Table

| Need | Use |
|------|-----|
| Analytics-ready CDC rows from SQL/PostgreSQL, accept Preview | DeltaFlow into Eventhouse |
| Other CDC sources (MySQL, MongoDB, Cosmos, Oracle) | Raw CDC events; parse the envelope |
| Row-level history from a mirrored database | Mirrored Database Change Feed (Preview) |
| CDC into Delta tables for batch use | Eventhouse + OneLake availability, then shortcut |

## Common Mistakes

### Wrong

```kql
T | where __dbz_operation == "Insert"   // assumes case is literal
```

### Correct

```kql
T | where __dbz_operation =~ "insert" and __dbz_operation !~ "Pre_Update"
```

### Wrong

```text
"Schema-aware Eventstreams can never write to a Lakehouse"
```

### Correct

```text
Legacy experience: Eventhouse/custom endpoint/derived stream only. Schema-aware (Preview):
undocumented. Either way, Microsoft advises against Lakehouse for CDC.
```

### Wrong

```text
Order an update pair by __dbz_timestamp
```

### Correct

```text
Drop Pre_Update; tie-break with a source-table column; dedupe for at-least-once delivery.
```

## Related

- [Eventhouse Basics](../../01-logging-monitoring/concepts/eventhouse-basics.md)
- [Activator](../../01-logging-monitoring/concepts/activator.md)
- [Shortcuts](shortcuts.md)
