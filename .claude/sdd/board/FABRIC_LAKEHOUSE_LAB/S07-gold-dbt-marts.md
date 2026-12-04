---
id: S07
feature: FABRIC_LAKEHOUSE_LAB
title: "Build Gold in dbt — schemas, marts, and the only FK control that exists"
status: backlog
depends_on: [S05]
agent: dbt-specialist
files: [dbt_project.yml, warehouse/profiles.yml, warehouse/models/, warehouse/tests/]
updated: 2026-12-04
---

## Description

Turns Silver into star-schema marts in `wh_gold`, and owns Gold DDL outright because the Warehouse
deploys as a shell (ADR-11). Delivers AT-008's cross-engine FK integrity — which the engine will
never enforce, so the dbt test is the sole control. Prerequisite for S08 and S09.

## Actual Plan

1. **`dbt_project.yml` at the repository root** — not in `warehouse/` (ADR-12). The native Fabric
   dbt Job on a GitHub-connected run requires it at the root: *"Fabric doesn't currently support
   dbt projects located in a subdirectory."* Point it back at the tree:
   `model-paths: ["warehouse/models"]`, `test-paths: ["warehouse/tests"]`,
   `macro-paths: ["warehouse/macros"]`. **Put a header comment explaining why it is not in
   `warehouse/`**, or the next reader will "tidy" it back and break the Job.
   Also set `flags: cache_selected_only: true`.
2. `warehouse/profiles.yml` — write from the **adapter source**, not from Learn, whose example is
   stale and would fail (ADR-19 evidence in the KB):
   - **no `driver:` key** — dbt-fabric 1.10+ bundles `mssql-python`; there is no ODBC install;
   - `host` is the **Warehouse** connection-string host, or omit it and give `workspace_id`
     ("either `host` or `workspace_id` must be provided");
   - **never** the SQL analytics endpoint — it is read-only, and the failure surfaces at *write*
     time, not at connect time;
   - `authentication: ServicePrincipal` for prod, `CLI` for dev; required keys `database`, `schema`;
   - `threads: 4`, `query_timeout: 30` — Fabric DDL holds catalog locks.
3. `warehouse/models/sources/silver.yml` — Silver sources with freshness.
4. `warehouse/models/marts/` — `mart_production_yield` (**flagship**: it carries the two documented
   cross-engine FKs, `product_sku` → `products` and `operator_id` → `employees`),
   `mart_finance_volume`, `mart_web_engagement`.
5. **Gold schema DDL lives here**, created by dbt — `platform/1-onelake/bootstrap/schemas.sql` was
   retired. Do not add a `.sqlproj` or a DACPAC: dbt is the single owner (ADR-11).
6. `warehouse/tests/assert_scd2_no_overlap.sql` — AT-004 regression guard over
   `scd_production_runs`.
7. `warehouse/tests/assert_no_orphan_fk.sql` — **AT-008, and the only enforcement that will ever
   exist.** On Fabric Warehouse PK/UK/FK are `NONCLUSTERED NOT ENFORCED` and `check` constraints
   are unsupported, so the engine *will not* reject an orphan row. Singular test: any returned row
   is a failure.
8. Constraints to respect: **ephemeral models unsupported** (no nested CTEs), `indexes` config
   ignored, seeds batch at 400 rows, `merge` is the default incremental strategy. The dbt Job
   runtime ships **dbt-fabric 1.10.0 / dbt-core 1.11** — do not use post-1.11 syntax even though
   1.12.0 runs locally.
9. `tests/integration/test_crossdb_join.py` — AT-007, the three-part-name join from `wh_gold` to
   the mirrored Azure SQL database, asserting lag < 60 s.

**Open question flag:** Open Question #9 (cross-lab parity) is unresolved — how strictly Gold mart
and model names must match `oss-lab` and `databricks-lab`. **Proposed default: keep the
`mart_<domain>_<measure>` names above, identical to the OSS edition**, because `OSS_VS_FABRIC.md`
is a deliverable and divergent names weaken it. Confirm at `/define` before S10 writes the
comparison.

## Architecture

```text
lh_silver.scd_production_runs ─┐
lh_silver.core_transactions   ─┼─▶ dbt (root dbt_project.yml, models in warehouse/)
lh_silver.core_web_sessions   ─┘        │  [dbt CREATEs the schemas — Warehouse ships empty]
                                        ▼
                               wh_gold.mart_production_yield   ◀── flagship, 2 cross-engine FKs
                               wh_gold.mart_finance_volume
                               wh_gold.mart_web_engagement
                                        │
              assert_no_orphan_fk.sql ──┤  [FK is NOT ENFORCED ⇒ this test is the ONLY control]
           assert_scd2_no_overlap.sql ──┘
```

## Acceptance Criteria

- [ ] `dbt_project.yml` sits at the **repo root** with `model-paths: ["warehouse/models"]`, and its header explains why
- [ ] `profiles.yml` contains **no `driver:` key** and does not point at a SQL analytics endpoint
- [ ] `dbt run` creates every Gold schema from an empty `wh_gold` — no bootstrap SQL, no `.sqlproj`, no DACPAC in the repo
- [ ] `assert_no_orphan_fk.sql` **fails** when an orphan row is injected, and passes when it is removed (AT-008)
- [ ] `assert_scd2_no_overlap.sql` returns 0 rows against S05's output (AT-004)
- [ ] `mart_production_yield` joins across both documented cross-engine FKs
- [ ] No ephemeral models and no `indexes` config anywhere in the project
- [ ] `test_crossdb_join.py` proves a three-part-name join with < 60 s lag (AT-007)
- [ ] Project compiles under dbt-core **1.11** (the Job runtime), not only under 1.12 locally
