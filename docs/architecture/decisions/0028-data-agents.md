# 0028. Fabric data agents

- **Status:** Proposed
- **Date:** 2026-12-13

## Context

Users want to ask questions in natural language. The
[data agent](https://learn.microsoft.com/en-us/fabric/data-science/concept-data-agent) is read-only, takes up to five sources,
returns at most 25 rows and 25 columns, needs a paid F2 or higher capacity, and is not
supported for languages other than English.

## Decision

- One agent per business domain, starting with Sales.
- Sources: that domain's semantic model. A separate operations agent for telemetry questions
  uses the KQL database.
- Add ontology context only under [0026](0026-fabric-iq-adoption.md).
- Agent items live in `fabric/bi/`. Evaluation questions live in `tests/`.
- No custom or external agent channels in the first release.

## Alternatives considered

- **One enterprise agent:** broader, but ambiguous terms and a five-source limit work against it.
- **A custom agent built outside Fabric:** more control, and identity, security and query
  generation become ours to build.

## To decide

- Which languages users need. The source data suggests Brazilian and Mexican operations, so
  English only may not be acceptable.

## Consequences

- Agents are for questions, not data extracts.
- With ontology context, semantic model sources do not accept supplemental agent context, so
  the guidance must be in the model itself
  ([limitations](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-ontology-sources)).
