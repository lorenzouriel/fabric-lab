# 0005. Canonical entities with explicit matching rules

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §8

## Context

A business entity can be held by several systems under different identifiers (PRD §8.4).

## Decision

**Two tables per matched entity** (customer shown)

| Table | One row per | Holds |
|---|---|---|
| `customer` | real customer, per version where history is kept | `customer_sk` and the canonical attributes |
| `customer_xref` | source record | source system, source object, source ID, `customer_sk`, `matching_rule`, `matching_confidence` |

**Fixed rules only**, applied from strongest to weakest:

1. An identifier that the source systems already share.
2. A verified identifier, such as a tax ID.
3. Email together with a second attribute, such as phone.

Anything weaker stays unmatched. **An email match alone is never sufficient proof of identity.**

**Stable keys**

- The xref table is persisted. A rebuild of Silver reuses its keys and never renumbers them.
- A wrong merge is reversed by correcting xref rows.

SCD Type 1 or Type 2 is chosen per entity and attribute, only where the business needs history.

## What the current sources contain

Checked in the data generator (`rcd-corp`, a sibling project) on 2026-12-13:

- Customers have one master, PostgreSQL `customers`. MongoDB, SQL Server and Parquet rows
  refer to it by `customer_id`. Employees are shared by `employee_id`, products by SKU
  (also in columns named `product_id`).
- So rule 1 covers every link. Rules 2 and 3 have no data to act on. **Do not build them until
  a second customer master appears.**
- `social_accounts` are the company's own handles, not customers. Streaming appends a new set
  each time, so deduplicate on `(handle, platform)`.
- The address in `email_events` is unrelated to `customers.email`. Do not match on it.

## Alternatives considered

- **All source IDs as columns on the entity table:** breaks when one customer has two records
  in the same system.
- **Fuzzy or probabilistic scoring:** finds more matches, but needs tuning, labelled examples
  and someone to review doubtful pairs. It can be added later.
- **Keep one set of entities per source:** pushes reconciliation into every report.
- **Match on email only:** merges people who share or reuse an address, and a false merge can
  expose one person's data as another's.

## Consequences

- Some true matches are missed.
- The xref table is state that cannot be rebuilt from Bronze alone. It needs backup and
  recovery.
- With one master per entity today, each xref table starts as a one-to-one mapping.
