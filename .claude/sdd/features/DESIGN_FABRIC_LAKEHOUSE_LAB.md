# DESIGN: Fabric Lakehouse Lab

> Technical architecture for a dual-CDC-paradigm medallion lakehouse on Microsoft Fabric, provisioned by Terraform and promoted by `fabric-cicd`.

> ### ⚠️ v1.1 — corrected against verified sources (2026-12-04)
>
> Version 1.0 was written before the `microsoft-fabric` KB was re-validated. The research pass
> **refuted four load-bearing assumptions**, and this revision rebuilds the affected decisions on
> cited sources. If you read v1.0, re-read ADR-2, ADR-3, ADR-4 and the M2 path:
>
> | v1.0 assumed | Verified reality | Lands in |
> |---|---|---|
> | Mirroring lands an append-only CDC log Silver can window over | Mirroring **merges changes in place** — no operation column, no sequence. A change log requires the **paid delta change data feed** extended capability | ADR-2, ADR-14 |
> | Eventstream CDC can land in a Bronze Lakehouse | A schema-associated (DeltaFlow) stream supports **Eventhouse / custom endpoint / derived stream only**, and Learn advises against Lakehouse for CDC | ADR-13 — **the Eventhouse becomes load-bearing at M2, not M3** |
> | Activator on OneLake events triggers M1's Silver | Shortcut-backed data emits **no OneLake events**, and no event type is commit-grained | ADR-3 — schedule is M1's trigger |
> | `__rowMarker__` / `__change_type` carry the change type | `__rowMarker__` is an **input** contract for Open Mirroring only; DeltaFlow publishes `__dbz_*`. Both of Pattern 2's vocabularies were invented | Pattern 2 |
>
> Two assumptions were **confirmed and strengthened**: ADR-9's two-tool split is Microsoft's own
> published reference architecture (0.80 → 0.95), and ADR-4's shortcut is *mandatory*, not merely
> tidy. Evidence: `.claude/kb/microsoft-fabric/` (MCP Validated 2026-12-03).

## Metadata

| Attribute | Value |
|-----------|-------|
| **Feature** | FABRIC_LAKEHOUSE_LAB |
| **Date** | 2026-12-03 · **revised 2026-12-04 (v1.1)** |
| **Author** | design-agent |
| **Status** | Ready for Build |
| **Input** | `DEFINE_FABRIC_LAKEHOUSE_LAB.md` (clarity 14/15) |
| **Design Confidence** | **0.90** — KB patterns found + specialist agents matched for every layer; lowered from 0.95 at v1.1 because three load-bearing facts rest on documented *absence* rather than a positive statement (see ADR-2) |
| **KB Domains Loaded** | `microsoft-fabric` (8 sections), `medallion`, `lakehouse`, `dbt`, `spark`, `streaming`, `data-modeling`, `data-quality`, `sql-server`, `postgresql`, `terraform`, `testing` |
| **Scope of this design** | M1 in full (~95 files); M2–M5 specified to interface level |

---

## Architecture Overview

```text
┌────────────────────────────────────────────────────────────────────────────────┐
│  AZURE PaaS — SOURCE ESTATE (Terraform-provisioned, fabric-lab owns it)         │
├────────────────────────────────────────────────────────────────────────────────┤
│  rcd-corp generator (pip pkg, UNMODIFIED — env-var repointing only)            │
│  services/mutator (UPDATE/DELETE via ProductionRunStatus — makes CDC real)      │
│       │                                                                         │
│       ├──▶ Azure SQL DB ·········· CDC enabled ········ [M1]                    │
│       ├──▶ Azure Postgres Flex ··· wal_level=logical ·· [M2]                    │
│       ├──▶ MongoDB (Atlas or self-managed) change streams · [M5 — ADR-16]       │
│       ├──▶ ADLS Gen2 /landing/{parquet,csv,xlsx}/ ····· [M1 pq · M4 csv/xlsx]   │
│       └──▶ Event Hubs ◀── OTel Collector (kafka exporter) ···· [M3]             │
└────────────────────────────────────────────────────────────────────────────────┘
         │                    │                    │                  │
    ╔════▼════╗         ╔═════▼══════╗      ╔══════▼═══════╗   ╔══════▼═══════╗
    ║MIRRORING║         ║ EVENTSTREAM║      ║   SHORTCUT   ║   ║ EVENTSTREAM  ║
    ║ +CDF    ║         ║  DeltaFlow ║      ║  (read-only) ║   ║    (OTel)    ║
    ║  [M1]   ║         ║→EH→sc [M2] ║      ║  + Spark[M1] ║   ║  → EH   [M3] ║
    ╚════╤════╝         ╚═════╤══════╝      ╚══════╤═══════╝   ╚══════╤═══════╝
         │                    │                    │                  │
┌────────▼────────────────────▼────────────────────▼──────────┐  ┌─────▼────────┐
│  FABRIC LAKEHOUSE  lh_bronze   (schema-on-read, Delta)      │  │  EVENTHOUSE  │
│  ─────────────────────────────────────────────────────────  │  │  kql_signals │
│  mirrored_azuresql/*     shortcut → MirroredDatabase item   │  │  cdc_pg  [M2]│
│  …/_change_data          shortcut → delta CDF (ADR-14)      │  │  otel    [M3]│
│  cdc_postgres.* [M2]     shortcut ◀ Eventhouse (OneLake)    │  │  update      │
│  files_parquet.*  files_csv.*  files_xlsx.*                 │  │  policies    │
│                                                             │  │  retention   │
└────────────────────────────┬────────────────────────────────┘  └─────┬────────┘
                             │  M1: schedule — ADR-3                  │
                   ┌─────────▼──────────┐                             │
                   │ notebooks/          │  ONE parameterised notebook │
                   │ silver_scd2.py      │  per pattern, spec-driven    │
                   │ silver_merge.py     │  (thin spec, fat libs/fablab)│
                   └─────────┬──────────┘                             │
┌────────────────────────────▼────────────────────────────────┐        │
│  FABRIC LAKEHOUSE  lh_silver   (conformed, Delta, V-ORDER)  │        │
│  scd_production_runs · core_transactions · core_web_sessions│        │
└────────────────────────────┬────────────────────────────────┘        │
                             │  dbt-fabric (dbt Job item)             │
┌────────────────────────────▼────────────────────────────────┐        │
│  FABRIC WAREHOUSE  wh_gold  (T-SQL, RLS + CLS + MASKING)    │        │
│  mart_production_yield ◀── the cross-engine FK mart          │        │
│  mart_finance_volume · mart_web_engagement                   │        │
└───────┬──────────────────────────────────┬──────────────────┘        │
        │ Direct Lake                      │ three-part-name join      │
   ┌────▼─────────┐              ┌─────────▼──────────┐      ┌─────────▼────────┐
   │  POWER BI    │              │ MIRRORED Azure SQL │      │ REAL-TIME        │
   │  semantic +  │              │ (live, <60s lag)   │      │ DASHBOARD  [M3]  │
   │  report [M1] │              │     AT-007         │      │   <10s p95       │
   └──────────────┘              └────────────────────┘      └──────────────────┘

CONTROL PLANE (never touches the streaming paths — see ADR-003)
  Data Factory pipelines: files_parquet · warehouse(dbt) · maintenance(OPTIMIZE/VACUUM)
  Activator: pipeline_failed → alert · file-path + Fabric-job events only (ADR-3)
PROMOTION
  Terraform (Azure estate) → fabric-cicd + parameter.yml → ws_dev → ws_test → ws_prod
```

> **Reading the M2 CDC arrow.** `→EH→sc` is shorthand for the only supported route: a DeltaFlow
> stream carries an associated schema, and such a stream can only land in an **Eventhouse**
> (ADR-13). Bronze then picks it up through a shortcut over the Eventhouse's OneLake-available
> copy. The arrow into Bronze shows where the data ends up, not a direct write — there is no
> Eventstream→Lakehouse hop anywhere in this design.

---

## Components

| Component | Purpose | Technology |
|-----------|---------|------------|
| `infra/terraform` | Azure source estate, Fabric capacity (`azurerm_fabric_capacity`) and workspaces (`fabric_workspace`) — ADR-9 | Terraform, `azurerm` 5.16+ · `microsoft/fabric` 1.15+ |
| `services/mutator` | Walks live rows through lifecycle transitions so CDC emits `u`/`d` | Python, SQLAlchemy, `rcd_data.utils.state_machines` |
| `platform/0-sources` | Source prerequisites — mirroring grants, Postgres publication + replica identity. **No `sp_cdc_enable_db`:** CDC on Azure SQL *blocks* Mirroring (ADR-10) | T-SQL, PL/pgSQL |
| `mirror_azuresql` | Zero-ETL replication of 9 ERP tables | Fabric MirroredDatabase item |
| `cdc_postgres` | Streaming row-level CDC with `__dbz_*` change metadata, landing in the Eventhouse (ADR-13) | Fabric Eventstream + DeltaFlow |
| `lh_bronze` | Raw landing, schema-on-read. **Three shapes, not one:** a merged replica + its CDF (M1 shortcut), an Eventhouse-sourced change log (M2 shortcut), and native file tables | Fabric Lakehouse (Delta) |
| `notebooks/` | Bronze→Silver: SCD2 by window function, upsert MERGE, file ingest | PySpark, Delta Lake |
| `lh_silver` | Conformed, deduplicated, SCD2 history | Fabric Lakehouse (Delta + V-ORDER) |
| `wh_gold` | Star-schema marts, RLS/CLS/masking, Direct Lake source | Fabric Warehouse (T-SQL) |
| `warehouse/` (dbt) | Silver→Gold models, tests, macros **and Gold DDL** (ADR-11). `dbt_project.yml` sits at the repo root per the GitHub rule (ADR-12) | `dbt-fabric` 1.10 / dbt-core 1.11 in the dbt Job runtime; 1.12.0 locally |
| `kql_signals` | **M2:** DeltaFlow CDC landing zone, surfaced to Bronze by OneLake availability. **M3:** seconds-fresh OTel serving | Fabric Eventhouse (KQL) |
| `platform/2-orchestration` | Control plane: 3 pipelines + 2 Activator rules | Fabric Data Factory, Activator |
| `platform/4-serving` | Direct Lake semantic model, report, Real-Time Dashboard | Power BI, KQL dashboards |
| `platform/5-governance` | RLS predicates, CLS grants, masking rules | Warehouse T-SQL security |
| `libs/fablab` | All reusable Python — specs, ingest, SCD2, mutate, Fabric REST | Python 3.12, pydantic |
| `workspaces/` | Environment-parameterised item promotion | `fabric-cicd`, `parameter.yml` |
| `tests/` | unit · contracts · integration · e2e | pytest |

---

## Key Decisions

### Decision 1: Bronze+Silver in a Lakehouse, Gold in a Warehouse

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-03 |
| **Confidence** | 0.95 — KB pattern + explicit KB capability matrix |

**Context:** The medallion layers must be placed across Fabric's two storage workloads. The DEFINE requires both streaming ingestion into Bronze (MUST) and RLS/CLS/masking proven on a Gold table (SHOULD, AT-018).

**Choice:** Bronze and Silver are Fabric **Lakehouses**; Gold is a Fabric **Warehouse**. Three separate items, promoted together.

**Rationale:** This is forced by platform capability, not preference. KB `03-architecture-patterns/patterns/lakehouse-vs-warehouse.md` states plainly:

- **Streaming ingestion** — "Supported via Spark Structured Streaming" in Lakehouse, "**Not supported natively**" in Warehouse → Bronze *must* be a Lakehouse.
- **Row-level security** — "Workspace roles only" in Lakehouse, "RLS + column-level + masking" in Warehouse → the governance criterion is **unsatisfiable** outside a Warehouse.
- Its own scenario table recommends exactly this split twice: "BI/analytics team (SQL-first) → Lakehouse bronze + Warehouse gold" and "Regulated industry → Warehouse for gold".

It also matches KB `medallion-fabric.md` **Pattern 2** ("Lakehouse + Warehouse, SQL-first gold") and respects its pitfall "Mix bronze/silver/gold in one lakehouse → separate lakehouses per medallion layer".

**Alternatives Rejected:**

1. **All-Lakehouse (Pattern 1)** — rejected because AT-018 becomes impossible; Lakehouse security is workspace-role granularity only.
2. **All-Warehouse** — rejected because Bronze cannot accept streaming ingestion natively, killing both CDC paths.
3. **Single Lakehouse with bronze/silver/gold schemas** — rejected by the KB pitfall, and it would collapse the per-layer access control the teaching goal needs.

**Consequences:**

- Accepted: two transformation languages (PySpark for Bronze→Silver, T-SQL/dbt for Silver→Gold), because one dbt run binds one adapter.
- Accepted: a Lakehouse→Warehouse hop, read via the SQL analytics endpoint.
- Gained: V-ORDER automatic on Warehouse write; full T-SQL DML and stored procedures for Gold; Direct Lake on both.

---

### Decision 2: Silver SCD2 by window function over the CDC log — NOT stage-and-compare

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-03 |
| **Confidence** | 0.85 — the *method* is sound and unchanged; the **source** of the change log was wrong at v1.0 |
| **Supersedes** | KB `04-data-warehouse/patterns/slowly-changing-dimensions.md` for CDC-sourced tables |
| **Revised** | 2026-12-04 (v1.1) — rebuilt on the delta change data feed |

