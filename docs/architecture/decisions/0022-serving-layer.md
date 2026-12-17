# 0022. Serving and agentic layer

- **Status:** Accepted. The agent parts are deferred.
- **Date:** 2026-12-13
- **Source:** PRD §10.8, §11, §12. Agents are new scope, not in the PRD.

## Context

People and agents must get the same answer to the same business question, under the same
access rules.

## Decision

Semantic models are the single governed door to historical business data.

```text
Gold Warehouse ──> Semantic models ──┬──> Power BI reports
                        ^            └──> Data agents (later)
fabric/ontology ──> Fabric IQ ontology (later, context for agents)

Eventhouse ──> Real-Time Dashboards, KQL; operations and data agents later
```

- Reports and agents do not query Bronze or Silver.
- Business consumers get no direct access to Gold.
- Live telemetry is served from the Eventhouse, not through semantic models.

**Scope**

| Part | When |
|---|---|
| Reports through semantic models | Now. The Sales slice ends with the Sales model ([0016](0016-delivery-strategy.md)) |
| Analysts with SQL on Gold | Only if asked, as an explicitly granted Warehouse group ([0010](0010-security-model.md)) |
| Data agents and the Fabric IQ ontology | Later. Not in the PRD, data agents need a paid capacity ([0020](0020-fabric-capacity.md)), and parts are in preview ([0026](0026-fabric-iq-adoption.md)) |

Records 0026 to 0030 stay proposed until there is a paid capacity.

| Concern | Record |
|---|---|
| Storage mode and row security | [0023](0023-semantic-model-storage-and-security.md) |
| Model boundaries and AI readiness | [0024](0024-semantic-model-design.md) |
| Reports | [0025](0025-power-bi-reports.md) |
| Fabric IQ | [0026](0026-fabric-iq-adoption.md), [0027](0027-ontology-in-fabric-iq.md) |
| Agents | [0028](0028-data-agents.md), [0029](0029-operations-agents.md), [0030](0030-agent-security-and-evaluation.md) |

## Alternatives considered

- **Agents query Gold directly:** they would write their own measure logic and bypass the
  model's row security.
- **One serving path per consumer:** definitions and permissions drift apart.

## Consequences

- A question the models cannot answer needs a model change, not a side query.
- Analysts who need SQL on Gold are a separate, explicitly granted group whose access is
  secured in the Warehouse.
