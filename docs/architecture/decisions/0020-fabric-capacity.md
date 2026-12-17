# 0020. Fabric capacity

- **Status:** Accepted for building. The paid SKU is still open.
- **Date:** 2026-12-13
- **Source:** PRD §20.9

## Context

Spark, pipelines, Warehouse, Eventhouse and Power BI draw on capacity. The streaming path
consumes it continuously. No workload has been measured.

## Decision

Build on a Fabric trial capacity. Choose a paid SKU after the Sales slice
([0016](0016-delivery-strategy.md)) and a telemetry load test have been measured.

`capacity.sku` stays empty until then.

## Alternatives considered

- **A small paid SKU now (F2 or F4), paused when idle:** no expiry, but Spark, Warehouse and
  the Eventhouse would compete for little capacity before anything is measured.

## Consequences

- The trial expires. Choose the paid SKU before it does.
- Data agents need a paid F2 or higher capacity ([0028](0028-data-agents.md)), so they cannot
  be evaluated on the trial.
- The trial is larger than the likely paid SKU. Measure consumption in capacity units, not by
  whether things run, so the numbers carry over.