> **What changed at v1.1.** v1.0 said SCD2 windows over "the append-only Bronze CDC log" and assumed
> Mirroring produced one. It does not: *"Fabric immediately merges incoming changes into the target
> delta table"*, and *"a matched update marks the previous target row as deleted through a deletion
> vector and writes a replacement row"* (`/fabric/mirroring/overview`, `open-mirroring-best-practices`).
> A mirrored table is a **current-state replica** — no operation column, no sequence, no commit
> timestamp. The window function had nothing to window over. The method survives; its input changes.

**Context:** The DEFINE requires SCD2 over CDC updates with **0 overlapping validity windows** (AT-004), applied to `production_runs`, whose `status` the mutator advances through `ProductionRunStatus`. Each CDC path presents a *different* change feed, and core Mirroring presents none at all, so the ordering key is path-specific.

**Choice:** Compute SCD2 in PySpark as a **window function over a row-level change feed**, with half-open intervals `[valid_from, valid_to)` where `valid_to = LEAD(...) OVER (PARTITION BY key ORDER BY <ordering key>)`. Do **not** use the KB's expire-then-insert stored procedure, and do **not** use `dbt snapshot`. The feed and its ordering key differ by path:

| Path | Feed | Ordering key | Before-images to drop |
|------|------|--------------|-----------------------|
| **M1 — Azure SQL via Mirroring** | **delta change data feed** on the mirrored database (ADR-14), read as `…/_change_data` through the Bronze shortcut | `_commit_version`, tie-broken by `_commit_timestamp` | `update_preimage` |
| **M2 — Postgres via Eventstream** | DeltaFlow `__dbz_*` metadata columns in the Eventhouse-sourced table | `__dbz_timestamp`, tie-broken by a source column — **the feed carries no LSN, sequence or transaction id** | `Pre_Update` |

Both paths are normalised to one internal contract by `changetype.py` (Pattern 2) before `build_scd2` sees them, so the notebook stays source-agnostic.

**Rationale:** The KB pattern and `dbt snapshot` are both **stage-and-compare**: they diff the dimension against the source's *current* state at run time. `ProductionRunStatus` is a multi-hop machine — `scheduled → in_progress → quality_check → completed`, with `halted` and `rework` cycles. Between two scheduled runs, a row can traverse several states. A stage-and-compare pass sees only the endpoints and **silently discards the intermediate versions**, so SCD2 would under-report history precisely on the transitions the mutator exists to produce.

Because CDC already delivers *every* transition as its own Bronze row, the complete history is present and SCD2 is a pure ranking problem. Two further benefits:

- **Non-overlap is structural, not asserted.** `valid_to` of version *N* equals `valid_from` of version *N+1* by construction, so AT-004's zero-overlap requirement cannot be violated by a logic bug — the test becomes a regression guard rather than the primary defence.
- **Idempotent and replayable.** Recomputing from the Bronze log yields byte-identical Silver, so a failed run is simply re-run — no watermark to corrupt, no partial-expire state.

The OSS edition reached the same conclusion independently (its DESIGN ADR-002 moved SCD2 off `dbt snapshot` for this exact reason), which is corroboration from a different platform.

**Alternatives Rejected:**

1. **KB stage-and-compare stored procedure** — rejected: loses intermediate versions; also needs a `row_hash` staging table that the CDC log makes redundant.
2. **`dbt snapshot`** — rejected for the same sampling reason, plus it would put SCD2 in the Warehouse, after the Lakehouse boundary where change rows live.
3. **Reading the mirrored tables directly, with no change feed** — rejected because it is *impossible*, not merely worse: the merge-in-place semantics above leave no history to read. This was v1.0's implicit assumption and it is the single correction that forced this revision.
4. **Delta CDF on the Bronze *Silver-facing* tables** — rejected where Bronze is already a change feed (M2): that would be a change feed of a change feed.

**Consequences:**

- Accepted: Silver SCD2 is a full recompute over the table's change history. Fine at lab scale (`production_runs` = 100 rows/tick); for large tables the recompute is bounded by partition pruning on `change_date`.
- Accepted: consecutive change rows whose *tracked* columns are unchanged must be collapsed, or spurious versions appear — handled by a `row_hash` + `LAG` filter in Pattern 1.
- Gained: deletes become a first-class terminal version (`is_deleted = true`) rather than a disappearance, satisfying AT-005's "absent from Silver core, history retained".
- **Accepted (v1.1): an update is two rows, not one.** Both feeds emit a before-image *and* an after-image for a single update — CDF as `update_preimage`/`update_postimage`, DeltaFlow as `Pre_Update`/`Post_Update` **sharing one `__dbz_timestamp`**. Failing to filter before-images doubles every version and corrupts `valid_from`/`valid_to`, which would break AT-004 by construction rather than by accident. Pattern 1 filters them before ranking.
- **Accepted (v1.1): the M1 feed costs money and must be switched on before the mutator runs.** CDF is a paid extended capability metered at 3 CU-hours on the `DataMovementIncrementalCopy` meter per *mirror*, and **it does not backfill** — enable it before first mutation or M1's history starts empty. Sequenced in ADR-14.
- **Accepted (v1.1): two residual evidence gaps, both labelled in the KB.** (a) No Microsoft sentence states in so many words that mirrored tables carry no change-metadata columns; it is a strong reading across the merge semantics, the per-source limitation pages, and Microsoft selling CDF separately to obtain row-level change visibility. (b) `_commit_version` is documented only as *"the Delta table version where the change was committed"* — **monotonicity is never stated**. The tie-break on `_commit_timestamp` exists so the SCD2 ordering does not rest on an undocumented property.

---

### Decision 3: Control plane strictly excludes both CDC paths

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-03 |
| **Confidence** | 0.95 — inherited and re-validated |

**Context:** The DEFINE requires both CDC paths to ingest with every Data Factory pipeline disabled (AT-006), and **0** pipelines orchestrating `mirror_*`/`cdc_*`/`otel_*` (AT-012).

**Choice:** Mirroring and Eventstream are managed always-on data planes. Data Factory owns exactly three things: file ingestion, the dbt job, and Delta maintenance. **Bronze→Silver is triggered by schedule on the Mirroring path and by Activator on the file path** — the split is forced, not stylistic:

| Bronze source | Trigger | Why |
|---------------|---------|-----|
| Mirroring + CDF (M1) | **15-minute schedule** | *"Shortcut-backed data"* emits **no OneLake events**, and M1's Bronze *is* shortcuts (ADR-4). Mirroring is not a Fabric job either, so Job events do not cover it |
| File ingestion (M1/M4) | **Activator** on `Microsoft.Fabric.OneLake.FileCreated` | Real files land at real paths, so events fire |
| Fabric-job-written Bronze | **Activator** on Job events | `ItemJobSucceeded`/`ItemJobFailed` |

**Rationale:** Mirroring and Eventstream have their own offset management, restart and schema-evolution behaviour. A pipeline polling them would duplicate what the platform already does continuously, and would fight the platform's recovery on failure. The absent orchestration is the teaching signal, enforced by `test_no_orchestration_for_streaming_paths.py`.

**Alternatives Rejected:**

1. **Pipeline polling mirror/Eventstream health hourly** — rejected: strictly worse than continuous Activator/monitoring, and teaches that streaming needs orchestration.
2. ~~**Scheduled Bronze→Silver cron** — rejected as the primary trigger.~~ **Reversed at v1.1:** it *is* the primary trigger on the Mirroring path, because no event source exists there. What DEFINE A-006 held as a fallback is now M1's design.
3. **Mirrored Database Change Feed connector → Eventstream → Activator** — a real alternative that reaches Activator with no shortcut and no OneLake event, so the earlier blanket claim "Activator cannot trigger M1's Silver" was **too strong and is withdrawn**. Not adopted for M1: it is **Preview**, and M1 already reads CDF from a PySpark notebook, for which the shortcut is mandatory anyway. Recorded as the event-driven upgrade path for M3.

**Consequences:**

- Accepted: M1's Bronze→Silver latency is bounded by the schedule interval (15 min), not by event latency. The "event-driven, not scheduled" story narrows to the file path, which must be stated in `README.md` so the asymmetry reads as a documented platform constraint rather than an oversight.
- Accepted: the no-events-for-shortcuts rule is **thinly sourced** — one page of four, the oldest `ms.date` (2025-12-14), worded *"aren't yet"*, and absent from the 2026-11-24 revisions. It may lapse. The schedule is correct today and the migration to events is a trigger swap, not a redesign.
- Unaffected: **AT-006 and AT-012 still pass by construction.** Nothing orchestrates Mirroring or Eventstream either way, which is the property those tests assert — the trigger change touches Bronze→Silver, not the ingest planes.

---

### Decision 4: Mirrored tables are consumed via shortcut, never copied

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-03 |
| **Confidence** | 0.90 |

**Context:** Mirroring lands Delta tables inside its own **MirroredDatabase** item, not inside `lh_bronze`. Bronze must present a uniform surface across all seven sources.

**Choice:** `lh_bronze` carries OneLake **shortcuts** to the MirroredDatabase tables under a `mirrored_azuresql/` prefix. No Copy activity, no duplication.

**Rationale:** A copy would defeat the entire point of zero-ETL and would need an orchestrating pipeline — violating ADR-003 and AT-012. Shortcuts make the mirrored tables appear in Bronze for Spark and the SQL endpoint at no storage or CU cost.

**Strengthened at v1.1 — the shortcut is mandatory, not merely tidy.** v1.0 argued it on elegance. Microsoft requires it for the feed ADR-2 depends on: *"To query CDF data, you must first create a Lakehouse shortcut pointing to the mirrored database table. You can't query CDF data directly from the mirrored database item."* So this decision is now load-bearing for M1's SCD2, and its confidence rises with it.

**Consequences:**

- Accepted: KB `shortcuts.md` limits apply — **shortcuts are read-only** ("Cannot write through a shortcut") and **cannot nest**. Silver must therefore write to its own Lakehouse, never back through Bronze. This is the correct direction anyway.
- Accepted: the two feeds publish **different and non-overlapping** change vocabularies — CDF's `_change_type`/`_commit_version`/`_commit_timestamp` versus DeltaFlow's `__dbz_*`. `libs/fablab/silver/changetype.py` normalises both into one internal contract so the Silver notebooks stay source-agnostic. Core Mirroring, without CDF, publishes **no** change metadata at all — which is why ADR-14 exists.
- Accepted: Bronze carries **two** shortcuts per mirrored source — one to the table and one to its `_change_data` folder. Manifest row 65 covers both.
- Gained: AT-001 passes "with no pipeline having run", which is the Mirroring demo in one sentence.

---

### Decision 5: One parameterised notebook per pattern, driven by `pipeline.yml`

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-03 |
| **Confidence** | 0.90 — ported principle, re-validated |

**Context:** 38 database tables plus 11 file tables would otherwise become ~50 near-identical notebooks.

**Choice:** Three notebooks total — `silver_scd2.py`, `silver_merge.py`, `bronze_files.py` — each taking a spec path parameter. All logic lives in `libs/fablab`, installed into the Spark environment. Per-table difference is declared in `pipelines/*/pipeline.yml`.

**Rationale:** Ports OSS decision 12, which solved duplication, discovery and import resolution at once. Notebooks become thin adapters; the logic is unit-testable outside Fabric (`tests/unit/` runs with no capacity), which is the only way the test pyramid works on a paid platform.

**Alternatives Rejected:** a notebook per table (50 files, 50 copies of the same bug); logic inside pipeline activities (untestable, invisible to Git diffing).

**Consequences:** Accepted: a spec-schema error affects many tables at once, mitigated by `test_pipeline_spec.py` validating every `pipeline.yml` against a pydantic model. Gained: `files_xlsx` differs from `files_parquet` by one line (`discovery: full_refresh`).

---

### Decision 6: File ingestion tracks ingested files, not a timestamp watermark

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-03 |
| **Confidence** | 0.85 — departs from the KB watermark pattern for a documented data hazard |

**Context:** AT-010. `rcd-data generate` overwrites `<table>/data.parquet` but does **not** clear prior `stream_*.parquet` files; upstream documents this as "the single most common source of confusing row counts".

**Choice:** An `ingest_control` Delta table keyed on `(pipeline, file_path, size_bytes, last_modified)`. Only unseen tuples are read. `data.parquet` being rewritten changes its size/mtime, so it is correctly re-ingested; `stream_*.parquet` already consumed is never re-read.

**Rationale:** KB `incremental-load.md` Pattern 1 uses a `max(watermark_column)` over a timestamp column. That fails here twice: `web_sessions` **has no timestamp column at all** (only `date`), and a timestamp watermark cannot distinguish an already-ingested stream file from a newly rewritten `data.parquet`. File identity is the only reliable key for this source.

**Alternatives Rejected:** timestamp watermark (fails on `web_sessions`, double-counts); path-only tracking (misses `data.parquet` rewrites); Structured Streaming `cloudFiles` auto-loader (would silently skip the rewrite, and adds an always-on stream for a per-tick batch source).

