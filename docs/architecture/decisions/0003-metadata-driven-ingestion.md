# 0003. Metadata-driven batch ingestion

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §6, §15.2

## Context

One pipeline per table would mean dozens of near-identical pipelines that drift apart.

## Decision

- A parent pipeline reads the ingestion registry and calls **one reusable child pipeline per
  source type**, never one per table.
- The registry is `fabric/ingestion/metadata/ingestion_config.csv`, deployed to
  `metadata.ingestion_config` in `RCD_OPERATIONS`, a **Fabric SQL database** in the workspace.
  Onboarding a table means adding a row.
- `RCD_OPERATIONS` also holds watermarks (`table_watermarks`) and run history (PRD §15.2).
- Watermarks are runtime state owned by the pipelines. The registry has no watermark value
  column, so deploying configuration cannot reset progress.
- The registry holds no credentials or endpoints.
- Composite primary keys are written as `column|column`.
- A row stays `is_active = false` until its schema, primary key and watermark column have been
  checked against the source.
- `tests/ingestion/validate_registry.py` checks the registry without Fabric access.

## Alternatives considered

- **One pipeline per table:** simple to read, expensive to change.
- **A single generic pipeline for all source types:** connector differences turn it into
  nested branching.
- **Control tables in a Lakehouse:** its SQL analytics endpoint is read-only, so every update
  goes through Spark, and parallel writes can conflict.
- **Control tables in the Warehouse:** write conflicts are detected per table, so parallel
  watermark updates can fail even on different rows.

## Consequences

- Registry errors affect many tables at once, so the validator should run on every pull
  request.
- One more item that uses capacity.
- fabric-cicd deploys only an empty SQL database. Table definitions and the registry load need
  their own deployment step ([0009](0009-environments-and-promotion.md)).
