# 0007. TMDL semantic models governed by a separate ontology

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §11, §12

## Context

Business terms need one definition. TMDL describes a Power BI tabular model and is not a
general ontology.

## Decision

- Semantic models are Power BI Project (PBIP) / TMDL items in `fabric/bi/`, edited in the
  repository.
- Explicit measures only. No implicit aggregation.
- The ontology is the authority on meaning: one YAML file per metric in
  `fabric/ontology/metrics/`, with `name`, `description` and `owner`.
- A measure's name and description match its metric file character for character. The DAX
  lives only in the model.
- The first model is Sales, with Total Revenue, Total Orders and Average Order Value.

**Total Revenue:** the value of order lines on paid orders that weren't cancelled, returned or
refunded.

## Alternatives considered

- **Definitions kept only in model descriptions:** nothing outside Power BI could use them.
- **A knowledge graph or ontology platform now:** not yet justified. PRD §12.4 defers the
  choice.

## Consequences

- A check is needed to compare measures with metric files.
- `FactSales` carries the order status ([0006](0006-gold-dimensional-standard.md)).
- Metric owners are not yet named.
- The seven models in PRD §11.2 are a proposal. Their boundaries are not settled here.