**Consequences:** Accepted: an extra control table to maintain and reset. Gained: AT-010's "never silently double-counts" is satisfiable, and `RUNBOOK.md` gets a single documented reset (`DELETE FROM ingest_control WHERE pipeline = ...`).

---

### Decision 7: `attendance` is excluded from Mirroring and ingested on a throttled schedule

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-03 |
| **Confidence** | 0.80 — resolves DEFINE Open Question 10 |

**Context:** `attendance` streams ~8,600 rows/tick — ~2.5M rows/day at a 300 s interval — which upstream flags as the one table worth watching. On Fabric this is CU and Mirroring-volume cost, not disk (AT-019).

**Choice:** `attendance` is **excluded from the Mirroring table selection**. It is ingested by a daily batch Copy into Bronze instead, and `docs/COST.md` records the measured difference.

**Rationale:** Mirroring bills on replicated volume and runs continuously; one HCM attendance table would dominate the lab's CU bill while teaching nothing the other eight ERP tables do not. Excluding it keeps the Mirroring demo honest (eight tables, continuous, cheap) and turns the cost decision into a documented teaching artifact rather than a surprise invoice.

**Alternatives Rejected:** mirror everything and accept the cost (obscures every other CU measurement in `COST.md`); drop `attendance` entirely (loses the only HCM-domain table and the volume-hazard lesson).

**Consequences:** Accepted: Bronze is no longer uniformly Mirroring-sourced for Azure SQL — one table arrives by batch, which must be documented in `pipelines/mirror_azuresql/README.md` so the asymmetry reads as deliberate. Gained: AT-019 has a defined pass condition.

---

### Decision 8: No V-ORDER on streaming Bronze; V-ORDER on Silver and Gold

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-03 |
| **Confidence** | 0.95 — direct KB rule |

**Context:** Maintenance must improve read performance without fighting the write path (AT-013).

**Choice:** `OPTIMIZE ... ZORDER BY` on Bronze without `VORDER`. `OPTIMIZE ... VORDER` on Silver. Gold gets V-ORDER automatically on Warehouse write.

**Rationale:** KB `quick-reference.md` pitfall is explicit: "Use V-Order on streaming tables → **Don't**; use V-Order on batch Delta tables." V-ORDER rewrites row groups, which is wasted and contended work against continuously appending CDC tables. KB `delta-lake-optimization.md` adds the hard rule: **never `CLUSTER BY` in Fabric** — `PARTITIONED BY` for partitioning, `ZORDER BY` inside `OPTIMIZE` for skipping.

**Consequences:** Accepted: Bronze reads are slower than they could be; irrelevant, since only Silver notebooks read Bronze. Gained: Power BI reads Gold at V-ORDER speed with no manual step.

---

### Decision 9: Terraform owns Azure; `fabric-cicd` owns Fabric items

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-03 |
| **Confidence** | **0.95** — raised from 0.80 at v1.1: this is Microsoft's published reference architecture, not an inference from provider gaps |

**Context:** AT-016 requires 0 portal steps and a second `apply` reporting 0 changes; AT-017 requires parameterised dev→test promotion.

**Choice:** Terraform provisions the Azure estate, the Fabric **capacity** and the **workspaces**. Every Fabric **item** (lakehouses, warehouse, eventstream, mirrored DB, pipelines, notebooks, semantic model) is a Git-committed definition deployed by `fabric-cicd` with `workspaces/parameter.yml`.

**Corrected at v1.1 — capacity comes from `azurerm`, not the Fabric provider.** `fabric_capacity` and `fabric_capacities` are **data sources only** in `microsoft/fabric` 1.15.1 (71 resources, 136 data sources); the provider cannot create a capacity, and trial capacity is explicitly unsupported. The resource that *does* create one is **`azurerm_fabric_capacity`** (`hashicorp/azurerm` 5.16.0, *"Manages a Fabric Capacity"*). So the split is cross-provider: `azurerm` creates the capacity, `data.fabric_capacity` reads it back for the workspaces. **AT-016's "0 portal steps" survives on this route and would have failed without it** (manifest row 27). Note the doc defect: Learn's own automation tutorial claims Terraform "manages capacities" while its own HCL only *reads* capacity through a data source — the provider wins over the tutorial.

**Rationale (restated at v1.1).** v1.0 reasoned defensively from provider gaps. Microsoft publishes **exactly this split** as its recommended architecture — *"two planes, two tools"*: a control plane in Terraform (capacities, workspaces and settings, domains, connections, tenant settings, RBAC, Git wiring) and a data plane in `fabric-cicd` (notebooks, lakehouses/warehouses, semantic models and reports, pipelines/dataflows, Variable Library values), with the guidance to *"provision the stable platform once with Terraform, then let volatile items flow continuously through Git and fabric-cicd"* (`/fabric/cicd/tutorial-end-to-end-automation`). The decision stands for a better reason than the one originally given, so A-008 is closed.

**Alternatives Rejected:** all-Terraform (blocked by provider gaps); all-`fabric-cicd` (cannot create Azure Postgres or Event Hubs); portal + docs (fails AT-016).

**Consequences:**

- Accepted: two provisioning tools and a documented handoff (Terraform outputs → `parameter.yml` inputs), automated in `make deploy`. Gained: environment-specific connections never appear in item definitions, which is exactly AT-017.
- Accepted: **three providers**, not two — `azurerm` (estate + capacity), `microsoft/fabric` (workspaces), and `fabric-cicd` (items).
- **Accepted (v1.1): a support-posture caveat worth stating in a portfolio piece.** The `microsoft/fabric` provider README says it is *"an open-source project that is NOT covered by the Microsoft Fabric or Microsoft support policies"*; its Registry tier is **partner**, not official, and there is no provider-wide GA label — maturity is per-resource through the `preview` flag, which **15 resources still require**, including `fabric_activator` (the resource is *not* named `fabric_reflex`, though the item type still is). ADR-9's own entry under `docs/decisions/` must record this rather than implying a fully supported toolchain.
- **Accepted (v1.1): `fabric-cicd` has no published lifecycle label.** No authoritative page calls it GA or preview and PyPI publishes no `Development Status` classifier. The defensible framing — and the only one the docs will support — is: Microsoft-owned, MIT, post-1.0 (v1.0.0 April 2026), called "official" by Learn, **no published support policy**. Do not write "GA".

---

### Decision 10: M1 leads with Azure SQL Mirroring despite thin SCD2

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-03 |
| **Confidence** | 0.80 — resolves DEFINE Open Question 2 |

**Context:** `production_runs`/`ProductionRunStatus` is the only lifecycle-backed table in the SQL Server set; Postgres holds four. M1's SCD2 therefore rests on one table at 100 rows/tick.

**Choice:** Keep M1 as scoped. `production_runs` is the SCD2 subject; `transactions` is the volume subject; `web_sessions` is the batch subject.

**Rationale:** One multi-hop lifecycle table is sufficient to *prove* the SCD2 pattern, and `ProductionRunStatus` is the richest machine available (two cycles: `halted→in_progress`, `rework→quality_check`), so it exercises repeated-state history that a simple linear machine would not. Mirroring is the most distinctive Fabric capability and deserves to lead the MVP. Promoting `cdc_postgres` into M1 would double MVP CDC surface against the vertical-slice principle.

**Consequences:**

- Accepted: M1's SCD2 demo is narrow; M2 widens it fourfold. The reversal is cheap because the two CDC paths share no code — `changetype.py` normalises both, so adding Postgres is a spec change plus an Eventstream item.
- **Accepted (v1.1): M1's history has a hard start line.** CDF does not backfill, so SCD2 history begins at the moment CDF is enabled. The `make` sequence must enable CDF **before** the mutator's first run, and `tests/e2e/test_spine.py` must assert a non-empty `_change_data` read before asserting on versions — otherwise a green pipeline can coexist with empty history.
- **Accepted (v1.1): "both paradigms on one source" is blocked, and it is the first thing a reader will try.** Azure SQL Database *"can't be mirrored if the database has enabled Change Data Capture (CDC)"*, and Eventstream's own Azure SQL CDC page states the converse: *"Don't enable mirroring in your Azure SQL database."* The two mechanisms are **mutually exclusive on one database**, and the common intuition that Mirroring is built on CDC is backwards. The dual-paradigm design still works — Mirroring on Azure SQL, Eventstream CDC on Postgres, two different servers — but `README.md` must say so explicitly, because the failure mode is silent at design time and loud at deploy time.

---

### Decision 11: Gold DDL lives in dbt, not in a bootstrap SQL script

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-04 (v1.1) |
| **Confidence** | 0.90 |

**Context:** v1.0's manifest row 66 (`platform/1-onelake/bootstrap/schemas.sql`) assumed Gold schemas would deploy alongside the Warehouse item.

**Choice:** `fabric-cicd` deploys the Warehouse as a **shell**; dbt creates every Gold schema and object. Row 66 is removed and its control-table half moves to row 67.

**Rationale:** *"Lakehouse and Warehouse are shell-only by default"* — Lakehouse definition publish deploys metadata/ALM only, **never tables or data**, and Warehouse schema publish needs `enable_warehouse_definition_publish` **plus a `.sqlproj`**. For `SQLDatabase` the docs are blunter still: DDL *"must be deployed separately with a DACPAC or a tool such as dbt."* Of the three available routes — wrap the SQL in a `.sqlproj` behind the feature flag, ship a DACPAC, or let dbt own it — dbt is the one Microsoft names, and dbt **already owns Gold** (ADR-1). Two tools creating objects in one schema is the configuration drift this lab exists to argue against.

**Alternatives Rejected:** `.sqlproj` + `enable_warehouse_definition_publish` (a second DDL owner, and the flag is off by default for a reason); DACPAC (a build artifact in a repo that has no other MSBuild step).

**Consequences:** Accepted: the Warehouse is empty until the first `dbt run`, so `make deploy` must order dbt before the semantic model refresh. Gained: one owner for Gold DDL, and the `.sqlproj`/DACPAC machinery never enters the repo.

---

### Decision 12: `dbt_project.yml` sits at the repository root, with models under `warehouse/`

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-04 (v1.1) |
| **Confidence** | 0.85 |

**Context:** v1.0 placed `warehouse/dbt_project.yml` in a monorepo alongside `infra/`, `platform/` and `libs/`. The native Fabric dbt Job on a **GitHub**-connected run requires `dbt_project.yml` at the **repository root** — *"Fabric doesn't currently support dbt projects located in a subdirectory"* — and no subdirectory setting is documented for that path.

**Choice:** Move **only the manifest file** to the repo root and point it at the existing tree: `model-paths: ["warehouse/models"]`, `test-paths: ["warehouse/tests"]`, `macro-paths: ["warehouse/macros"]`. Every dbt artifact stays under `warehouse/`. Keep the native dbt Job.

**Rationale:** The root rule constrains the location of one file, not the shape of the project, and dbt's path configuration exists precisely to decouple them. The three alternatives all cost more: moving the whole project to the root wrecks the monorepo layout; a second repository splits CI and promotion for one item; dropping the native dbt Job forfeits a Fabric capability the lab exists to demonstrate. **The 5,000-file import ceiling does not apply here** — it is an *import* limit on a mutually exclusive path (its own documented escape hatch is the GitHub-connected run), so the two rules never co-apply.

**Alternatives Rejected:** dbt project at the repo root wholesale; a dedicated dbt repo; pipeline + notebook instead of the dbt Job (loses the feature); **Azure DevOps** — its **Folder path** setting *does* allow `warehouse/dbt_project.yml` unchanged, and this is the right answer for an ADO shop, but it is rejected here because the lab's CI is GitHub Actions and adopting ADO for one item would fork the promotion story.

**Consequences:** Accepted: one file at the root whose header must explain why it is not in `warehouse/`, or the next reader "tidies" it back. Accepted: GitHub auth for the dbt Job is **classic PAT only** — not fine-grained, not an SPN — recorded in ADR-12's entry under `docs/decisions/` as a known rough edge. Accepted: the Job runtime ships **dbt-fabric 1.10.0 / dbt-core 1.11**, behind the 1.12.0 used locally, so `dbt_project.yml` must not use post-1.11 syntax.

---

### Decision 13: DeltaFlow CDC lands in the Eventhouse; Bronze reads it through a shortcut

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-04 (v1.1) |
| **Confidence** | 0.90 |
| **Supersedes** | v1.0's `cdc_postgres → Eventstream → Bronze Lakehouse` path |

**Context:** v1.0 routed M2's Postgres CDC straight from Eventstream into `lh_bronze`. That path is **not supported**.

**Choice:** `cdc_postgres → Eventstream (DeltaFlow) → Eventhouse → OneLake availability → Bronze shortcut`. The **Eventhouse becomes load-bearing at M2**, not M3.

**Rationale:** Two independent findings close the direct path. (1) *"Currently, only the Eventhouse, custom endpoint, and derived stream destinations support Eventstreams with associated schemas"* — and DeltaFlow **always** associates a schema, since it auto-registers with the Fabric Schema Registry. Lakehouse is therefore not a legal destination for a DeltaFlow stream. (2) Even for a schemaless stream Learn advises against it: *"using a lakehouse to receive such streaming data, such as database CDC data, isn't recommended"*, because the Lakehouse pins the first record's schema — extra columns are **silently dropped** and missing ones null-filled, which is the worst available failure mode for CDC. DeltaFlow's auto-table-creation and schema evolution are documented **for the Eventhouse specifically**.

