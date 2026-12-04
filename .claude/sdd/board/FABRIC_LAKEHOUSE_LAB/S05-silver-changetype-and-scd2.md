---
id: S05
feature: FABRIC_LAKEHOUSE_LAB
title: "Normalise change metadata and build SCD2 by window function"
status: backlog
depends_on: [S01, S04]
agent: spark-engineer
files: [libs/fablab/src/fablab/silver/changetype.py, libs/fablab/src/fablab/silver/scd2.py, notebooks/silver_scd2.py, tests/unit/test_scd2.py]
updated: 2026-12-04
---

## Description

The analytical heart of the lab, and the story v1.1 rewrote most heavily. Projects two
incompatible published change vocabularies onto one internal contract, then derives SCD2 history as
a pure ranking problem over that feed. Delivers AT-004 (≥2 non-overlapping versions) and AT-005
(deletes as a terminal version). Prerequisite for S07.

## Actual Plan

1. `libs/fablab/src/fablab/silver/changetype.py` — signatures are **normative** (DESIGN Pattern 2):

   ```python
   class ChangeType(StrEnum):
       INSERT = "insert"; UPDATE = "update"; DELETE = "delete"

   _DIALECTS: dict[str, tuple[str, str, str, dict[str, str]]]
   _BEFORE_IMAGES = ["update_preimage", "pre_update"]

   def normalise(df: DataFrame, dialect: str) -> DataFrame   # -> adds _ct, _ct_order, _ct_ts
   ```

   - `"cdf"` dialect: column `_change_type`, order `_commit_version`, ts `_commit_timestamp`;
     maps `insert`, `update_postimage`, `delete`.
   - `"deltaflow"` dialect: column `__dbz_operation`, order+ts `__dbz_timestamp`; maps `insert`,
     `post_update`, **and** `update` — the connector pages publish a lowercase three-value list
     while the DeltaFlow reference page publishes `Insert`/`Delete`/`Pre_Update`/`Post_Update`.
     **Both are authoritative Learn pages and case-sensitivity is stated nowhere**, so compare on
     `F.lower(...)` and accept both shapes.
   - **Never** invent `__change_type` with `{c,r,u,d}` or read `__rowMarker__`: the first does not
     exist, the second is an Open Mirroring *landing-zone input* contract.
   - Unmapped operations survive with `_ct = NULL` on purpose, so an unknown value fails a test
     rather than vanishing.
2. `libs/fablab/src/fablab/silver/scd2.py` — DESIGN Pattern 1:

   ```python
   FAR_FUTURE = "9999-12-31 23:59:59"

   def build_scd2(change_feed, key, tracked, order_col="_ct_order",
                  event_ts="_ct_ts", change_type="_ct", tie_break=()) -> DataFrame
   ```

   - Window: `partitionBy(key).orderBy(order_col, event_ts, *tie_break)`. **Never order by
     timestamp alone** — on the DeltaFlow path an update's two rows share one `__dbz_timestamp`.
   - `_commit_version` monotonicity is **not documented**; the `event_ts` tie-break exists so
     ordering does not rest on that property.
   - `row_hash` + `LAG` collapse of no-op changes is **load-bearing**, because Eventstream delivery
     is **at-least-once**.
   - `valid_to = LEAD(event_ts)`, coalesced to `FAR_FUTURE`; `is_deleted = (_ct == "delete")`;
     `is_current = valid_to IS NULL AND NOT is_deleted`.
3. `libs/fablab/src/fablab/silver/merge.py` — Delta upsert for current-state (non-SCD2) tables.
4. `libs/fablab/src/fablab/lakehouse/schemas.py` — Bronze/Silver DDL generated from `PipelineSpec`.
5. `notebooks/{silver_scd2,silver_merge}.py` — **thin** adapters; all logic stays in `fablab`.
   `notebooks/environment.yml` installs `fablab` into the Spark environment.
6. `tests/unit/test_changetype.py` + `tests/unit/test_changetype_vocab.py` — both vocabularies map
   identically after normalisation; mixed case maps; `Pre_Update`/`update_preimage` are **dropped**;
   an unknown operation yields `_ct = NULL` and is detectable.
7. `tests/unit/test_scd2.py` — a four-hop `ProductionRunStatus` walk yields 4 versions with
   **0** overlapping windows; a duplicate delivery yields no extra version; a `delete` closes the
   chain with `is_deleted = true` and `is_current = false`; **an update fed as preimage+postimage
   yields one version, not two.**

**Open question flag:** Open Question #2 — M1's SCD2 rests on the single table `production_runs`
(100 rows/tick), since it is the only lifecycle-backed table in the SQL Server set. ADR-10 accepts
this deliberately; M2 widens it fourfold via Postgres. Proceeding as scoped; the thinness is a
documented property, not a defect.

## Architecture

```text
lh_bronze/mirrored_azuresql/<t>/_change_data          [dialect="cdf"]
          │   _change_type · _commit_version · _commit_timestamp
          ▼
   changetype.normalise(df, "cdf")
          │   DROP update_preimage / pre_update        [an update is TWO rows]
          ▼   _ct · _ct_order · _ct_ts
   scd2.build_scd2(key="production_run_id", tracked=[...])
          │   row_hash + LAG   [at-least-once ⇒ dedupe is load-bearing]
          │   LEAD over (_ct_order, _ct_ts)
          ▼
   lh_silver.scd_production_runs
          valid_from · valid_to · is_current · is_deleted · _version
          [valid_to(N) == valid_from(N+1) ⇒ non-overlap is structural]
```

## Acceptance Criteria

- [ ] `normalise` maps **both** published DeltaFlow vocabularies to the same `_ct` values, case-insensitively
- [ ] `update_preimage` and `pre_update` rows are dropped before ranking — an update produces **exactly one** SCD2 version
- [ ] Zero occurrences of `__rowMarker__` or `__change_type` in the codebase: `grep -r '__rowMarker__\|__change_type' libs/ notebooks/` returns nothing
- [ ] A four-hop lifecycle walk yields **4** versions with **0** overlapping validity windows (AT-004)
- [ ] A replayed (duplicate) change batch adds **0** new versions — full recompute is byte-identical (idempotent)
- [ ] A deleted key has `is_deleted = true`, `is_current = false`, and its history retained (AT-005)
- [ ] Ordering never uses `event_ts` alone; `build_scd2` ranks on `order_col` first
- [ ] An unmapped change-type value leaves `_ct = NULL` and fails `test_changetype_vocab.py` rather than being silently filtered
- [ ] `notebooks/silver_scd2.py` contains no transformation logic — it only reads a spec and calls `fablab`
