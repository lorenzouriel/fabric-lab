# 0024. Semantic model boundaries and standards

- **Status:** Accepted
- **Date:** 2026-12-14
- **Source:** PRD §11

## Context

PRD §11.2 proposes seven models. Only Sales has a slice planned
([0016](0016-delivery-strategy.md)).

## Decision

- Start with **RCD Sales**. Add a model when a domain has a distinct audience, access rule or
  owner.
- Build **RCD Enterprise** only once two domains exist.
- Shared dimensions keep the same names, keys and definitions in every model.
- Every visible table, column and measure has a business description. Technical columns are
  hidden.
- Synonyms are added with agents ([0022](0022-serving-layer.md)), not before.

## Alternatives considered

- **One enterprise model:** one definition of everything, but large, with complex security and
  many owners.
- **All seven now:** most have no validated measures or consumers yet.

## Consequences

- The only model check built with Sales is the one from
  [0007](0007-semantic-layer-and-ontology.md): measure names and descriptions match the metric
  files.
- TMDL cannot share a table between models, so a check that shared dimensions match waits for
  a second model.
