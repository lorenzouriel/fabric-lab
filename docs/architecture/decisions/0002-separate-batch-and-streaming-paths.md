# 0002. Independent batch and streaming paths

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §1.3, §3.1, §6.3, §10

## Context

Business data tolerates micro-batches. The six OpenTelemetry datasets are continuous and have
a proposed P95 end-to-end latency below 30 seconds.

## Decision

- **Batch:** Fabric Data Factory to Bronze, on a 15-minute target configurable per table.
- **Streaming:** OpenTelemetry Collector to Eventstream, which writes the original payload to
  both the Eventhouse (live queries, dashboards, alerts) and the Bronze Lakehouse (history).
- **Telemetry Silver:** a scheduled Spark job over the Bronze history. Gold receives aggregates
  only. The latency target applies to the Eventhouse side.
- **Shared rules:** mappings that both KQL and Spark need, such as severity levels and error
  classes, are kept once in `fabric/`.
- Items of both paths live in the same workspace in each environment
  ([0009](0009-environments-and-promotion.md)).

The streaming path does not use the ingestion control table and does not run on the batch
schedule. The two paths meet in Silver and Gold. Event Hubs ([0017](0017-streaming-transport.md))
and retention ([0018](0018-telemetry-retention.md)) are still open.

## Alternatives considered

- **Micro-batch for everything:** one framework, but it cannot meet the telemetry latency.
- **Streaming for everything:** adds always-on cost and complexity to file and relational
  sources that do not need it.
- **Telemetry Silver inside the Eventhouse:** one set of rules in KQL, but part of Silver would
  live outside the Lakehouse.
- **History from Eventhouse OneLake availability:** the Eventhouse retention policy also removes
  the OneLake copy, so it is not independent history.

## Consequences

- Two sets of monitoring, error handling and replay logic.
- Telemetry in Silver and Gold is as fresh as the Spark schedule, not the Eventhouse.
- Streaming, Spark and Warehouse loads share the environment's capacity. Sizing
  ([0020](0020-fabric-capacity.md)) must test them together.
- The ingestion registry lists all 55 datasets as inventory. Batch pipelines must skip the
  telemetry rows (`load_strategy = streaming`, `target_layer = eventhouse`).
