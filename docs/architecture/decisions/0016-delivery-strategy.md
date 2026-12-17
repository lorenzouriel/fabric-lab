# 0016. Delivery strategy

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §18, §20.5

## Context

PRD §18 listed seven phases, mostly one layer at a time.

## Decision

Vertical slices: take one domain from source to report, then add domains.

**First slice: Sales**

- Sources: `customers`, `products`, `stores`, `orders`, `order_items`, `payments` from
  PostgreSQL.
- Path: Bronze, Silver, `sales.FactSales` and its dimensions, the Sales model with three
  measures.
- Done when its tests pass and it is deployed to QA.

**Second slice:** MongoDB reviews and comments, which tests MongoDB ingestion and joins across
sources.

## Alternatives considered

- **Layer by layer:** complete ingestion for all 55 datasets before Silver starts. Problems in
  Gold and the reports would show up late.

## Consequences

- The first slice also has to deliver the shared pieces: deployment script, `RCD_OPERATIONS`
  tables, gateway connection and ingestion pipelines.
- Later slices are ordered when the first is done.
