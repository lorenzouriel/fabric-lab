---
id: S03
feature: FABRIC_LAKEHOUSE_LAB
title: "Seed the source estate and run the mutator that makes CDC real"
status: backlog
depends_on: [S02]
agent: python-developer
files: [platform/0-sources/, services/mutator/, libs/fablab/src/fablab/mutate/]
updated: 2026-12-04
---

## Description

Puts data and *change* into the Azure SQL source: the unmodified `rcd-corp` generator writes rows,
and a mutator service walks live rows through their lifecycle so the change feed carries updates
and deletes rather than inserts only. Without this story S05's SCD2 has exactly one version per
key and AT-004 is unprovable. Prerequisite for S04.

## Actual Plan

1. `platform/0-sources/azuresql/03_grant_mirroring.sql` — the **documented** sequence, in order:
   `CREATE LOGIN` in `[master]`, then `CREATE USER` in the user database, then
   `GRANT SELECT, ALTER ANY EXTERNAL MIRROR, VIEW DATABASE PERFORMANCE STATE, VIEW DATABASE SECURITY STATE`.
   A grant without the preceding `CREATE LOGIN`/`CREATE USER` will not run.
   **There is no `01_enable_cdc.sql` or `02_enable_cdc_tables.sql`** — manifest rows 34–35 are
   retired because enabling CDC blocks Mirroring (ADR-10).
2. `platform/0-sources/generator/Dockerfile` — `rcd-data` plus ODBC 18; **`rcd-corp` is
   unmodified**, repointed by env var only.
3. `platform/0-sources/generator/entrypoint.sh` — `generate` **once**, then `stream`. Guard
   AT-020: a second `generate` DROPs and recreates tables, so the script must refuse to re-run
   `generate` against a non-empty database unless `RCD_FORCE_REGENERATE=1`.
4. `libs/fablab/src/fablab/mutate/lifecycles.py` — wraps `rcd_data.utils.state_machines`; exposes
   the legal transitions of `ProductionRunStatus` (`scheduled → in_progress → quality_check →
   completed`, with the `halted → in_progress` and `rework → quality_check` cycles).
5. `libs/fablab/src/fablab/mutate/runner.py` — selects live rows and issues `UPDATE`/`DELETE`.
   Must only ever issue a **legal** transition, and must emit a `run_id` per pass via
   `fablab.observability`.
6. `services/mutator/{Dockerfile,entrypoint.sh}` — loop with interval and jitter so changes do not
   arrive in lockstep with the generator's ticks.
7. `platform/0-sources/README.md` and `services/mutator/README.md` — why the lab owns the estate,
   and why CDC is meaningless without a mutator.
8. `tests/unit/test_lifecycles.py` — every legal transition is accepted; an illegal one
   (`completed → scheduled`) raises. Covers both documented cycles.

## Architecture

```text
rcd-data generate (ONCE)  ─┐
rcd-data stream  (loop)   ─┴─▶ Azure SQL  ──┐
                                            │ [rows: INSERT only]
services/mutator (loop + jitter)            │
   └─ fablab.mutate.runner                  │
        └─ lifecycles.ProductionRunStatus ──▶┘ [UPDATE / DELETE  ⇒ real change history]
```

## Acceptance Criteria

- [ ] `03_grant_mirroring.sql` runs top-to-bottom on a fresh Azure SQL DB with no manual step
- [ ] No file in `platform/0-sources/` calls `sp_cdc_enable_db` or `sp_cdc_enable_table`
- [ ] `rcd-corp` source is byte-identical to upstream — configuration only, asserted by a checksum or pinned version
- [ ] `entrypoint.sh` refuses a second `generate` against a populated database unless `RCD_FORCE_REGENERATE=1` (AT-020)
- [ ] After 10 mutator passes, `production_runs` contains at least one row that has changed status **at least twice**
- [ ] `tests/unit/test_lifecycles.py` rejects `completed → scheduled` and accepts both documented cycles
- [ ] Mutator issues zero illegal transitions across a 100-pass run
