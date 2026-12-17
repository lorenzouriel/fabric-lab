# 0014. Warehouse topology

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §9.2, §20.3

## Context

Gold serves several domains that share dimensions.

## Options

| Option | For | Against |
|---|---|---|
| One Warehouse, `RCD_GOLD`, with domain schemas | Conformed dimensions live once, simple joins and deployment | Shared blast radius, permissions managed by schema |
| One Warehouse per domain | Separate ownership and access | Cross-warehouse joins and shared dimensions to coordinate |

## Decision

One Warehouse with a `dw` schema for conformed dimensions and one schema per domain
(PRD §9.2).

## Revisit when

A domain needs its own release cycle or an isolation boundary that schema permissions cannot
give.
