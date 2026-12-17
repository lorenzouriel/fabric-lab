# 0027. The repository ontology and the Fabric IQ ontology

- **Status:** Proposed
- **Date:** 2026-12-13
- **Extends:** [0007](0007-semantic-layer-and-ontology.md)

## Context

Fabric IQ offers an ontology item with entity types, relationships and data bindings. The
platform already treats `fabric/ontology/` as the authority on meaning.

## Decision

- `fabric/ontology/` stays authoritative. The Fabric IQ ontology item is a **published
  projection** of it. A difference between them is a defect in the item.
- Bind entity types to semantic models, so agents keep the model's row security. Bind
  time-series telemetry to the Eventhouse.
- Start with the entities of the first slice: Customer, Product, Order, Payment.

## Alternatives considered

- **Author the ontology only in Fabric:** ties definitions to a preview item and loses pull
  request review.
- **Bind to Gold tables:** every agent user would need Warehouse access, against
  [0022](0022-serving-layer.md).

## To verify in the trial

- Semantic model binding
  [requires Read and Build](https://learn.microsoft.com/en-us/fabric/iq/ontology/how-to-bind-data). Confirm whether that applies to
  authors only or to every consumer, and that RLS still filters.
- The binding page says new source rows need a manual refresh of the item, while the overview
  describes live querying. Confirm which applies.
- Whether the item can be generated from the repository (RDF and OWL import is offered).

## Consequences

- Until generation works, keeping the two in step is manual work.
- Entity keys must be strings or integers.
