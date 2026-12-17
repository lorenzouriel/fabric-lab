# 0004. Bronze preserves source values

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §7

## Context

Reprocessing, audit and reconciliation need the data as the source held it.

## Decision

- No business transformation in Bronze.

**Load rule: append only**

- Every load adds rows tagged with `_batch_id`. Earlier rows are not updated or deleted.
- Database loads add only rows that are new or changed by key
  ([0013](0013-database-extraction-strategy.md)).
- A rerun replaces only the rows of its own batch.
- File sources load only when the file changes.
- Silver selects the current version of each record.

**Fidelity by source**

| Source | What Bronze keeps |
|---|---|
| Relational databases | Typed Delta tables with the source types. Text only where Delta cannot hold the value exactly |
| MongoDB | Each whole document as a JSON string, nesting included |
| CSV, XLSX | The original file in the Lakehouse `Files` area, and a table loaded from it with text columns |
| Parquet | The original file in `Files`, and the table loaded from it |
| Telemetry | The original payload |

- The first load of each database table compares source and Bronze values to find columns that
  need the text fallback, such as decimals beyond 38 digits.
- The time zone of each database is recorded. Silver converts timestamps to UTC.

**Metadata columns**

- Batch tables carry `_source_system`, `_source_schema`, `_source_table`,
  `_ingestion_timestamp`, `_batch_id`, `_source_file`, `_record_hash`, `_operation_type`.
- Telemetry arrives as a stream with no batch or source file. It requires `_source_system`,
  `_ingestion_timestamp` and the payload. Silver computes the record hash and removes
  duplicates.
- `_record_hash` covers source values only, never the `_` columns.
- The `_` column prefix is reserved for platform metadata.

**Erasure**

Deleting or anonymising personal data on a valid privacy request is an allowed exception to
append only. It covers the tables and the original files. The procedure is still to be written.

Telemetry retention deletes are the other exception ([0018](0018-telemetry-retention.md)).

## Alternatives considered

- **Merge on primary key:** one current row per record, but earlier values are lost.
- **Landing Parquet files before the table, for databases:** mostly duplicates what
  append-only Bronze already keeps.
- **All database columns as text:** discards types the source already enforces.
- **Light cleansing on load:** errors in the cleansing logic would become unrecoverable.
- **Lineage kept only in execution logs:** a row could not be traced to its batch.

## Consequences

- Bronze grows with every load, most for tables loaded in full. Retention periods are open
  ([0021](0021-retention-and-slas.md)).
- Bronze contains source defects and sensitive values. Its access must be restricted
  ([0010](0010-security-model.md)).
- Anything reading Bronze must not assume one row per key.
