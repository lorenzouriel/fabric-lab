# 0006. Gold dimensional modelling standard

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §9

## Context

Fabric Warehouse accepts primary, foreign and unique keys only as `NOT ENFORCED`
([Microsoft documentation](https://learn.microsoft.com/en-us/fabric/data-warehouse/table-constraints)).

## Decision

- Star schemas with conformed dimensions and surrogate keys.
- **Every fact table declares its grain in a header comment before any column.**
- `0` is the reserved unknown member.
- A dimension member that a fact needs before it arrives gets its own placeholder row, with its
  own key and `is_inferred` set. The row is filled in when the member arrives.
- Surrogate keys are `IDENTITY` columns. Dimensions are updated in place, so keys do not change.
- History is Type 1 (overwrite) by default. Type 2 only where a report needs the old value.
- Fact loads insert or update by business key, so a rerun does not duplicate.
- Uniqueness and referential integrity are asserted by tests in `tests/`. Declared keys are
  documentation.

## First star schema: `sales.FactSales`

**Grain: one row per order line.** Built from `order_items` joined to `orders`.

| From | Columns |
|---|---|
| `order_items` | product, quantity, `line_total` |
| `orders` | date, customer, store, channel, status |

- **All sales amounts are BRL.** Line prices are BRL catalogue prices, so `orders.currency` is
  not applied to them.
- There is no employee key: `orders` has no employee.
- Sales amounts come from `line_total` and do not reconcile with `orders.total`, which the
  generator draws separately.
- Cost is the product's current cost, not the cost at the time of sale.

## Alternatives considered

- **One shared `-1` row for inferred members:** loses which member is missing, so the fact cannot
  be corrected later.
- **Wide denormalised tables:** fewer joins, but no conformed dimensions across facts.
- **Rely on declared constraints:** they are not enforced, so bad rows would pass silently.

## Consequences

- A failed integrity test must block promotion, or the rule has no effect.
- The fact tables in PRD §9.2 are conceptual. Each needs its grain agreed before it is built.
