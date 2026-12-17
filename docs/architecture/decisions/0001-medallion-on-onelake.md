# 0001. Medallion architecture on OneLake

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §1.3, §3, §7–9, §19

## Context

55 datasets from PostgreSQL, SQL Server, MongoDB, files and OpenTelemetry must be kept in
their original form, reconciled across systems and served as dimensional models.

## Decision

All data is stored in OneLake, in three layers. The three live in the same workspace in each
environment ([0009](0009-environments-and-promotion.md)).

| Layer | Fabric item | Language |
|---|---|---|
| Bronze | Lakehouse | PySpark / Spark SQL |
| Silver | Lakehouse | PySpark / Spark SQL |
| Gold | Warehouse | T-SQL |

Telemetry lands in an Eventhouse, with history in the Lakehouse
([0002](0002-separate-batch-and-streaming-paths.md)). Eventhouse data appears in OneLake only
when OneLake availability is turned on.

## Alternatives considered

- **Gold in a Lakehouse:** one engine, but Gold loads need T-SQL writes and multi-table
  transactions, which the Lakehouse SQL analytics endpoint does not offer for table data.
- **Two layers (raw and modelled):** leaves cross-source reconciliation with no home, so it
  would be repeated inside each mart.

## Consequences

- Raw data can be reprocessed without reading the sources again.
- Two transformation languages must be maintained.
- Gold reads Silver directly by three-part name. A load must first refresh the Silver SQL
  analytics endpoint metadata, or it can miss recent rows.
- Raw telemetry is not copied into the Warehouse. Gold holds aggregates only (PRD §10.7).
