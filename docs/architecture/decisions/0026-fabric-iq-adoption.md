# 0026. Adoption of Fabric IQ

- **Status:** Proposed
- **Date:** 2026-12-13

## Context

As of 2026-12-13, Microsoft Learn labels the [IQ workload](https://learn.microsoft.com/en-us/fabric/iq/overview) and the
[ontology item](https://learn.microsoft.com/en-us/fabric/iq/ontology/overview) **preview**. The
[data agent](https://learn.microsoft.com/en-us/fabric/data-science/concept-data-agent) is generally available, but its ontology
source is preview. The old ontology experience retires on 31 January 2027.

## Decision

- Build the serving layer so it works **without** preview features: semantic models, reports
  and data agents over semantic models and KQL.
- Trial the ontology item in DEV, using the new experience only.
- Promote a preview feature to production only after it is generally available and passes the
  evaluation in [0030](0030-agent-security-and-evaluation.md).

## Alternatives considered

- **Build the agents around the ontology now:** richer context, but exposed to breaking changes.
- **Wait for general availability before any work:** loses the time to model the business well.

## Consequences

- The first agents rely on model descriptions and instructions for context.
- Check the status again at each release. This record dates quickly.
- Preview items need tenant settings that an administrator must enable.