**Alternatives Rejected:** direct-to-Lakehouse (unsupported for a schema'd stream, and advised against regardless); custom endpoint + a Spark consumer (hand-rolls what the Eventhouse does, and adds the orchestration ADR-3 forbids); keeping the legacy schemaless Eventstream experience to preserve the v1.0 arrow (silent column loss — the scope qualifier here is **"the existing/legacy experience"**, and designing onto a deprecated surface to save a diagram is indefensible).

**Consequences:** Accepted: **the milestone split moves.** M2 now provisions an Eventhouse, so M2's cost and CU floor rise and M3's shrink to the OTel path and the dashboard. Accepted: one more hop, so M2's Bronze freshness is Eventstream latency **plus** OneLake-availability lag. Accepted: Bronze is no longer uniformly "a Lakehouse thing" — two of its three source shapes arrive by shortcut, which `README.md` must frame as the OneLake point rather than an inconsistency. Gained: the Eventhouse earns its place twice, and M2 gets KQL over raw CDC for free.

---

### Decision 14: Opt into the paid delta change data feed on the mirrored database

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-04 (v1.1) |
| **Confidence** | 0.85 |

**Context:** ADR-2 needs a row-level change feed on the M1 Mirroring path, and core Mirroring provides none.

**Choice:** Enable the **delta change data feed** extended capability on the `mirror_azuresql` MirroredDatabase (`"enableDeltaChangeDataFeed": true` in `target.typeProperties`, or portal → Delta table management), shortcut `…/_change_data` into Bronze, and read it from Spark.

**Rationale:** It is the only documented way to obtain row-level change visibility from Mirroring. The feed's contract — `_change_type` ∈ {`insert`, `update_preimage`, `update_postimage`, `delete`}, `_commit_version`, `_commit_timestamp` — gives SCD2 a **version-based** ordering key, which is strictly better than DeltaFlow's timestamp-only metadata (ADR-2's M2 path has no sequence column at all). `UPDATE`/`MERGE` emit both images; `OPTIMIZE`/`REORG` emit nothing, so maintenance does not pollute history.

**Alternatives Rejected:** stay on core Mirroring and drop SCD2 from M1 (guts a MUST); Open Mirroring with a producer-written `__rowMarker__` (replaces a managed zero-ETL demo with a bespoke producer — and `__rowMarker__` is an **input** contract, which is exactly v1.0's error); swap M1 to the Postgres path (ADR-10 already weighed and kept Mirroring in the lead).

**Consequences:** Accepted: **the headline zero-ETL demo is no longer free.** 3 CU-hours on the `DataMovementIncrementalCopy` meter, billed per *mirror* and not per table; `docs/COST.md` must carry it as a line item, and AT-014's cost story must stop implying the Mirroring path costs nothing. Accepted: **enable before the mutator's first run** — CDF does not backfill (ADR-10). Accepted: the feed is enabled **per mirrored database**, not per table, so it covers all nine tables including `attendance`-adjacent volume; ADR-7's exclusion keeps that bounded. Accepted: **no page states this capability is GA** — do not label it so; the "generally available" line on the extended-capabilities page applies to extended capabilities as a *class*, not to CDF specifically. Accepted: whether a *mirrored* table's CDF read returns exactly those three columns is **unverified** — the generic Fabric CDF page names them, the Mirroring-specific CDF page never does — so `test_cdf_contract.py` asserts the column set at runtime rather than trusting it.

---

### Decision 15: F4 is the capacity floor; F2 is excluded

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-04 (v1.1) |
| **Confidence** | 0.95 |
| **Resolves** | DEFINE Open Question 1 |

**Context:** DEFINE Open Question 1 left F2 on the table as the cheapest lab SKU.

**Choice:** **F4 minimum**, scaling to F16 for Spark-heavy milestones.

**Rationale:** **Eventstream requires a minimum of F4** — a hard platform floor, independent of the KB's separate "don't run heavy Spark on F2" pitfall. Since Eventstream carries M2 and M3, F2 would cap the lab at M1. Mirroring compute is free on F2+ provisioned capacity (F0 is charged), so F4 keeps that property.

**Consequences:** Accepted: the floor is ~2× the cheapest option, which `docs/COST.md` must state as a platform requirement rather than a choice. Accepted: **pausing is not free and stopping is not pausing.** Mirroring storage is free to 1 TB per CU but **billed while the capacity is paused**, and a stop/start is *not* a pause — restarting replication **reseeds every table from scratch**, while a long pause may force a full reseed to release the source transaction log. AT-014 must therefore assert "0 rows lost **and** no unintended reseed", and `COST.md` must say that pausing *shifts* mirroring cost into storage rather than eliminating it.

---

### Decision 16: the document source moves to M5, and off Cosmos DB for MongoDB vCore

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-04 (v1.1) |
| **Confidence** | 0.75 |
| **Invalidates** | DEFINE assumption A-003 |

**Context:** v1.0 put Cosmos DB for MongoDB vCore in M2 behind the Eventstream MongoDB CDC connector.

**Choice:** Drop Cosmos vCore. Defer the document source to **M5**, to be served by **MongoDB Atlas or self-managed MongoDB**, whichever the connector wizard accepts at build time. M2 becomes Postgres CDC + Eventhouse.

**Rationale:** The source is supported by **neither** candidate connector. MongoDB CDC's wizard offers only *"MongoDB Atlas"* and *"MongoDB (Self-managed)"* — vCore is not listed. Azure Cosmos DB CDC is **NoSQL-API only** and **cannot capture deletes** (Latest Version Mode change feed), which alone would break the tombstone requirement. Cosmos DB *Mirroring* is likewise NoSQL-only and *"does not use Azure Cosmos DB's analytical store or change feed"*. Deferring beats substituting now: M2 already widens SCD2 fourfold through Postgres, the document source was its weakest link, and two of its prerequisites are unverified (**MongoDB CDC's replica-set requirement is never mentioned in the docs** either way).

**Alternatives Rejected:** self-managed MongoDB on ACI in M2 (adds a VM/container to Terraform and an unverified replica-set prerequisite to the critical path); Cosmos NoSQL via Mirroring (loses deletes, and duplicates M1's mechanism instead of demonstrating document CDC); drop the document source entirely (forfeits the multi-paradigm claim for good).

**Consequences:** Accepted: **DEFINE A-003 is invalidated and the DEFINE scope line must change** — this is the one correction that reduces committed scope rather than re-routing it. Accepted: `cdc_mongodb` leaves the M2 manifest and the architecture diagram. Gained: M2 ships on one new mechanism instead of two, and the eventual document source will be chosen against a live wizard rather than a doc page.

---

### Decision 17: workspace↔Git integration is a documented manual step, not an automated one

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-04 (v1.1) |
| **Confidence** | 0.85 |

**Context:** M1's goal says "Git integration + one deployment pipeline", and AT-016 requires **0 portal steps**.

**Choice:** Promotion runs **GitHub Actions → `fabric-cicd` → workspace**, which needs no workspace Git link at all. Workspace Git integration is documented as an **optional manual demo**, outside the automated path and outside AT-016's scope.

**Rationale:** **SPN-based Git connection to GitHub is unsupported — Azure DevOps only** for the automated flow. Two further traps confirm the direction: `fabric_workspace_git` **cannot be `terraform import`ed**, and the Fabric API lowercases ADO project and repo names, so they must be wrapped in `lower()` or the apply fails with *"provider produced inconsistent result after apply"*. Meanwhile `fabric-cicd` reads a local repository directory and needs no workspace Git link whatsoever — so the capability AT-016 actually cares about is already fully automated. Of the three options (accept one manual portal step and break AT-016; move to ADO; drop the workspace link), dropping it is the only one that keeps both the GitHub CI story and a truthful AT-016.

**Alternatives Rejected:** accept a single manual portal step (would make AT-016 fail on a technicality for a feature the pipeline does not use); switch to Azure DevOps (same fork of the promotion story rejected in ADR-12).

**Consequences:** Accepted: **the M1 goal wording must change in DEFINE** from "Git integration" to "Git-based promotion via `fabric-cicd`" — the capability is real, the mechanism is not workspace Git sync. Gained: AT-016's "0 portal steps" stays literally true.

---

### Decision 18: `find_replace` is paired with a Variable Library, because it cannot reach the Warehouse or the Eventhouse

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-04 (v1.1) |
| **Confidence** | 0.90 |

**Context:** AT-017 requires parameterised dev→test promotion with no dev connection surviving into test, and v1.0 put the whole burden on `workspaces/parameter.yml`'s `find_replace`.

**Choice:** `find_replace` keeps the item types it supports; a **Variable Library** carries environment values for the types it does not. AT-017's assertion narrows to **"100% of promotable items, with the documented exceptions enumerated"**.

**Rationale:** `fabric-cicd` 1.5.0 supports 34 item types but **does not apply `find_replace`** to nine of them — including **`Warehouse`** (this design's Gold), **`Eventhouse`** (M2 per ADR-13, M3 realtime) and **`Reflex`**, the legacy item-type name under which Activator still ships. Those are three of the design's most environment-specific items, so the gap is central rather than incidental. Learn recommends Variable Library over `find_replace` where both are possible, which makes the pairing the documented route rather than a workaround. AT-017 also cannot reach 100% of *all* items: **MongoDB CDC supports neither Git integration nor deployment pipelines** (moot here after ADR-16), and Activator items break Git/deployment pipelines when they use a Blob Storage source, a Power BI source, or a UDF action — a Lakehouse OneLake-events source, which is what this design uses, is **not** on that list.

**Consequences:** Accepted: two parameterisation mechanisms to document and test, and `parameter.yml` alone is no longer proof of AT-017. Accepted: `parameter.yml`'s legal top-level keys are exactly `extend`, `find_replace`, `key_value_replace`, `spark_pool`, `semantic_model_binding` — `$sqlendpointfqdn` is new in 1.5.0, and `$ENV:` needs `enable_environment_variable_replacement`. Accepted: every `fabric-cicd` deploy is a **full deploy with no commit diffs**, `token_credential` is **required** (DefaultAzureCredential and implicit notebook auth are no longer supported), and Notebook/Environment **Resources** are never deployed — so anything a notebook needs at runtime must come from the Environment item or OneLake, never from `resources/`.

---

## File Manifest

**M1 — 108 live manifest rows** (v1.0 had 107). Several rows are globs (`*.tf`, `001..010-*.md`), so the row count is deliberately *not* a file count; the earlier "95 files" figure conflated the two and is withdrawn. v1.1 delta: **−3 retired** (34, 35, 66), **+5 added** (118–121, 122–129). Dependencies cite row numbers, and the three retired rows are **struck through in place** so no later row number shifts.

> **Numbering vs build order.** Rows are numbered by *area* (docs → infra → sources → libs → items → specs → warehouse → serving → CI → tests) so the manifest reads as a tour of the repository and row numbers stay stable as M2–M5 append. **The authoritative build order is the topological sort of the Dependencies column, not the row sequence.** Five dependencies therefore point forward by design, each because a Fabric or Terraform object must exist before something can reference it: `26→29,30` (root module calls its child modules), `65→75` (a shortcut needs the MirroredDatabase's table list), `68→76` and `69→87` (a pipeline activity needs the notebook or dbt project it invokes), and `27→26` (the workspace reads the capacity `azurerm` creates — new at v1.1). Verified acyclic — `/build` must topologically sort before executing, not walk rows 1→121.

| # | File | Action | Purpose | Agent | Dependencies |
|---|------|--------|---------|-------|--------------|
| 1 | `README.md` | Create | Portfolio front door, architecture summary | @code-documenter | — |
| 2 | `Makefile` | Create | `infra`/`sources`/`mutate`/`deploy`/`test` targets | @shell-script-specialist | — |
| 3 | `pyproject.toml` | Create | Workspace root: ruff, pytest, mypy | @python-developer | — |
| 4 | `.env.example` | Create | All `RCD_*` + Fabric env vars | (general) | — |
| 5 | `.gitignore` | Create | tfstate, `.env`, `__pycache__` | (general) | — |
| 6 | `compose.yaml` | Create | Local only: generator, mutator, otel-collector | @shell-script-specialist | 4 |
| 7 | `docs/ARCHITECTURE.md` | Create | This design, reader-facing | @code-documenter | — |
| 8 | `docs/RUNBOOK.md` | Create | Boot order, reset procedures, AT-020 recovery | @code-documenter | — |
| 9 | `docs/COST.md` | Create | CU model, pause/resume, per-milestone bill | @fabric-architect | — |
| 10 | `docs/TEACHING.md` | Create | Narrative stage order | @code-documenter | 7 |
| 11 | `docs/TOOL_EVALUATION.md` | Create | 23-slot evaluation from Phase 0 | @fabric-architect | — |
| 12 | `docs/OSS_VS_FABRIC.md` | Create | Per-slot ported/improved/lost (stub in M1) | @fabric-architect | 7 |
| 13–22 | `docs/decisions/001..010-*.md` | Create | ADRs 1–10 above, one file each. **This is the decision log of record** — the inline ADRs in this document are the drafting surface; Build materialises them here | @fabric-architect | 7 |
| **— infra —** | | | | | |
| 23 | `infra/terraform/providers.tf` | Create | `azurerm` + `microsoft/fabric`, backend | @ci-cd-specialist | — |
| 24 | `infra/terraform/main.tf` | Create | RG, naming, tags, locals | @ci-cd-specialist | 23 |
| 25 | `infra/terraform/identity.tf` | Create | SPN, RBAC, Key Vault refs | @ci-cd-specialist | 24 |
| 26 | `infra/terraform/sources.tf` | Create | Azure SQL DB + ADLS module calls | @ci-cd-specialist | 24, 29, 30 |
| 27 | `infra/terraform/fabric.tf` | Create | 3 workspaces (`fabric_workspace`) + `data.fabric_capacity`. **Capacity itself is `azurerm_fabric_capacity` in `sources.tf`** — the Fabric provider cannot create one (ADR-9) | @ci-cd-specialist | 24, 26 |
| 28 | `infra/terraform/outputs.tf` | Create | Feeds `parameter.yml` (ADR-9 handoff) | @ci-cd-specialist | 26, 27 |
| 29 | `infra/modules/azure-sql/*.tf` | Create | Azure SQL DB, firewall, **mirroring-capable** tier; SAMI as the server's primary identity | @ci-cd-specialist | — |
| 30 | `infra/modules/adls/*.tf` | Create | Gen2 account + `landing/` filesystem | @ci-cd-specialist | — |
| 31 | `infra/terraform/envs/dev.tfvars` | Create | Dev sizing | @ci-cd-specialist | 24 |
| 32 | `infra/terraform/envs/test.tfvars` | Create | Test sizing | @ci-cd-specialist | 24 |
| 33 | `infra/terraform/envs/prod.tfvars` | Create | Prod sizing | @ci-cd-specialist | 24 |
| **— sources —** | | | | | |
| ~~34~~ | ~~`platform/0-sources/azuresql/01_enable_cdc.sql`~~ | **Removed v1.1** | Enabling CDC **blocks Mirroring** on the same database (ADR-10). Row numbers are kept so later dependencies do not shift | — | — |
| ~~35~~ | ~~`platform/0-sources/azuresql/02_enable_cdc_tables.sql`~~ | **Removed v1.1** | As above | — | — |
| 36 | `platform/0-sources/azuresql/03_grant_mirroring.sql` | Create | `CREATE LOGIN` (master) → `CREATE USER` → `GRANT SELECT, ALTER ANY EXTERNAL MIRROR, VIEW DATABASE PERFORMANCE STATE, VIEW DATABASE SECURITY STATE`. Dependency on the deleted row 34 is gone | @sql-server-dba | — |
| 37 | `platform/0-sources/generator/Dockerfile` | Create | rcd-data + ODBC 18 | @python-developer | — |
| 38 | `platform/0-sources/generator/entrypoint.sh` | Create | `generate` once → `stream` (AT-020 guard) | @shell-script-specialist | 37 |
| 39 | `platform/0-sources/README.md` | Create | Why the lab owns the estate | @code-documenter | — |
| **— mutator —** | | | | | |
| 40 | `services/mutator/Dockerfile` | Create | Mutator image | @python-developer | — |
| 41 | `services/mutator/entrypoint.sh` | Create | Loop with interval/jitter | @shell-script-specialist | 40 |
| 42 | `services/mutator/README.md` | Create | Why CDC is meaningless without it | @code-documenter | — |
| **— libs/fablab —** | | | | | |
| 43 | `libs/fablab/pyproject.toml` | Create | Installable package | @python-developer | — |
| 44 | `libs/fablab/src/fablab/__init__.py` | Create | Exports | @python-developer | 43 |
| 45 | `libs/fablab/src/fablab/config.py` | Create | Env + settings via pydantic | @python-developer | 44 |
| 46 | `libs/fablab/src/fablab/contracts.py` | Create | `PipelineSpec`, `TableSpec` models | @data-contracts-engineer | 45 |
| 47 | `libs/fablab/src/fablab/observability.py` | Create | Structured logging, run ids | @python-developer | 45 |
| 48 | `libs/fablab/src/fablab/silver/changetype.py` | Create | **Normalises Mirroring vs DeltaFlow change metadata** (ADR-4) | @spark-engineer | 46 |
| 49 | `libs/fablab/src/fablab/silver/scd2.py` | Create | **Window-function SCD2** (ADR-2, Pattern 1) | @spark-engineer | 48 |
| 50 | `libs/fablab/src/fablab/silver/merge.py` | Create | Delta upsert for current-state tables | @spark-engineer | 48 |
| 51 | `libs/fablab/src/fablab/ingest/discover.py` | Create | **File identity tracking** (ADR-6, Pattern 3) | @spark-engineer | 46 |
| 52 | `libs/fablab/src/fablab/ingest/files.py` | Create | Parquet/CSV/XLSX readers | @spark-engineer | 51 |
| 53 | `libs/fablab/src/fablab/ingest/delta.py` | Create | Bronze write + audit columns | @spark-engineer | 51 |
| 54 | `libs/fablab/src/fablab/lakehouse/maintenance.py` | Create | OPTIMIZE/ZORDER/VACUUM per ADR-8 | @lakehouse-architect | 45 |
| 55 | `libs/fablab/src/fablab/lakehouse/schemas.py` | Create | Bronze/Silver DDL from specs | @schema-designer | 46 |
| 56 | `libs/fablab/src/fablab/mutate/lifecycles.py` | Create | Wraps rcd-corp state machines | @python-developer | 45 |
| 57 | `libs/fablab/src/fablab/mutate/runner.py` | Create | Picks live rows, issues UPDATE/DELETE | @python-developer | 56 |
| 58 | `libs/fablab/src/fablab/fabric_api/client.py` | Create | Fabric REST auth + retry | @fabric-cicd-specialist | 45 |
| 59 | `libs/fablab/src/fablab/fabric_api/items.py` | Create | Item CRUD helpers | @fabric-cicd-specialist | 58 |
| 60 | `libs/fablab/src/fablab/fabric_api/deploy.py` | Create | `fabric-cicd` wrapper | @fabric-cicd-specialist | 58 |
| **— onelake —** | | | | | |
| 61 | `platform/1-onelake/lakehouse/bronze/definition/*.json` | Create | `lh_bronze` item | @fabric-architect | — |
| 62 | `platform/1-onelake/lakehouse/silver/definition/*.json` | Create | `lh_silver` item | @fabric-architect | — |
| 63 | `platform/1-onelake/warehouse/gold/definition/*.json` | Create | `wh_gold` item | @fabric-architect | — |
| 64 | `platform/1-onelake/shortcuts/adls_landing.json` | Create | File shortcut to ADLS `landing/` | @fabric-architect | 61, 30 |
| 65 | `platform/1-onelake/shortcuts/mirrored_azuresql.json` | Create | **Two shortcuts per table** — the table itself and its `_change_data` CDF folder, which is mandatory for Spark CDF reads (ADR-4, ADR-14) | @fabric-architect | 61, 75 |
| ~~66~~ | ~~`platform/1-onelake/bootstrap/schemas.sql`~~ | **Removed v1.1** | Warehouse deploys as a **shell**; Gold DDL moved into dbt (ADR-11). Control tables are row 67 | — | — |
| 67 | `platform/1-onelake/bootstrap/ingest_control.sql` | Create | `ingest_control` Delta table (ADR-6) | @spark-engineer | 61 |
| **— orchestration —** | | | | | |
| 68 | `platform/2-orchestration/pipelines/files_parquet/definition.json` | Create | Notebook activity + retry | @fabric-pipeline-developer | 76 |
| 69 | `platform/2-orchestration/pipelines/warehouse/definition.json` | Create | dbt Job activity | @fabric-pipeline-developer | 87 |
| 70 | `platform/2-orchestration/pipelines/maintenance/definition.json` | Create | OPTIMIZE/VACUUM sweep | @fabric-pipeline-developer | 54 |
| 71 | `platform/2-orchestration/activator/files_landed.json` | Create | **OneLake `FileCreated` event → file-ingest notebook** — renamed at v1.1: shortcut-backed Bronze emits no events, so this rule covers the **file branch only** (ADR-3) | @fabric-logging-specialist | 61 |
| 72 | `platform/2-orchestration/activator/pipeline_failed.json` | Create | Failure alert rule | @fabric-logging-specialist | 68 |
| 73 | `platform/2-orchestration/README.md` | Create | What the control plane does NOT own | @code-documenter | — |
| **— streaming (M1: mirroring only) —** | | | | | |
| 74 | `platform/3-streaming/mirroring/azuresql/definition.json` | Create | MirroredDatabase item, 8 tables, `enableDeltaChangeDataFeed: true` (ADR-14) | @fabric-architect | 29, 36 |
| 75 | `platform/3-streaming/mirroring/azuresql/tables.json` | Create | Table selection, `attendance` excluded (ADR-7) | @fabric-architect | 74 |
| **— notebooks —** | | | | | |
| 76 | `notebooks/bronze_files.py` | Create | Thin adapter → `fablab.ingest` | @spark-engineer | 52 |
| 77 | `notebooks/silver_scd2.py` | Create | Thin adapter → `fablab.silver.scd2` | @spark-engineer | 49 |
| 78 | `notebooks/silver_merge.py` | Create | Thin adapter → `fablab.silver.merge` | @spark-engineer | 50 |
| 79 | `notebooks/environment.yml` | Create | Spark env with `fablab` installed | @spark-engineer | 43 |
| **— pipelines (specs) —** | | | | | |
| 80 | `pipelines/README.md` | Create | Which paths are orchestrated, which are not | @code-documenter | — |
| 81 | `pipelines/mirror_azuresql/pipeline.yml` | Create | Spec: 8 tables, SCD2 subject, no orchestration | @data-contracts-engineer | 46 |
| 82 | `pipelines/mirror_azuresql/schema.yml` | Create | Transcribed from `docs/sources/sqlserver.md` | @data-contracts-engineer | 81 |
| 83 | `pipelines/mirror_azuresql/README.md` | Create | Why no DAG; why `attendance` is batch | @code-documenter | 81 |
| 84 | `pipelines/files_parquet/pipeline.yml` | Create | Spec: 6 tables, `session_id` PK override | @data-contracts-engineer | 46 |
| 85 | `pipelines/files_parquet/schema.yml` | Create | Transcribed from `docs/sources/parquet.md` | @data-contracts-engineer | 84 |
| 86 | `pipelines/files_parquet/README.md` | Create | Stale-stream-file hazard + reset | @code-documenter | 84 |
| **— warehouse (dbt) —** | | | | | |
| 87 | `dbt_project.yml` **(repo root)** | Create | `dbt-fabric` project; `model-paths: ["warehouse/models"]` etc. Root placement is forced by the dbt Job's GitHub rule (ADR-12) — the header must say so | @dbt-specialist | — |
| 88 | `warehouse/profiles.yml` | Create | Warehouse target, SPN auth. **Write from the adapter source, not from Learn** — no `driver:` key (1.10+ bundles `mssql-python`), `host` is the **Warehouse** host or use `workspace_id`, never the read-only SQL analytics endpoint | @dbt-specialist | 87 |
| 89 | `warehouse/models/sources/silver.yml` | Create | Silver sources + freshness | @dbt-specialist | 87 |
| 90 | `warehouse/models/gold/manufacturing/mart_production_yield.sql` | Create | **Cross-engine FK mart** (AT-008) | @dbt-specialist | 89 |
| 91 | `warehouse/models/gold/finance/mart_finance_volume.sql` | Create | Volume mart; **no balance claim** (trap) | @dbt-specialist | 89 |
| 92 | `warehouse/macros/fabric_table.sql` | Create | Warehouse table config macro | @dbt-specialist | 87 |
| 93 | `warehouse/tests/assert_scd2_no_overlap.sql` | Create | AT-004 regression guard | @data-quality-analyst | 90 |
| 94 | `warehouse/tests/assert_no_orphan_fk.sql` | Create | Cross-engine FK integrity | @data-quality-analyst | 90 |
| **— serving —** | | | | | |
| 95 | `platform/4-serving/powerbi/semantic_model/definition/*` | Create | Direct Lake model over Gold | @fabric-architect | 63 |
| 96 | `platform/4-serving/powerbi/reports/production_yield.json` | Create | AT-012 report | @fabric-architect | 95 |
| **— workspaces / cicd —** | | | | | |
| 97 | `workspaces/parameter.yml` | Create | Env substitutions (ADR-9). Keys limited to `extend`/`find_replace`/`key_value_replace`/`spark_pool`/`semantic_model_binding`; **does not cover Warehouse or Eventhouse** (ADR-18) | @fabric-cicd-specialist | 28 |
| 98 | `workspaces/dev/workspace.yml` | Create | Dev item set | @fabric-cicd-specialist | 97 |
| 99 | `workspaces/test/workspace.yml` | Create | Test item set | @fabric-cicd-specialist | 97 |
| 100 | `workspaces/prod/workspace.yml` | Create | Prod item set | @fabric-cicd-specialist | 97 |
| 101 | `.github/workflows/ci.yml` | Create | ruff, mypy, pytest unit+contracts | @ci-cd-specialist | 3 |
| 102 | `.github/workflows/terraform-plan.yml` | Create | Plan on PR, AT-016 idempotency check | @ci-cd-specialist | 23 |
| 103 | `.github/workflows/fabric-deploy.yml` | Create | `fabric-cicd` dev→test (AT-017) | @fabric-cicd-specialist | 97 |
| **— tests —** | | | | | |
| 104 | `tests/unit/test_scd2.py` | Create | Window SCD2 incl. multi-hop + dedupe | @test-generator | 49 |
| 105 | `tests/unit/test_changetype.py` | Create | Mirroring vs DeltaFlow normalisation | @test-generator | 48 |
| 106 | `tests/unit/test_discover.py` | Create | File identity, rewrite detection | @test-generator | 51 |
| 107 | `tests/unit/test_pipeline_spec.py` | Create | Every `pipeline.yml` validates | @test-generator | 46 |
| 108 | `tests/unit/test_lifecycles.py` | Create | Mutator transition legality | @test-generator | 56 |
| 109 | `tests/contracts/test_schema_matches_rcd_docs.py` | Create | **AT-011** schema drift guard | @data-contracts-engineer | 82, 85 |
| 110 | `tests/contracts/test_every_source_has_a_pipeline.py` | Create | Inventory vs `routing.py` | @data-contracts-engineer | 81 |
| 111 | `tests/contracts/test_no_orchestration_for_streaming_paths.py` | Create | **AT-012** structural guard | @data-contracts-engineer | 68 |
| 112 | `tests/integration/test_mirroring.py` | Create | AT-001, AT-002 | @test-generator | 74 |
| 113 | `tests/integration/test_files_parquet.py` | Create | AT-009, AT-010, AT-015 | @test-generator | 76 |
| 114 | `tests/integration/test_crossdb_join.py` | Create | **AT-007** mirrored join + lag | @sql-server-specialist | 90 |
| 115 | `tests/integration/test_terraform_idempotency.py` | Create | **AT-016** second-apply-zero-changes | @ci-cd-specialist | 23 |
| 116 | `tests/e2e/test_spine.py` | Create | AT-004, AT-005, AT-006, AT-014 | @test-generator | all |
| 117 | `tests/conftest.py` | Create | Fixtures, local Spark session | @test-generator | 43 |
| **118** | `platform/1-onelake/mirroring/enable_cdf.py` | Create | **New v1.1** — sets `enableDeltaChangeDataFeed` on the mirrored DB via REST, before the mutator's first run (ADR-14) | @fabric-architect | 75 |
| **119** | `workspaces/variables/variable_library.json` | Create | **New v1.1** — environment values for the item types `find_replace` cannot reach: Warehouse, Eventhouse, Reflex (ADR-18) | @fabric-cicd-specialist | 28 |
| **120** | `tests/contracts/test_cdf_contract.py` | Create | **New v1.1** — asserts the mirrored table's CDF column set at runtime, since the mirrored-table column contract is undocumented (ADR-14) | @test-generator | 118 |
| **121** | `tests/unit/test_changetype_vocab.py` | Create | **New v1.1** — locks both published DeltaFlow vocabularies and the case-insensitive normalisation (Pattern 2) | @test-generator | 44 |
| **122–129** | `docs/decisions/011..018-*.md` | Create | **New v1.1 — ADRs 11–18, one file each.** Rows 13–22 cover only ADRs 1–10; without these eight rows Build would emit ten decision files and **silently drop the eight decisions that carry the v1.1 corrections** | @fabric-architect | 7 |

**M2–M5 (interface-level, ~135 files) — resplit at v1.1.** The Eventhouse moved from M3 to M2 (ADR-13) and the document source moved from M2 to M5 (ADR-16), so M2 gains an item and loses a source:

- **M2** — `infra/modules/postgres-flex`, `platform/3-streaming/eventstream/cdc_postgres`, **the Eventhouse `kql_signals` with its update policies** (load-bearing here, not in M3), the Bronze shortcut over its OneLake-available tables, plus `pipelines/*/` specs and Silver entries. Still **no new Python** — `changetype.py` already normalises DeltaFlow.
- **M3** — `infra/modules/eventhubs`, `otel_signals` *into the existing Eventhouse*, Real-Time Dashboard, Activator freshness rules. Lighter than in v1.0, since the Eventhouse already exists.
- **M4** — `files_csv`/`files_xlsx` specs plus a Dataflow Gen2 item. Unchanged.
- **M5** — `platform/5-governance/{rls,cls,masking}`, the MLV head-to-head, the Airflow Job alternative, **the deferred document source** (MongoDB Atlas or self-managed, ADR-16), and `OSS_VS_FABRIC.md`.

---

## Agent Assignment Rationale

| Agent | Files Assigned | Why This Agent |
|-------|----------------|----------------|
| @fabric-architect | 9, 11, 12, 13–22, 61–65, 74, 75, 95, 96 | Owns workload selection and solution shape — exactly ADR-1/4/7 territory. Fabric item definitions and the Direct Lake model are architecture artifacts, not code |
| @spark-engineer | 48–53, 67, 76–79, 104–106 (co), 113 | Bronze→Silver is PySpark + Delta `MERGE`. The window-function SCD2 (ADR-2) is the single most delicate piece of logic in the build |
| @fabric-pipeline-developer | 68–70 | Data Factory pipeline definitions, activity wiring and retry policy are its stated domain |
| @fabric-cicd-specialist | 58–60, 97–100, 103 | Git integration, deployment pipelines and `fabric-cicd` parameterisation — AT-017 depends entirely on this |
| @ci-cd-specialist | 23–33, 101, 102, 115 | The only agent whose brief names **Terraform**. Azure estate IaC and the GitHub Actions plan/apply gates |
| @dbt-specialist | 87–92 | Silver→Gold is a dbt-fabric project; models, macros and project config |
| @data-contracts-engineer | 46, 81–85, 109–111 | Schema governance and producer/consumer contracts. The `schema.yml` files *are* data contracts, and the drift test (AT-011) is contract enforcement |
| @sql-server-dba | 34–36 | CDC enablement on Azure SQL is DBA work (`sp_cdc_enable_db`, capture instances, grants) |
| @sql-server-specialist | 66, 114 | T-SQL authoring and the three-part-name cross-database join whose plan must avoid materialisation (AT-007) |
| @test-generator | 104–108, 112, 113, 116, 117 | pytest suites and fixtures across unit/integration/e2e |
| @data-quality-analyst | 93, 94 | dbt test authoring and quality gates |
| @lakehouse-architect | 54 | Delta maintenance semantics — OPTIMIZE/ZORDER/VACUUM and the V-ORDER rule (ADR-8) |
| @schema-designer | 55 | Bronze/Silver DDL generation and dimensional shaping |
| @fabric-logging-specialist | 71, 72 | Activator rules and event-driven alerting are its domain |
| @python-developer | 3, 37, 40, 43–45, 47, 56, 57 | Plain Python: packaging, config, mutator logic |
| @shell-script-specialist | 2, 6, 38, 41 | Makefile, compose, entrypoints |
| @code-documenter | 1, 7, 8, 10, 39, 42, 73, 80, 83, 86 | All reader-facing documentation |
| (general) | 4, 5 | Trivial config files with no specialist domain |

**Not used, deliberately:** @fabric-ai-specialist (Copilot/ML explicitly out of scope), @fabric-security-specialist (M5 governance only — will own `platform/5-governance/`), @spark-streaming-architect (no Structured Streaming in M1; Eventstream is managed), @streaming-engineer (M2 Eventstream CDC), @sql-optimizer (reserved for tuning after measurement, not up-front).

---

## Code Patterns

### Pattern 1: SCD2 by window function over the change feed (ADR-2)

> **Revised at v1.1.** Two corrections: the input is a normalised **change feed** (CDF on M1,
> DeltaFlow on M2), not "the Bronze CDC log" — core Mirroring has no such log; and ranking is by
> the feed's ordering key, not by timestamp, because an update emits two rows that share a
> timestamp. `row_hash` dedupe stays **load-bearing**: Eventstream delivery is **at-least-once**.

```python
# libs/fablab/src/fablab/silver/scd2.py
from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

FAR_FUTURE = "9999-12-31 23:59:59"


def build_scd2(
    change_feed: DataFrame,
    key: str,
    tracked: list[str],
    order_col: str = "_ct_order",
    event_ts: str = "_ct_ts",
    change_type: str = "_ct",
    tie_break: tuple[str, ...] = (),
) -> DataFrame:
    """Derive SCD2 history from a normalised row-level change feed.

    Expects the output of changetype.normalise(): before-images are already
    filtered out, so every surviving row is a real version.

    Non-overlap is structural: valid_to of version N == valid_from of N+1.
    Consecutive rows whose tracked columns are unchanged are collapsed, so an
    unrelated column's update does not fabricate a version.
    """
    # Order by the normalised ordering key, never by timestamp alone: on the DeltaFlow
    # path an update's two rows share one __dbz_timestamp, and two updates can land in
    # the same millisecond. tie_break is mandatory there and ignored on the CDF path,
    # where _ct_order is a Delta version.
    #
    # NOTE: _commit_version is documented only as "the Delta table version where the
    # change was committed" -- monotonicity is NOT stated anywhere (ADR-2). The
    # _ct_ts tie-break means the ordering does not rest on that undocumented property.
    ordered = Window.partitionBy(key).orderBy(order_col, event_ts, *tie_break)

    hashed = change_feed.withColumn(
        "_row_hash", F.sha2(F.concat_ws("||", *[F.col(c).cast("string") for c in tracked]), 256)
    )

    # Collapse no-op changes: keep a row only when its hash differs from the previous.
    changed = (
        hashed.withColumn("_prev_hash", F.lag("_row_hash").over(ordered))
        .filter(F.col("_prev_hash").isNull() | (F.col("_row_hash") != F.col("_prev_hash")))
        .drop("_prev_hash")
    )

    return (
        changed.withColumn("valid_from", F.col(event_ts))
        .withColumn("valid_to", F.lead(event_ts).over(ordered))
        .withColumn("is_deleted", F.col(change_type) == F.lit("delete"))
        .withColumn(
            "is_current",
            F.col("valid_to").isNull() & (~F.col("is_deleted")),
        )
        .withColumn("valid_to", F.coalesce("valid_to", F.lit(FAR_FUTURE).cast("timestamp")))
        .withColumn("_version", F.row_number().over(ordered))
    )
```

### Pattern 2: Normalising CDF vs DeltaFlow change metadata (ADR-2, ADR-14)

> **Every identifier in v1.0's version of this pattern was invented.** `__change_type` with
> `{c,r,u,d}` does not exist, and `__rowMarker__` is an **input** contract for Open Mirroring's
> landing zone (values `0` Insert, `1` Update, `2` Delete, `4` Upsert — there is no `3`), not an
> output column, and it does not exist in database mirroring at all. The vocabularies below are
> transcribed from Learn and cross-checked against `MicrosoftDocs/fabric-docs`.

```python
# libs/fablab/src/fablab/silver/changetype.py
from enum import StrEnum

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


class ChangeType(StrEnum):
    INSERT = "insert"
    UPDATE = "update"
    DELETE = "delete"


#: (change-type column, ordering column, event-timestamp column, value map).
#:
#: WARNING -- the DeltaFlow vocabulary is published TWICE, incompatibly:
#:   * the DeltaFlow output-contract reference page gives Insert / Delete / Pre_Update /
#:     Post_Update and "the five metadata columns" (ms.date 2026-03-09);
#:   * all four connector pages give lowercase insert / update / delete and name two
#:     columns (ms.date 2026-11-24).
#: Both are authoritative Learn pages. The reference page is the only one with an explicit
#: "Valid values:" clause, but it is the SOLE source for its shape and carries
#: `ai-usage: ai-assisted`; the connector pages are eight months newer. Case sensitivity is
#: stated NOWHERE. So: normalise case-insensitively and accept BOTH shapes.
_DIALECTS: dict[str, tuple[str, str, str, dict[str, str]]] = {
    # Mirroring + delta change data feed (ADR-14). The ordering key is a VERSION.
    "cdf": (
        "_change_type",
        "_commit_version",
        "_commit_timestamp",
        {
            "insert": ChangeType.INSERT,
            "update_postimage": ChangeType.UPDATE,
            "delete": ChangeType.DELETE,
            # "update_preimage" is a before-image -- dropped below, never mapped.
        },
    ),
    # Eventstream DeltaFlow. There is NO LSN, sequence or transaction-id column, and an
    # update's two rows share one __dbz_timestamp -- hence the mandatory tie_break.
    "deltaflow": (
        "__dbz_operation",
        "__dbz_timestamp",
        "__dbz_timestamp",
        {
            "insert": ChangeType.INSERT,
            "post_update": ChangeType.UPDATE,
            "update": ChangeType.UPDATE,  # the connector pages' three-value spelling
            "delete": ChangeType.DELETE,
            # "pre_update" is a before-image -- dropped below.
        },
    ),
}

#: Before-image markers, lowercased. An update arrives as TWO rows; keeping the
#: before-image doubles every SCD2 version and corrupts valid_from/valid_to (ADR-2).
_BEFORE_IMAGES = ["update_preimage", "pre_update"]


def normalise(df: DataFrame, dialect: str) -> DataFrame:
    """Project a supported CDC dialect onto (_ct, _ct_order, _ct_ts).

    Keeps the Silver notebooks source-agnostic, so adding a CDC source is a spec
    change rather than a code change.
    """
    col, order_col, ts_col, mapping = _DIALECTS[dialect]
    lowered = F.lower(F.col(col).cast("string"))
    expr = F.create_map([F.lit(x) for kv in mapping.items() for x in kv])
    return (
        df.filter(~lowered.isin(_BEFORE_IMAGES))
        .withColumn("_ct", expr[lowered])
        .withColumn("_ct_order", F.col(order_col))
        .withColumn("_ct_ts", F.col(ts_col).cast("timestamp"))
    )
    # Unmapped operations deliberately survive with _ct = NULL rather than being
    # filtered: both vocabularies are only partly verified, so an unknown value must
    # fail loudly. tests/unit/test_changetype_vocab.py asserts zero NULL _ct.
```

### Pattern 3: File ingestion keyed on file identity (ADR-6)

```python
# libs/fablab/src/fablab/ingest/discover.py
from dataclasses import dataclass

from pyspark.sql import SparkSession
from pyspark.sql import functions as F

CONTROL_TABLE = "ingest_control"


@dataclass(frozen=True, slots=True)
class FileId:
    """Identity of an ingested file.

    Size and mtime are part of the key on purpose: `rcd-data generate`
    OVERWRITES <table>/data.parquet, so path alone would skip the rewrite,
    while a timestamp watermark would both miss it and re-read stale
    stream_*.parquet files.
    """

    path: str
    size_bytes: int
    last_modified: int


def unseen(spark: SparkSession, pipeline: str, candidates: list[FileId]) -> list[FileId]:
    seen = {
        (r.file_path, r.size_bytes, r.last_modified)
        for r in spark.table(CONTROL_TABLE).filter(F.col("pipeline") == pipeline).collect()
    }
    return [c for c in candidates if (c.path, c.size_bytes, c.last_modified) not in seen]


def mark_ingested(spark: SparkSession, pipeline: str, files: list[FileId], run_id: str) -> None:
    if not files:
        return
    rows = [(pipeline, f.path, f.size_bytes, f.last_modified, run_id) for f in files]
    spark.createDataFrame(
        rows, "pipeline string, file_path string, size_bytes long, last_modified long, run_id string"
    ).write.format("delta").mode("append").saveAsTable(CONTROL_TABLE)
```

### Pattern 4: Delta maintenance honouring the V-ORDER rule (ADR-8)

```python
# libs/fablab/src/fablab/lakehouse/maintenance.py
from pyspark.sql import SparkSession

# Fabric: PARTITIONED BY for partitioning, ZORDER inside OPTIMIZE for skipping.
# CLUSTER BY is NOT supported in Fabric — never emit it.


def optimize(spark: SparkSession, table: str, zorder: list[str], *, streaming: bool) -> None:
    """Compact a Delta table. V-ORDER is applied to batch tables only.

    KB pitfall: V-ORDER rewrites row groups, which is wasted and contended work
    against a continuously appending CDC table.
    """
    clause = f" ZORDER BY ({', '.join(zorder)})" if zorder else ""
    vorder = "" if streaming else " VORDER"
    spark.sql(f"OPTIMIZE {table}{clause}{vorder}")


def vacuum(spark: SparkSession, table: str, retain_hours: int = 168) -> None:
    spark.sql(f"VACUUM {table} RETAIN {retain_hours} HOURS")
```

### Pattern 5: Pipeline specification (configuration over code — ADR-5)

```yaml
# pipelines/mirror_azuresql/pipeline.yml
name: mirror_azuresql
source:
  system: azure_sql_database
  ingestion: mirroring          # declarative — NO orchestration (ADR-3)
  dialect: mirroring            # selects the changetype.py mapping
orchestrated: false             # asserted by test_no_orchestration_for_streaming_paths.py
bronze:
  lakehouse: lh_bronze
  prefix: mirrored_azuresql     # shortcut target, not a copy (ADR-4)
silver:
  tables:
    - name: production_runs
      key: id
      pattern: scd2             # → notebooks/silver_scd2.py
      tracked: [status, actual_qty, completed_at]
      zorder: [factory_location]
      partition_by: []          # 100 rows/tick — partitioning would hurt
      cross_engine_fk:          # documented in rcd-corp/docs/sources/sqlserver.md
        - column: product_sku
          references: postgres.products.sku
        - column: operator_id
          references: postgres.employees.id
    - name: transactions
      key: id
      pattern: merge            # current-state upsert
      zorder: [created_at]
      partition_by: [change_date]
      notes: >-
        Debits and credits do NOT balance and accounts have no
        chart-of-accounts table. Volume only — never claim reconciliation.
excluded:
  - name: attendance
    reason: ~2.5M rows/day — excluded from Mirroring per ADR-7; daily batch instead
```

---

## Data Flow

```text
1. GENERATE (once)   rcd-data generate --sink native   → DROP+recreate (AT-020 hazard)
2. GRANT             CREATE LOGIN → CREATE USER → ALTER ANY EXTERNAL MIRROR + SELECT
                     (NEVER sp_cdc_enable_db — CDC blocks Mirroring, ADR-10)
3. MIRROR            MirroredDatabase initial snapshot → Delta in its own item
3b. ENABLE CDF       enableDeltaChangeDataFeed on the mirror — BEFORE step 6, because
                     CDF does not backfill (ADR-14). Paid: 3 CU-h, per mirror.
4. SHORTCUT          lh_bronze/mirrored_azuresql/*  → the table
                     lh_bronze/mirrored_azuresql/…/_change_data → the CDF (mandatory)
5. STREAM            rcd-data stream (append-only INSERTs)  ─┐
6. MUTATE            mutator: UPDATE/DELETE via lifecycle    ─┴→ CDF emits
                     insert / update_preimage / update_postimage / delete
7. BRONZE            Mirroring merges in place; CDF records each change (no pipeline — AT-006)
8. TRIGGER           15-min schedule → silver notebook (no OneLake events on
                     shortcut-backed data — ADR-3; Activator covers the file branch)
9. SILVER            normalise(dialect) → build_scd2 / merge → lh_silver (V-ORDER)
10. GOLD             dbt Job → wh_gold marts (V-ORDER automatic) + tests
11. SERVE            Power BI Direct Lake over wh_gold
12. FEDERATE         T-SQL three-part join: wh_gold ⋈ mirrored Azure SQL (AT-007)
13. MAINTAIN         daily OPTIMIZE (ZORDER, no VORDER on Bronze) + VACUUM

BATCH BRANCH (parallel, orchestrated)
 A. rcd-data writes ADLS landing/parquet/<table>/{data,stream_*}.parquet
 B. File shortcut exposes landing/ in lh_bronze (Files — not SQL-queryable)
 C. pipeline files_parquet → notebooks/bronze_files.py
 D. discover.unseen() by (path, size, mtime) → read only new files (ADR-6)
 E. write Bronze + mark_ingested() → Silver merge → Gold
```

---

## Integration Points

| External System | Integration Type | Authentication |
|-----------------|------------------|----------------|
| Azure SQL Database | Mirroring (platform-managed) + SQLAlchemy/pyodbc for generator and mutator | SPN via Entra ID; connection string from Key Vault |
| ADLS Gen2 | OneLake file shortcut (read) + generator writes (write) | Workspace identity for the shortcut; SPN for the generator |
| Fabric REST API | `libs/fablab/fabric_api` + `fabric-cicd` | SPN client credentials, Fabric-scoped token |
| Azure Key Vault | Secret source for Terraform and runtime | Managed identity / SPN |
| GitHub Actions | CI + Terraform plan + `fabric-cicd` deploy | OIDC federated credential (no stored secret) |
| `rcd-corp` package | pip install; **repo unmodified** | n/a — env-var repointing only |
| Event Hubs *(M3)* | OTel collector `kafka` exporter → Eventstream | SAS / Entra |
| Azure Postgres Flex *(M2)* | Eventstream CDC connector → Eventhouse (ADR-13). Needs `wal_level=logical`, `max_worker_processes >= 16`, a restart, and `ALTER ROLE <user> WITH REPLICATION` | SPN + firewall, or a **streaming vNet data gateway** (a third gateway type, not the on-premises or Power BI one) |

---

## Testing Strategy

| Test Type | Scope | Files | Tools | Coverage Goal |
|-----------|-------|-------|-------|---------------|
| Unit | Pure logic, **no capacity required** | `tests/unit/*` | pytest + local pyspark | 85% of `libs/fablab` |
| Contracts | Structure and spec invariants, no capacity | `tests/contracts/*` | pytest | 100% of specs |
| Integration | One subsystem against live Fabric | `tests/integration/*` | pytest + Fabric REST | every ingestion path |
| E2E | Full spine, live | `tests/e2e/test_spine.py` | pytest | happy path + pause/resume |

**Every DEFINE acceptance test is covered:**

| AT | Covered by | Type |
|----|-----------|------|
| AT-001, AT-002 | `test_mirroring.py` | Integration |
| AT-003 | `test_cdc_postgres.py` *(M2)* — asserts landing in the **Eventhouse**, then via shortcut into Bronze (ADR-13) | Integration |
| AT-004 | `test_scd2.py` (multi-hop, cycles, dedupe) + `assert_scd2_no_overlap.sql` + `test_spine.py` | Unit + dbt + E2E |
| AT-005 | `test_scd2.py::test_delete_terminates_history` + `test_spine.py` | Unit + E2E |
| AT-006 | `test_spine.py::test_plane_separation` (disables all pipelines, then inserts) | E2E |
| AT-007 | `test_crossdb_join.py` (asserts one statement, no materialisation, lag < 60 s) | Integration |
| AT-008 | `assert_no_orphan_fk.sql` + `test_crossdb_join.py`. **The dbt test is the sole control:** Warehouse PK/UK/FK are `NOT ENFORCED` and `check` constraints are unsupported, so the engine will never reject an orphan row | dbt + Integration |
| AT-009 | `test_files_parquet.py::test_xlsx_full_refresh_no_duplicates` *(M4 subject, harness in M1)* | Integration |
| AT-010 | `test_discover.py` (stale stream files, `data.parquet` rewrite) + `test_files_parquet.py` | Unit + Integration |
| AT-011 | `test_schema_matches_rcd_docs.py` | Contract |
| AT-012 | `test_no_orchestration_for_streaming_paths.py` | Contract |
| AT-013 | `test_spine.py::test_optimize_halves_file_count` | E2E |
| AT-014 | `test_spine.py::test_capacity_pause_resume` — asserts **0 rows lost *and* no unintended reseed** (ADR-15); a stop/start is not a pause and reseeds every table | E2E |
| AT-015 | `test_pipeline_spec.py` + `test_files_parquet.py` (`session_id` PK) | Unit + Integration |
| AT-016 | `test_terraform_idempotency.py` + `terraform-plan.yml` | Integration + CI |
| AT-017 | `fabric-deploy.yml` dev→test, then grep for dev connections. Scope narrowed to **100% of promotable items, exceptions enumerated** — `find_replace` skips Warehouse/Eventhouse/Reflex, so the Variable Library covers them (ADR-18) | CI |
| AT-018 | `test_governance.py` *(M5)* | Integration |
| AT-019 | `test_spine.py::test_attendance_volume_envelope` | E2E |
| AT-020 | `test_mirroring.py::test_regenerate_fails_loudly` | Integration |

**Capacity-free tier matters:** unit + contract tests (13 of 14 M1 test files' content) run in CI with no Fabric capacity, so the paid platform is not in the inner development loop.

---

## Error Handling

| Error Type | Handling Strategy | Retry? |
|------------|-------------------|--------|
| Mirroring replication lag/stall | Activator rule alerts on staleness; `RUNBOOK.md` documents reseed | No — platform-managed |
| Eventstream connector failure | Platform restart + Activator alert | Platform |
| `generate` run while CDC active | Detect and **fail loudly** (AT-020); never silently continue | No — operator action |
| Spark notebook failure | Pipeline retry ×2 with exponential backoff; idempotent by design (ADR-2) so re-run is safe | Yes ×2 |
| Partial Silver write | Delta ACID: transaction fails atomically; full recompute on re-run | Yes |
| File unreadable / corrupt | Quarantine path, log, continue with remaining files; `ingest_control` not marked | Next run |
| Schema drift at source | Contract test fails in CI (AT-011); DeltaFlow handles additive evolution at Bronze | No — build break |
| dbt test failure | Pipeline fails; Gold keeps last good state (dbt is transactional per model) | No |
| Capacity throttling (>100% CU) | Backoff; `COST.md` runbook for pause/resize | Yes, backoff |
| Capacity rejection (>120% CU) | Background jobs rejected — alert and shed the batch branch first | Manual |
| Transient Fabric REST 429/5xx | `fabric_api/client.py` retry with jitter, `Retry-After` honoured | Yes ×5 |

---

## Configuration

| Config Key | Type | Default | Description |
|------------|------|---------|-------------|
| `RCD_SQLSERVER_URL` | str | — | Azure SQL connection (generator + mutator) |
| `RCD_POSTGRES_URL` | str | — | Azure Postgres connection *(M2)* |
| `RCD_MONGODB_URL` | str | — | MongoDB connection *(M5 — ADR-16)* |
| `RCD_OTLP_ENDPOINT` | str | — | Collector endpoint *(M3)* |
| `FABRIC_WORKSPACE_ID` | str | — | Target workspace, per environment |
| `FABRIC_CAPACITY_ID` | str | — | Capacity for pause/resume (AT-014) |
| `AZURE_CLIENT_ID` / `TENANT_ID` | str | — | SPN; secret via OIDC or Key Vault |
| `MUTATOR_INTERVAL_S` | int | `60` | Seconds between mutation batches |
| `MUTATOR_ROWS_PER_TICK` | int | `25` | Rows advanced per batch |
| `MUTATOR_DELETE_RATIO` | float | `0.05` | Fraction issued as DELETE (tombstones) |
| `GENERATOR_PROFILE` | str | `demo` | `demo` \| `standard`; never `loadtest` |
| `GENERATOR_TICK_S` | int | `300` | Stream interval — drives the `attendance` envelope |
| `SILVER_FULL_RECOMPUTE` | bool | `true` | SCD2 recompute mode (ADR-2) |
| `MAINTENANCE_VACUUM_HOURS` | int | `168` | VACUUM retention |

All tunables live in `pipeline.yml` / `.tfvars` / env — no values hardcoded in notebooks or models.

---

## Security Considerations

- **No secrets in Git.** Terraform reads Key Vault; GitHub Actions uses OIDC federated credentials; `fabric-cicd` resolves connections from `parameter.yml` per environment (AT-017 greps for leakage).
- **SPN least privilege.** Separate identities for Terraform (Azure contributor, scoped RG), generator/mutator (DML on source DBs only), and deployment (Fabric workspace admin on the target workspace only).
- **Source exposure is the real risk.** Eventstream CDC needs public reachability or vNet injection. M1 uses firewall rules scoped to known egress; `docs/RUNBOOK.md` states plainly that a public Azure SQL endpoint is a lab-grade compromise and names vNet injection as the production answer.
- **PII.** `customer_id` is indirect PII across several tables; `web_sessions.customer_id` is null for ~30%. M5 applies CLS and dynamic data masking on Gold (Warehouse-only capability — ADR-1) and proves it with AT-018.
- **GDPR-erasure framing.** The mutator's DELETE path models erasure; SCD2 retains history with `is_deleted`, so `RUNBOOK.md` must state that lab history retention is *not* a compliant erasure implementation.
- **Shortcut security inheritance.** Bronze shortcuts inherit the MirroredDatabase item's permissions; granting Bronze access grants the mirrored source's data. Documented in `platform/1-onelake/README.md`.

---

## Observability

| Aspect | Implementation |
|--------|----------------|
| Logging | `libs/fablab/observability.py` — structured JSON with `run_id`, `pipeline`, `table`, row counts; surfaced in notebook output and Fabric monitoring |
| Metrics | Fabric Capacity Metrics app for CU; per-run row counts and file counts written to a `pipeline_runs` Delta table feeding `COST.md` |
| Tracing | Not for M1 — the OTel path (M3) carries rcd-corp's own traces to the Eventhouse; lab-internal tracing is out of scope |
| Alerting | **Activator** rules: `files_landed` (file-branch trigger), `pipeline_failed` (alert), plus M3 freshness/staleness rules. Silver on the Mirroring path runs on a **schedule**, not an event (ADR-3). Still **never a scheduled pipeline polling the ingest planes** — that is the distinction AT-012 tests. Limits to respect: 500 rules per Activator item, 10,000 events/sec/rule, **50 Fabric-item activations per user per minute**, same-region requirement, and latency documented as *"up to 10 minutes"* |
| Lineage | Fabric's native item lineage for item dependencies; dbt manifest for model-level; `pipeline.yml` declares source→Bronze mapping and the cross-engine FKs |
| Cost | `docs/COST.md` records measured CU-seconds per milestone, with the `attendance` figure called out separately (ADR-7) |

---

## Pipeline Architecture

### DAG Diagram (control plane only — the streaming paths are absent by design)

```text
ACTIVATOR (event-driven, not scheduled)
  OneLake: lh_bronze table commit ──▶ notebook silver_scd2 / silver_merge
                                           │
                                           └──▶ pipeline: warehouse (dbt build)
                                                      │
                                                      └──▶ semantic model refresh
                                                           (metadata only — Direct Lake)

PIPELINE: files_parquet          (schedule: hourly)
  discover unseen files ──▶ bronze_files ──▶ mark_ingested ──▶ [emits OneLake event]

PIPELINE: maintenance            (schedule: daily 02:00 UTC)
  OPTIMIZE bronze.* (ZORDER, no VORDER) ──▶ OPTIMIZE silver.* (VORDER) ──▶ VACUUM

NOT PRESENT, DELIBERATELY (AT-012 asserts this):
  ✗ any pipeline for mirror_azuresql / cdc_* / otel_*
  ✗ any health-polling pipeline for Mirroring or Eventstream
```

### Partition Strategy

| Table | Partition Key | Granularity | Rationale |
|-------|---------------|-------------|-----------|
| `bronze.mirrored_azuresql.*` | none (platform-managed) | — | Mirroring owns layout; shortcut is read-only (ADR-4) |
| `bronze.transactions` | `change_date` | daily | 1,000 rows/tick; date pruning serves Silver recompute |
| `bronze.attendance` | `date` | daily | Largest table in the stack (~2.5M rows/day) — pruning is essential |
| `bronze.production_runs` | **none** | — | 100 rows/tick; partitioning this would create small-file churn for no gain |
| `bronze.web_sessions` | `date` | daily | **Only `date` exists — no timestamp column** |
| `silver.scd_production_runs` | none, ZORDER `factory_location` | — | Small; skipping beats partitioning |
| `silver.core_transactions` | `created_date` | daily | Matches Gold query predicates |
| `gold.*` | Warehouse-managed | — | Automatic V-ORDER on write |

Per KB `delta-lake-optimization.md`: `PARTITIONED BY` only — **`CLUSTER BY` is not supported in Fabric.**

### Incremental Strategy

| Model | Strategy | Key Column | Lookback |
|-------|----------|------------|----------|
| `bronze.mirrored_azuresql.*` | Platform CDC (zero-ETL) | — | n/a |
| `bronze.cdc_*` *(M2)* | Eventstream append | `_change_ts` | n/a |
| `bronze.files_parquet.*` | **File identity** (ADR-6), not timestamp | `(path, size, mtime)` | full landing scan |
| `bronze.files_xlsx.*` *(M4)* | Full refresh (overwrite) | — | n/a — source rewrites wholly |
| `silver.scd_*` | **Full recompute from CDC log** (ADR-2) | `key` + `_change_ts` | table history |
| `silver.core_*` | Delta `MERGE` upsert | business key | 7 days |
| `gold.mart_*` | dbt incremental, `merge` strategy | mart grain | 3 days |

### Schema Evolution Plan

| Change Type | Handling | Rollback |
|-------------|----------|----------|
| New column at source | DeltaFlow/Mirroring evolve Bronze additively; `schema.yml` must be updated or AT-011 fails the build | Drop from `schema.yml`; Bronze keeps the column harmlessly |
| Column renamed | Treated as drop+add; contract test fails loudly first (by design) | Revert `schema.yml` |
| Type widened | Bronze accepts; Silver cast made explicit in spec | Revert spec cast |
| Type narrowed/incompatible | Blocked at the contract test; needs a spec decision and a Silver migration | Revert spec |
| Column removed at source | Deprecate in `schema.yml`, keep Silver column nullable for one milestone, then drop | Re-add as nullable |
| Tracked-column set changed | SCD2 `row_hash` changes → recompute produces a new version boundary. Documented as expected, not a bug | Revert `tracked` list |

### Data Quality Gates

| Gate | Tool | Threshold | Action on Failure |
|------|------|-----------|-------------------|
| Bronze PK not null | Spark assertion in `ingest/delta.py` | 0 nulls | Fail the run, quarantine batch |
| Bronze row count vs rcd-corp formula | `test_files_parquet.py` | within documented envelope | Fail loudly — never silently double-count (AT-010) |
| Schema matches `rcd-corp/docs/sources/` | `test_schema_matches_rcd_docs.py` | exact | Fail CI (AT-011) |
| SCD2 no overlapping windows | `assert_scd2_no_overlap.sql` | 0 overlaps | Fail dbt build (AT-004) |
| Cross-engine FK integrity | `assert_no_orphan_fk.sql` | 0 orphans | Fail dbt build (AT-008) |
| Gold uniqueness + not-null | dbt generic tests | 0 violations | Fail dbt build |
| Silver freshness | dbt source freshness | < 60 s CDC / < 1 h batch | Warn, then alert via Activator |
| No orchestration for streaming paths | `test_no_orchestration_for_streaming_paths.py` | 0 found | Fail CI (AT-012) |
| `attendance` volume envelope | `test_spine.py` | within ADR-7 bound | Alert + `COST.md` note (AT-019) |

Soda Core and Great Expectations remain out of scope — dbt tests plus contract tests cover the MVP, as decided upstream.

---

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-12-03 | design-agent | Initial design from `DEFINE_FABRIC_LAKEHOUSE_LAB.md`. 10 ADRs, 117-row M1 file manifest, 5 code patterns, 20/20 acceptance-test coverage. **KB-forced the layer split** (ADR-1: streaming ingestion is Lakehouse-only, RLS/CLS/masking Warehouse-only, per `lakehouse-vs-warehouse.md`). **Deliberately departed from two KB patterns with stated reasons:** SCD2 moved off the KB's stage-and-compare procedure to a window function over the CDC log (ADR-2 — stage-and-compare loses `ProductionRunStatus` intermediate states), and file ingestion moved off the KB's timestamp watermark to file identity (ADR-6 — `web_sessions` has no timestamp column and a watermark cannot detect the `data.parquet` rewrite). Resolved DEFINE open questions 2 (ADR-10), 5 (`mart_production_yield` is flagship) and 10 (ADR-7, `attendance` excluded from Mirroring) |
| **1.1** | **2026-12-04** | **iterate-agent** | **Corrected against the re-validated `microsoft-fabric` KB (MCP Validated 2026-12-03).** v1.0 was written on a KB that was stale on all seven Fabric capabilities this design uses; the research pass refuted four load-bearing assumptions and confirmed two. **Architectural (`!`) change, applied in place** — problem, users and approach are unchanged, so the `< 30%` iterate threshold holds. **Rewrote ADR-2** (core Mirroring merges in place and exposes no change log; SCD2 now reads the paid delta change data feed, ordered by `_commit_version`, with before-images filtered), **ADR-3** (shortcut-backed data emits no OneLake events → schedule is M1's Bronze→Silver trigger, and the earlier "Activator cannot trigger Silver" claim is withdrawn as too strong), **ADR-4** (the shortcut is *mandatory* for CDF reads, not merely tidy), **ADR-9** (0.80 → **0.95**: the two-tool split is Microsoft's published reference architecture, and capacity moves to `azurerm_fabric_capacity`, which is what rescues AT-016's "0 portal steps"), **ADR-10** (CDF does not backfill → enable before first mutation; CDC and Mirroring are mutually exclusive on one database). **Added ADR-11…ADR-18:** Gold DDL into dbt (Warehouse deploys as a shell), `dbt_project.yml` at the repo root, DeltaFlow → **Eventhouse** (which moves the Eventhouse from M3 to **M2**), the CDF opt-in, the **F4** capacity floor, the document source deferred to M5 off Cosmos vCore, workspace Git integration out of the automated path, and `find_replace` paired with a Variable Library. **Rewrote Patterns 1 and 2** — every change-metadata identifier in v1.0 was invented (`__rowMarker__` is an Open Mirroring *input* contract; DeltaFlow publishes `__dbz_*` in two mutually incompatible published vocabularies, now both accepted case-insensitively). **Manifest:** retired rows 34, 35 (enabling CDC would have blocked Mirroring) and 66 (Warehouse ships as a shell) *in place* so no row number shifted; added rows 118–121; retargeted 27, 29, 36, 65, 71, 74, 87, 88, 97. **Restated AT-003, AT-008, AT-014, AT-017.** Design confidence 0.95 → 0.90, since three surviving facts rest on documented *absence* rather than a positive statement |

---

## Next Step

**Ready for:** `/build .claude/sdd/features/DESIGN_FABRIC_LAKEHOUSE_LAB.md`

**Blocked on first:** `DEFINE_FABRIC_LAKEHOUSE_LAB.md` carries four statements this revision
invalidated — A-003 (Cosmos vCore, ADR-16), Open Question 1's F2 option (ADR-15), AT-014's cost
assertion (ADR-15) and AT-017's "100% of items" (ADR-18) — plus an M1 goal that says "Git
integration" where the mechanism is now `fabric-cicd` promotion (ADR-17). Build against the
DEFINE as it stands and four acceptance tests are unreachable as written.
