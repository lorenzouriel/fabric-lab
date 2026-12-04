---
id: S04
feature: FABRIC_LAKEHOUSE_LAB
title: "Mirror Azure SQL, enable the delta change data feed, and shortcut both into Bronze"
status: backlog
depends_on: [S02, S03]
agent: fabric-architect
files: [platform/3-streaming/mirroring/azuresql/, platform/1-onelake/mirroring/enable_cdf.py, platform/1-onelake/shortcuts/]
updated: 2026-12-04
---

## Description

Stands up the zero-ETL path: a MirroredDatabase over Azure SQL, the **paid** delta change data feed
that gives S05 something to window over, and the two Bronze shortcuts (table + `_change_data`).
Delivers AT-001 — Bronze is populated **with no pipeline having run**. Prerequisite for S05; this
is where ADR-14's ordering constraint bites hardest.

## Actual Plan

1. `platform/1-onelake/lakehouse/bronze/definition/*.json` and `.../silver/definition/*.json` —
   `lh_bronze` and `lh_silver` items, schema-enabled.
2. `platform/1-onelake/warehouse/gold/definition/*.json` — `wh_gold`, **shell only**; it deploys
   with no tables by design (ADR-11, dbt owns Gold DDL in S07).
3. `platform/3-streaming/mirroring/azuresql/definition.json` — MirroredDatabase item with
   `"enableDeltaChangeDataFeed": true` in `target.typeProperties` (ADR-14).
4. `platform/3-streaming/mirroring/azuresql/tables.json` — explicit table selection, **8 tables**,
   `attendance` excluded (ADR-7). Do not use "Mirror all data": with it the first 1,000 tables
   alphabetically win and the rest are silently dropped.
5. `platform/1-onelake/mirroring/enable_cdf.py` — idempotent REST call setting
   `enableDeltaChangeDataFeed` on the mirrored database, via `fablab.fabric_api.client`.
   **Must run before the mutator's first pass** — CDF does **not** backfill, so history starts at
   the moment it is enabled (ADR-10, ADR-14). Wire it into `make sources` ahead of the mutator, and
   make it fail loudly if the mirror already carries un-fed changes.
6. `platform/1-onelake/shortcuts/mirrored_azuresql.json` — **two** shortcuts per mirrored table:
   one to the table, one to its `_change_data` folder. The CDF shortcut is **mandatory**, not
   tidiness: *"You can't query CDF data directly from the mirrored database item"* (ADR-4).
   Tables-folder shortcuts are top-level only; no spaces or `%`/`+` in names.
7. `libs/fablab/src/fablab/fabric_api/{client,items}.py` — Fabric REST auth with retry, item CRUD.
   `token_credential` is **required**; `DefaultAzureCredential` and implicit notebook auth are no
   longer supported.
8. `pipelines/mirror_azuresql/{pipeline.yml,schema.yml,README.md}` — spec per ADR-5, schema
   transcribed from `rcd-corp/docs/sources/sqlserver.md`, README stating why there is no DAG and
   why `attendance` arrives by batch.
9. `tests/integration/test_mirroring.py` — AT-001, AT-002.
10. `tests/contracts/test_cdf_contract.py` — asserts the CDF column set **at runtime**. Per A-017
    the generic Fabric CDF page names `_change_type` / `_commit_version` / `_commit_timestamp` but
    the Mirroring-specific page names none, so the contract is unverified and must be measured,
    not trusted.

## Architecture

```text
Azure SQL ──(zero-ETL, no pipeline)──▶ MirroredDatabase item
                                            │  [merge in place: current-state replica]
                                            ├─ <table>            ──shortcut──▶ lh_bronze/mirrored_azuresql/*
                                            └─ <table>/_change_data ─shortcut─▶ lh_bronze/.../_change_data
                                                   ▲                                   │
                                   enable_cdf.py ──┘ [BEFORE mutator; no backfill]      ▼
                                                                                 (S05 reads this)
```

## Acceptance Criteria

- [ ] Bronze shows mirrored rows **with zero Data Factory pipelines having run** (AT-001)
- [ ] `tables.json` names 8 tables explicitly; `attendance` is absent; "Mirror all data" is not used
- [ ] `enable_cdf.py` is idempotent — a second run makes no change and exits 0
- [ ] `make sources` runs `enable_cdf.py` **before** the mutator; reordering them fails a test
- [ ] A read of `_change_data` after 10 mutator passes returns rows whose `_change_type` includes `update_postimage` and at least one `delete`
- [ ] `test_cdf_contract.py` asserts the actual CDF column set and **fails loudly** if it differs from the three documented columns
- [ ] Two shortcuts exist per mirrored table (table + `_change_data`); neither is a shortcut-to-shortcut
- [ ] `wh_gold` deploys as a shell with **0** tables — Gold DDL is absent from this story
