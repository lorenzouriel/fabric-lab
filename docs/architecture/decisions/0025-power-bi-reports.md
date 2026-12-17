# 0025. Power BI reports

- **Status:** Accepted
- **Date:** 2026-12-14
- **Source:** PRD §11, §13

## Context

Reports that carry their own data and measures become competing versions of the truth.

## Decision

- Reports connect to a shared semantic model and contain no data.
- No report-level measures. New measures go into the model and the ontology.
- Reports are stored as PBIP. Items live in `fabric/bi/`.
- Consumers receive reports through a workspace app as viewers.
- Self-service authors get Build on specific models, never a workspace role. None are set up
  until someone asks.

**First report:** one Sales report on the Sales model, showing the three measures by date,
store, channel and product. Its app audience is the test consumer accounts from
[0010](0010-security-model.md), so RLS is checked with consumer identities from the start.

## Alternatives considered

- **A model inside each report:** fast to start, duplicates logic and security.
- **Workspace roles for consumers:** admins, members and contributors bypass RLS.

## Consequences

- A report author waits for a model change when a measure is missing.
- Use `byPath` model references so fabric-cicd re-points reports between environments
  ([item types](https://github.com/microsoft/fabric-cicd/blob/main/docs/reference/item_types.md)).
