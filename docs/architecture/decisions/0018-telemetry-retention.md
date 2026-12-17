# 0018. Telemetry storage and retention

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §10, §20.7

## Context

Operators query recent telemetry. Trend analysis needs a longer history.

## Decision

Eventstream routes the original payload to both stores
([0002](0002-separate-batch-and-streaming-paths.md)).

| Store | Keeps |
|---|---|
| Eventhouse | 30 days for every dataset, the last 7 days in hot cache |
| Bronze Lakehouse | 90 days for `machine_telemetry`, `app_logs`, `api_requests`; 1 year for `errors`, `deployments`, `security_events` |
| Gold | Aggregates only, kept indefinitely |

The Lakehouse periods follow the source retention policy
([0021](0021-retention-and-slas.md)). The Eventhouse period is a lab default.

- Eventhouse retention counts from ingestion time, so backfilled events with old timestamps
  are not deleted on arrival.
- The Lakehouse deletes nothing by itself. A scheduled job deletes rows past their dataset's
  period and then removes the unreferenced files. This is an allowed exception to append-only Bronze
  ([0004](0004-bronze-preserves-source.md)).

## Alternatives considered

- **Eventhouse only, with long retention:** one query surface, at a higher cost.
- **Lakehouse only:** cannot serve the latency target.
- **One year for every dataset:** keeps the three high-volume datasets longer than the source
  policy allows.

## Consequences

- Live queries and dashboards see 30 days. Older telemetry is queried from the Lakehouse, and
  only up to 90 days for the high-volume datasets. Longer trends for those come from Gold
  aggregates.
- The Lakehouse retention job is still to be written.
