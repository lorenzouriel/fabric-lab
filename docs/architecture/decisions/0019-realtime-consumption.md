# 0019. Real-time consumption scope

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §10.8, §10.9, §20.8

## Context

PRD §10.8 describes live operations (dashboards, KQL, alerts) and historical analytics
(Power BI). Grafana already serves live monitoring ([0011](0011-collector-dual-export.md)).

## Decision

Operations first, historical reporting later.

| Order | What | PRD |
|---|---|---|
| First | One Real-Time Dashboard over the Eventhouse, plus saved KQL queries | RT-008, RT-010 (P0) |
| Later | Alerts with Activator | RT-011 (P1) |
| Later | Gold aggregates, such as error rates and P95 latency, for Power BI | RT-015 (P1) |

The first dashboard shows one view per signal:

- Error count over time, from `errors`.
- API request P95 latency, from `api_requests`.
- Machine telemetry by machine, from `machine_telemetry`.

## Alternatives considered

- **Deliver live and historical together:** more to build before the streaming path is proven.

## Consequences

- Grafana stays the main monitoring tool. The Fabric dashboard proves the path from collector
  to Eventhouse; it does not replace Grafana.
- Its users for now are the people building the platform.
- Real-time work starts after the Sales and MongoDB slices
  ([0016](0016-delivery-strategy.md)).
