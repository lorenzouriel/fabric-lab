# 0031. Data contracts

- **Status:** Accepted
- **Date:** 2026-12-14
- **Source:** PRD §6.1 (schema drift), §15.3 (data quality). Contracts themselves are new scope.

## Context

A renamed column or a new status value can break Silver, Gold and reports without anyone being
told. Fabric has no single feature that enforces an agreement between a producer and a
consumer.

## Decision

Each contracted dataset has one file in
[Open Data Contract Standard](https://github.com/bitol-io/open-data-contract-standard) (ODCS)
form, at `fabric/contracts/<domain>/<dataset>.odcs.yaml`. It records schema, meaning, quality
rules, owner and version.

The ingestion registry says **how** to move a dataset. The contract says **what** it promises.
Neither holds connection details or credentials.

### Enforcement

| Point | Check | On failure |
|---|---|---|
| Pull request | Contract is valid; a breaking change carries a new major version | Block the merge |
| Bronze to Silver | Schema, and row rules such as allowed values and required fields | Missing column or incompatible type: stop that dataset. Bad row: quarantine it |
| Gold | Grain, keys and relationships ([0006](0006-gold-dimensional-standard.md)) | Block promotion |

- Bronze loads whatever arrives ([0004](0004-bronze-preserves-source.md)). Contracts are
  checked on the way to Silver.
- A quarantined row goes to a `<table>_quarantine` table in Silver, with the rule it broke and
  its `_batch_id`. It is replayed by rerunning the Silver load after the fix.
- Results are written to `data_quality_results` in `RCD_OPERATIONS` (PRD §15.2).
- Freshness and volume are monitoring ([0021](0021-retention-and-slas.md)), not contract
  checks.

### Tooling

- [Data Contract CLI](https://github.com/datacontract/datacontract-cli) `lint` and `breaking`
  in pull requests. They need no Fabric connection or credentials.
- Silver row rules run in our own Spark code, reading the contract file. Use the CLI's `test`
  command against Fabric only if it is shown to connect.

### Ownership and change

- In the lab, one person owns both sides of every contract.
- Removing or renaming a column, changing a type or allowed values incompatibly, or weakening
  a guarantee is a major version.
- A new contract runs in warn-only mode until it has passed against real data.

### Rollout

1. The tables of the Sales slice ([0016](0016-delivery-strategy.md)), starting with `orders`.
2. Other datasets as their slices are built.

## Alternatives considered

- **Rules written only in notebooks:** cannot be reviewed as a whole, and drift per table.
- **Generate contracts for all 55 datasets from current schemas:** records what exists, not
  what anyone promised.
- **Purview as the contract:** reports after the fact and keeps the agreement outside review.
- **Reject bad data at Bronze:** loses the evidence and breaks reprocessing.
- **Also check at source to Bronze, telemetry schemas, and freshness:** more to build than a lab
  needs. The generator does not change, and telemetry work comes later
  ([0019](0019-realtime-consumption.md)).

## Consequences

- Silver transformations need a shared quarantine step.
- Data Contract CLI becomes a CI dependency installed with pip. It still needs no credentials.
- A quarantined order leaves its items and payments without a parent until it is replayed.
  Gold handles them with inferred members ([0006](0006-gold-dimensional-standard.md)).

## Sample: `orders`

A draft, built from `rcd-corp` (`docs/sources/postgres.md`, the `Order` model and
`OrderLifecycle`; status values checked against the generator on 2026-12-14). It has not been linted or run against the live database. Only `id` is
non-nullable in the source model, so every other `required: true` is a promise the producer
still has to accept.

```yaml
apiVersion: v3.1.0
kind: DataContract
id: rcd.commerce.orders
name: Commerce orders
version: 0.1.0
status: draft
schema:
  - name: orders
    physicalType: table
    description: One row per order in the commerce platform.
    properties:
      - name: id
        logicalType: string
        primaryKey: true
        required: true
        unique: true
      - name: customer_id
        logicalType: string
        required: true
        description: References customers.id.
      - name: store_id
        logicalType: string
        required: true
        description: References stores.id.
      - name: channel
        logicalType: string
        required: true
        quality:
          - metric: invalidValues
            arguments:
              validValues: [web, mobile_app, pos, marketplace, call_center]
            mustBe: 0
      - name: marketplace
        logicalType: string
        description: Set only when channel is marketplace.
      - name: status
        logicalType: string
        required: true
        quality:
          - metric: invalidValues
            arguments:
              validValues: [pending, paid, picked, shipped, delivered, cancelled, returned, refunded, lost]
            mustBe: 0
      - name: subtotal
        logicalType: number
        required: true
      - name: shipping
        logicalType: number
        required: true
      - name: tax
        logicalType: number
        required: true
      - name: total
        logicalType: number
        required: true
        description: subtotal + shipping + tax, in the order currency.
      - name: currency
        logicalType: string
        required: true
        description: Follows the store's country.
        quality:
          - metric: invalidValues
            arguments:
              validValues: [BRL, MXN, EUR, USD]
            mustBe: 0
      - name: promo_code
        logicalType: string
      - name: created_at
        logicalType: timestamp
        required: true
      - name: date
        logicalType: date
        required: true
    quality:
      - type: sql
        description: Total equals its parts.
        query: SELECT COUNT(*) FROM {object} WHERE ABS(total - (subtotal + shipping + tax)) > 0.01
        mustBe: 0
      - type: sql
        description: Marketplace is set only for the marketplace channel.
        query: >-
          SELECT COUNT(*) FROM {object}
          WHERE (channel = 'marketplace' AND marketplace IS NULL)
          OR (channel <> 'marketplace' AND marketplace IS NOT NULL)
        mustBe: 0
```
