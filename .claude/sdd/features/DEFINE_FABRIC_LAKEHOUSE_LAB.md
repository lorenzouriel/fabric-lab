# DEFINE: Fabric Lakehouse Lab

> A Microsoft Fabric medallion lakehouse ingesting RCD Corp's seven heterogeneous sources through two deliberately different CDC paradigms, provisioned by Terraform and promoted by `fabric-cicd`, built to be diffed against its OSS twin.

## Metadata

| Attribute | Value |
|-----------|-------|
| **Feature** | FABRIC_LAKEHOUSE_LAB |
| **Date** | 2026-12-03 · **revised 2026-12-04 (v1.1)** |
| **Author** | define-agent · v1.1 iterate-agent |
| **Status** | ✅ Complete (Designed) |
| **Clarity Score** | 14/15 (unchanged — v1.1 corrected *facts*, not clarity) |
| **v1.1 cascade** | Four statements were invalidated by `DESIGN` v1.1's verified-source corrections: **A-003** (scope reduction), **Open Question 1**, **AT-014**, **AT-017**. Open Questions 7 and 8 are now resolved. Each edit cites the ADR that forces it |
| **Input** | `BRAINSTORM_FABRIC_LAKEHOUSE_LAB.md` (Approach A, delegated approval) |
| **Sibling baseline** | `oss-lab/.claude/sdd/features/DEFINE_OSS_LAKEHOUSE_LAB.md` (14/15) |

---

## Problem Statement

A validated OSS lakehouse lab already exists for RCD Corp's seven-source landscape, but it demonstrates only self-managed engine competence: it teaches nothing about zero-ETL replication, capacity economics, governance or platform-native CI/CD, because none of those exist in the OSS stack. Rebuilding the same problem on Microsoft Fabric and Azure PaaS produces both the missing competence *and* the artifact neither lab can produce alone — a per-slot comparison showing what ported, what the managed platform improved, and what it genuinely took away.

---

## Target Users

| User | Role | Pain Point |
|------|------|------------|
| Lorenzo | Portfolio owner | Owns an OSS lakehouse artifact but nothing demonstrating managed-platform delivery — Mirroring, Direct Lake, governance, `fabric-cicd`, CU engineering |
| Lorenzo | Practitioner | No reusable Fabric reference architecture to lift into client or employer work; Fabric engagements currently start from scratch |
| Lorenzo | Learner | Mirroring vs Eventstream CDC, Eventhouse update policies, Direct Lake semantics, throttling/smoothing behaviour and `fabric-cicd` need hands-on operation, not reading |
| Students / team | Teaching audience | Fabric is taught feature-by-feature; no runnable stack shows one source landscape through every ingestion option with the trade-offs stated and the losses admitted |
| Reviewer / recruiter | Evaluator | Cannot judge platform *judgement* from a single-platform portfolio — and, unlike the OSS lab, **cannot stand this one up without a tenant**, so the written comparison carries the evidence instead |

**Known weakness (scored):** four of five personas are the same person. Their goals conflicted twice in Phase 0 of the OSS edition, and the documented tie-breaker (teaching correctness) is self-imposed rather than validated by an external stakeholder — see A-014.

---

## Goals

| Priority | Goal | Milestone |
|----------|------|-----------|
| **MUST** | Seven pipelines, one per source system, each landing data in Bronze | M1–M4 |
| **MUST** | Medallion on OneLake Delta: Bronze + Silver in a Lakehouse, Gold in a Warehouse | M1 |
| **MUST** | **Two CDC paradigms both live and documented** — Mirroring for Azure SQL DB, Eventstream CDC for Postgres and MongoDB | M1–M2 |
| **MUST** | CDC surfaces updates and deletes, not only inserts, driven by a mutator service | M1 |
| **MUST** | Silver implements SCD Type 2 over CDC updates | M1 |
| **MUST** | Mirroring and Eventstream paths run end to end with every Data Factory pipeline disabled — data plane separate from control plane | M1 |
| **MUST** | A single T-SQL query joins Gold to a mirrored database seconds behind its Azure SQL source, with no copy pipeline | M1 |
| **MUST** | A Gold mart joins Azure-SQL-sourced and Postgres-sourced entities that share no upstream table | M2 |
| **MUST** | The entire Azure estate is provisioned from Terraform with no portal steps | M1 |
| **MUST** | Workspace items deploy dev→test→prod via `fabric-cicd` with environment-parameterised connections | M1 |
| **MUST** | `rcd-corp` remains unmodified — repointing to Azure is configuration only | M1 |
| **SHOULD** | Power BI serves at least one Direct Lake dashboard from Gold | M1 |
| **SHOULD** | Contract tests fail on schema drift and on orchestration appearing in a streaming path | M1 |
| **SHOULD** | Eventhouse serves a Real-Time Dashboard under 10 s behind source | M3 |
| **SHOULD** | Streaming liveness and freshness alert from Activator, not from a scheduled pipeline | M3 |
| **SHOULD** | Delta small-file growth and its `OPTIMIZE` are observable | M3 |
| **SHOULD** | `docs/COST.md` states measured CU cost per milestone; the capacity pauses and resumes without data loss | M1 baseline → M5 complete |
| **SHOULD** | RLS, CLS and dynamic data masking enforced on ≥1 Gold table and proven by a test | M5 |
| **COULD** | Materialized Lake Views built head-to-head against dbt on one Gold mart | M5 |
| **COULD** | Apache Airflow Job as an alternative orchestration path, with its CU cost measured | M5 |
| **COULD** | `docs/OSS_VS_FABRIC.md` — per-slot ported / improved / lost | M5 |
| **COULD** | KB domains authored for the seven ungrounded or stale Fabric capabilities | M5 |
| **COULD** | Sensitivity labels and Purview integration beyond RLS/CLS/masking | M5 |

**Priority Guide:** MUST = the lab fails as a Fabric reference architecture without it · SHOULD = important, workaround exists · COULD = cut first.

---

## Success Criteria

- [ ] **7/7** pipelines land data in Bronze, one pipeline directory per source system
- [ ] **2** distinct CDC mechanisms are live simultaneously — **1** Mirroring, **2** Eventstream CDC sources
- [ ] **0** Data Factory pipelines orchestrate any `mirror_*`, `cdc_*` or `otel_*` path, asserted by a contract test
- [ ] Both CDC paths ingest ≥1 row with **every** pipeline disabled, proving plane separation
- [ ] CDC surfaces **≥1 update and ≥1 delete** per CDC source within 10 minutes of the mutator starting
- [ ] Silver SCD2 produces **≥2 versions** of ≥1 `production_runs` row, with **0** overlapping validity windows
- [ ] **1** T-SQL statement returns rows joining Gold to a mirrored table, with mirror lag **< 60 s** at query time
- [ ] **1** Gold mart joins ≥1 Azure-SQL-sourced and ≥1 Postgres-sourced entity
- [ ] `terraform apply` from clean state reaches a working estate in **≤ 2** commands with **0** portal steps, and a second `apply` reports **0** changes
- [ ] `fabric-cicd` promotes **100% of promotable** workspace items dev→test→prod with **0** hardcoded connection strings, exceptions enumerated (v1.1 — `find_replace` cannot reach Warehouse/Eventhouse/Reflex; a Variable Library covers them, DESIGN ADR-18)
- [ ] **0** modifications to the `rcd-corp` repository; **≥4** sinks repointed by environment variable alone
- [ ] **≥1** Power BI Direct Lake report renders from Gold with **0** import steps
- [ ] Eventhouse dashboard lag **< 10 s p95**, measured source-commit to dashboard-visible
- [ ] Delta file count per Bronze table drops **≥50%** after `OPTIMIZE`, with identical row count
- [ ] Contract test fails (non-zero exit) when a `schema.yml` column is renamed
- [ ] **0** orphan foreign keys and **0** null primary keys in Silver core models, asserted by tests
- [ ] RLS/CLS/masking: a restricted principal sees **0** rows outside its scope and **0** unmasked PII values
- [ ] `docs/COST.md` reports measured CU-seconds per milestone, and capacity pause→resume loses **0** rows
- [ ] `attendance` ingestion stays within its documented volume envelope or fails loudly — **never** silently accrues ~2.5M rows/day of CU cost

---

## Acceptance Tests

| ID | Scenario | Given | When | Then |
|----|----------|-------|------|------|
| AT-001 | Mirroring happy path | Azure SQL DB holds `production_runs`, mirroring configured | Initial snapshot completes | `bronze` mirrored table row count equals source, keyed on `id`, with **no pipeline having run** |
| AT-002 | Mirroring incremental | Mirror is caught up | A row is inserted into `dbo.transactions` | The row appears in the mirrored Delta table within 60 s |
| AT-003 | Eventstream CDC insert | Postgres CDC connector running | A row is inserted into `public.orders` | A change row with change-type `insert` reaches Bronze within 60 s |
| AT-004 | **CDC update → SCD2** | Bronze holds a `production_runs` row in a non-terminal status | Mutator advances it via `ProductionRunStatus` (`scheduled`→`in_progress`) | `silver.scd_production_runs` holds 2 versions with non-overlapping `valid_from`/`valid_to` |
| AT-005 | CDC delete → tombstone | A row exists in Bronze and Silver | Mutator issues a `DELETE` (erasure framing) | A delete change row lands; the row is absent from Silver core while its SCD2 history is retained |
| AT-006 | **Plane separation** | Full stack healthy | **Every Data Factory pipeline is disabled**, then rows are inserted into Azure SQL and Postgres | Both still reach Bronze; only dbt and maintenance stop advancing |
| AT-007 | **Cross-database join** | Gold Warehouse populated, Azure SQL mirrored | One T-SQL statement joins `gold.mart_production_yield` to the mirrored `dbo.quality_checks` | Rows return with no intermediate materialisation and no copy pipeline |
| AT-008 | **Cross-system mart** | Bronze holds Azure SQL `production_runs` and Postgres `products`/`employees` | `mart_production_yield` is built | Rows reconcile runs to product SKU and operator across two engines sharing no upstream table — the documented cross-engine FK |
| AT-009 | XLSX full refresh | `bronze.budgets` holds N rows from a prior run | rcd-corp rewrites `budgets.xlsx` and ingestion reruns | `bronze.budgets` holds the workbook's current count exactly — **no duplicates** |
| AT-010 | Stale stream-file hazard | `output/parquet/` holds `stream_*.parquet` from a prior session | `rcd-data generate` runs, then `files_parquet` ingests | Row count matches the documented expectation, or the run fails loudly — **never** silently double-counts |
| AT-011 | Schema drift guard | `pipelines/mirror_azuresql/schema.yml` matches `rcd-corp/docs/sources/sqlserver.md` | A column is renamed in `schema.yml` | `test_schema_matches_rcd_docs.py` fails, naming the offending column |
| AT-012 | Structural guard | No orchestration exists for `cdc_postgres` | A pipeline activity referencing it is added | `test_no_orchestration_for_streaming_paths.py` fails |
| AT-013 | Compaction | A Bronze table has >200 small files from streaming commits | The maintenance pipeline runs `OPTIMIZE` | File count drops ≥50% with identical row count and queryable history |
| AT-014 | **Capacity pause/resume** | Mirror caught up, Eventstream running, rows arriving | Capacity is **paused** for 10 min (a *stop/start* is a different operation and is out of scope for this test), then resumed | Mirroring and Eventstream resume from their own offsets; Bronze gains **0** duplicate primary keys, loses **0** rows, **and no table is reseeded** — restarting replication reseeds every table from scratch, and a long pause can force a full reseed to release the source transaction log. **Pausing also does not make mirroring free:** storage is billed while paused (DESIGN ADR-15) |
| AT-015 | Non-`id` primary key | `web_sessions` is the only table keyed on `session_id` | `files_parquet` ingests it | Bronze is keyed on `session_id`; the generic ingester never assumes `id` |
| AT-016 | **Terraform idempotency** | Estate provisioned from clean state | `terraform apply` is run a second time with no edits | **0** changes reported; no resource recreated |
| AT-017 | **CI/CD promotion** | Items validated in dev | `fabric-cicd` deploys dev→test | **100% of promotable items** land in test bound to **test** connections, with no dev connection string present. Narrowed at v1.1: `find_replace` is **not applied** to `Warehouse`, `Eventhouse` or `Reflex` (Activator's item-type name) among nine excluded types, so those are parameterised by a **Variable Library** instead, and the enumerated exceptions must be listed in the test (DESIGN ADR-18) |
| AT-018 | **Governance enforcement** | RLS, CLS and masking applied to a Gold table | A restricted principal queries it | **0** out-of-scope rows returned, **0** unmasked PII values, and the unrestricted principal still sees everything |
| AT-019 | **Volume/cost guard** | `attendance` streaming at ~8,600 rows/tick | A full day of streaming elapses at the configured interval | Ingested volume matches the documented envelope, and `docs/COST.md`'s CU figure for that table is within its stated tolerance |
| AT-020 | Capture vs regenerate | Mirroring/CDC capturing `dbo.production_runs` | `rcd-data generate` runs (DROP + recreate) | The documented failure mode occurs and `RUNBOOK.md` states the recovery; data is never silently lost |

---

## Out of Scope

- **Self-hosted Debezium, Kafka, Flink, Trino, ClickHouse, MinIO, Nessie, Apicurio, Superset, Grafana, DuckDB** — all replaced by managed equivalents or removed as slots
- **Apache Iceberg as the write format** — Delta is OneLake-native; Iceberg readability comes free via virtualization, which emits V2 and so cannot carry the OSS lab's v3 choice
- **True query-out federation to live external systems** — Fabric mirrors data in; the criterion is restated as AT-007, not dropped
- **Git-like data branching / Nessie-style write-audit-publish** — no Fabric equivalent; deployment pipelines and zero-copy clone are partial substitutes only
- **The `loadtest` profile** (200M+ rows) and its chunked tables `app_logs`, `api_requests`, `machine_telemetry`
- **Fabric SQL Database and Cosmos DB in Fabric as *sources*** — the lab's premise is a heterogeneous landscape *outside* the platform; sources inside Fabric make the ingestion problem disappear
- **Copilot, AI Skills and ML models** — no stated consumer; KB section 08 stays unused
- **Full Microsoft Purview deployment** beyond sensitivity labels
- **On-premises data gateway** — serves neither Mirroring nor Eventstream CDC; sources moved to Azure instead
- **Reverse ETL and API serving from Gold** — explicitly deselected upstream; no consumer needs it
- **Materialized Lake Views as the primary transformation engine** — adopted only as an M5 head-to-head (COULD)
- **Multi-tenancy, private endpoints and network hardening beyond what CDC reachability requires** — single-owner lab
- **High availability and disaster recovery** — single-region, single-capacity throughout
- **Modifications to the `rcd-corp` repository** — consumed as a pip-installable generator

---

## Constraints

| Type | Constraint | Impact |
|------|------------|--------|
| Cost | Fabric capacity bills in CU-seconds, smoothed over 24 h; throttling above 100%, rejection above 120% | **The binding constraint is a flow, not a ceiling** — the inverse of the OSS lab's 15 GB RAM. Always-on Mirroring/Eventstream/Eventhouse accrue continuously. Forces `docs/COST.md`, pause/resume, and AT-014/AT-019 |
| Cost | `attendance` streams ~8,600 rows/tick — ~2.5M rows/day at a 300 s interval; upstream calls it "the one table worth watching" | A disk hazard in OSS becomes a **CU and Mirroring-volume hazard** here. Drives AT-019 |
| Technical | Eventstream CDC requires publicly reachable sources or connector vNet injection | **Sources must live in Azure PaaS.** The OSS decision "the lab owns its source containers" becomes "the lab owns its Azure source estate" |
| Technical | One dbt run binds one adapter | Lakehouse and Warehouse models cannot share a run → Spark for Bronze→Silver, `dbt-fabric` for Silver→Gold |
| Technical | DeltaFlow and some Mirroring extended capabilities are **preview** | A GA fallback is required per path; if Postgres DeltaFlow is unacceptable, Mirroring for Postgres is the fallback — which weakens the dual-paradigm goal |
| Technical | OneLake Iceberg virtualization is read-only, emits V2, needs Parquet files and <5,000 commits | No Iceberg V3 features; streaming writes require compaction before conversion |
| Technical | Cosmos DB Mirroring is NoSQL-API-only | MongoDB must use Eventstream CDC or Open Mirroring |
| Technical | Spark on F2 is a documented KB pitfall | The Silver notebooks set the capacity floor; SKU choice is Open Question 1 |
| Technical | Airflow Job bills on environment uptime, not per DAG run | An always-on Airflow is a standing CU drain — hence Data Factory primary, Airflow as a measured M5 comparison |
| Data | **Sources are insert-only** (`if_exists="append"`); state machines resolve to terminal states at generation time | A mutator service is mandatory, or CDC updates, SCD2, `MERGE` and tombstones are all untestable. Neither Mirroring nor Eventstream creates changes that never happened |
| Data | **`production_runs` is the only lifecycle-backed table in the SQL Server set** (`ProductionRunStatus`); Postgres holds four (`orders`, `tickets`, `shipments`, `leads`) | M1 leads with Azure SQL, so M1's SCD2 rests on a **single table at 100 rows/tick**. Valid but thin — see Open Question 2 |
| Data | `rcd-data generate` does `DROP` + recreate (`if_exists="replace"`) | Conflicts with active Mirroring/CDC capture; generator runs once then switches to `stream`. Drives AT-020 |
| Data | `generate` does not clear `output/parquet/`; stale `stream_*.parquet` persists and keeps being read | Upstream names this the most common source of confusing row counts; batch ingestion needs offset tracking and a documented reset. Drives AT-010 |
| Data | `web_sessions` has **no timestamp column**, only `date`; PK is `session_id`, not `id` | Event-time watermarking impossible for that table; the generic ingester must not assume `id` |
| Data | `transactions` debits/credits **do not balance**; accounts are opaque `ACC-NNNN` with no chart-of-accounts table | A reconcilable finance mart is not buildable — this is transaction *volume* for pipeline testing. Avoids a Gold-layer trap |
| Data | `ab_test_exposures.session_id` is a fresh UUID and **does not join** to `web_sessions`; `web_sessions.utm_campaign` is **not** a `campaigns.id` | Two documented join traps; naive joins return nothing |
| Product | Must serve four purposes at once: portfolio, reference architecture, learning, teaching | Conflicts are real and surfaced twice in the OSS edition; teaching correctness is the documented tie-breaker (A-014) |
| Product | Unlike the OSS lab, a reviewer **cannot** stand this up without a tenant and capacity | Reproducibility shifts from "clone and run" to "Terraform + `fabric-cicd` + a written comparison" |

---

## Technical Context

| Aspect | Value | Notes |
|--------|-------|-------|
| **Deployment Location** | `fabric-lab/` (greenfield). `infra/` Terraform; `platform/N-*/` by runtime layer; `pipelines/<source>/` by source; `libs/fablab/` all Python; `notebooks/` Spark; `warehouse/` dbt; `workspaces/` fabric-cicd; `services/mutator/` | Hybrid layer+source axis ported from the OSS edition; ~230 planned files, ~95 in M1 |
| **KB Domains** | `microsoft-fabric`, `medallion`, `lakehouse`, `data-modeling`, `dbt`, `spark`, `streaming`, `data-quality`, `sql-server`, `postgresql`, `terraform`, `cicd-github-actions`, `python`, `testing`, `sql-patterns`, `cloud-platforms` | 16 domains apply (OSS edition: 13) |
| **KB Gaps** | **Mirroring, Eventstream/DeltaFlow CDC, Materialized Lake Views, Activator, `fabric-cicd` pattern, dbt-on-Fabric pattern, Fabric Terraform provider** | **Different in kind from the OSS gaps: the KB is *stale*, not silent.** `microsoft-fabric` is `mcp_validated: 2026-03-26` and its quick-reference decision matrix has **no Mirroring row at all** — the most architecturally significant capability here. Design must author these or accept that Build grounds on outdated guidance |
| **IaC Impact** | **New, and load-bearing** — Terraform for Azure Postgres Flexible Server, Azure SQL DB, Event Hubs, ADLS Gen2, identity/RBAC, **the Fabric capacity via `azurerm_fabric_capacity`** and Fabric workspaces; plus ~45 Fabric item definitions and `fabric-cicd` parameterisation. *(v1.1: Cosmos vCore removed per A-003)* | The OSS edition had no cloud IaC at all. Here the sources *are* cloud resources, so IaC moves from absent-and-optional to prerequisite |

---

## Data Contract

### Source Inventory

| Source | Azure service | Type | Volume (demo → standard) | Freshness | Ingestion | Owner |
|--------|---|------|--------|-----------|---|-------|
| RCD ERP | Azure SQL Database | OLTP, 9 tables | ~54k → ~2M rows | continuous | **Mirroring** | fabric-lab (`infra/`) |
| RCD Commerce Platform | Azure Postgres Flexible Server | OLTP, 16 tables | ~50k → ~2M rows | continuous, 5-min tick | **Eventstream CDC** | fabric-lab |
| RCD Documents | Cosmos DB for MongoDB vCore | Document, 13 collections | ~40k → ~2M docs | continuous | **Eventstream CDC** | fabric-lab |
| CSV vendor feeds | ADLS Gen2 | Flat file, 3 tables | 2.1 MB | per tick, append | Batch incremental | rcd-corp generator |
| XLSX workbooks | ADLS Gen2 | Spreadsheet, 2 tables | 2.2 MB | per tick, **full rewrite** | Batch full-refresh | rcd-corp generator |
| Parquet event streams | ADLS Gen2 | Columnar, 6 tables | 40 MB → ~4 GB | per tick, **new file per tick** | Batch incremental | rcd-corp generator |
| OTel signals | Event Hubs | Logs/traces/metrics, 6 | ~20k events/tick | continuous OTLP | Eventstream → Eventhouse | fabric-lab collector |

**Authoritative schemas:** `rcd-corp/docs/sources/*.md` (93 KB). Each `pipelines/*/schema.yml` is a transcription, guarded by AT-011.

### Schema Contract (representative — M1 tables)

`production_runs` (Azure SQL → mirrored Bronze, PK `id`, **the M1 SCD2 subject**):

| Column | Type | Constraints | PII? |
|--------|------|-------------|------|
| `id` | uuid text | **PK**, NOT NULL | No |
| `product_sku` | text | → `products.sku` **in Postgres** — a documented cross-engine FK | No |
| `factory_location` | text | São Paulo 45% \| Manaus 35% \| Monterrey 20% | No |
| `planned_qty` | int | 500–9,999 | No |
| `actual_qty` | int | = `planned_qty` × uniform(0.75, 1.05) — most runs under-deliver | No |
| `status` | text | terminal `ProductionRunStatus` state — **the column the mutator advances** | No |
| `started_at` | timestamp | uniform in window minus one day | No |
| `completed_at` | timestamp \| null | **set only when `status = 'completed'`** | No |
| `operator_id` | uuid text | → `employees.id` **in Postgres** — second cross-engine FK | Indirect |
| `shift` | text | morning 40% \| afternoon 35% \| night 25% | No |

`transactions` (Azure SQL → mirrored Bronze, PK `id`, highest-volume M1 table at 1,000/tick):

| Column | Type | Constraints | PII? |
|--------|------|-------------|------|
| `id` | uuid text | **PK**, NOT NULL | No |
| `type` | text | sale 70% \| refund 10% \| adjustment 8% \| fee 7% \| transfer 5% | No |
| `amount` | float | normal-clipped µ 500, range 1–100,000 | No |
| `currency` | text | BRL / MXN / EUR / USD, uniform | No |
| `from_account` / `to_account` | text | `ACC-1000`–`ACC-9998`. **No chart-of-accounts table exists, and they may be equal** | No |
| `created_at` | timestamp | uniform, any hour | No |
| `status` | text | completed 92% \| pending 6% \| failed 2% | No |
| `reference` | text | `TXN-NNNNNN` | No |

> **Trap:** debits and credits **do not balance**. This is transaction volume for pipeline testing, not a reconcilable ledger — a Gold mart must not claim otherwise.

`web_sessions` (Parquet → Bronze, PK **`session_id`**, append):

| Column | Type | Constraints | PII? |
|--------|------|-------------|------|
| `session_id` | uuid text | **PK — not `id`**; the only table in the project breaking that convention | No |
| `customer_id` | uuid text \| null | FK → `customers.id`; **null for ~30%** (pre-login) | Indirect |
| `device` / `browser` / `os` | text | `os` drawn independently of `device` — `iOS`+`desktop` occurs; **never infer one from the other** | No |
| `utm_campaign` | text | `camp_01`–`camp_49` — **not** a `campaigns.id`; naive join returns nothing | No |
| `pages_viewed` | int | 1–24 | No |
| `duration_s` | int | 10–3,600 | No |
| `bounced` | bool | **derived**: exactly `pages_viewed == 1` | No |
| `date` | date | **no timestamp column exists** | No |

### Freshness SLAs

| Layer | Target | Measurement |
|-------|--------|-------------|
| Bronze (Mirroring) | < 60 s from source commit | Source commit time vs mirrored Delta commit time |
| Bronze (Eventstream CDC) | < 60 s from source commit | CDC event timestamp vs Delta commit time |
| Bronze (batch files) | < 1 h from file appearance | Blob `last_modified` vs Delta commit time |
| Eventhouse hot path | **< 10 s p95** from source commit | Source commit vs dashboard query time |
| Silver | Rebuilt on Bronze change | Activator OneLake-event trigger → notebook completion |
| Gold marts | < 15 min behind Silver | dbt job completion timestamp |
| Power BI (Direct Lake) | No refresh step — reads Delta directly | Report query time vs Gold commit time |

### Completeness Metrics

- 100% of source primary keys present in Bronze within the layer SLA
- 0 null primary keys in any Bronze table
- 0 orphan foreign keys in Silver core models
- 0 overlapping SCD2 validity windows
- 0 duplicate primary keys after a capacity pause/resume cycle (AT-014)
- Bronze row counts reconcile to rcd-corp's documented per-table formulas, or the discrepancy is explained by the stale-`stream_*.parquet` hazard

### Lineage Requirements

- Table-level lineage source → Bronze → Silver → Gold, derivable from dbt's manifest plus `pipeline.yml`, and visible in Fabric's own lineage view for item-level dependencies
- Every Bronze table traceable to exactly one source system, mirroring rcd-corp's `routing.py`
- **Both cross-engine FKs documented and tested** — `production_runs.product_sku` → Postgres `products.sku`, `production_runs.operator_id` → Postgres `employees.id`
- Column-level lineage: **not required** for MVP (Purview deferred to M5 COULD)

---

## Assumptions

| ID | Assumption | If Wrong, Impact | Validated? |
|----|------------|------------------|------------|
| A-001 | Fabric Mirroring for Azure SQL DB captures updates and deletes with enough fidelity to drive SCD2 in Silver | M1's SCD2 goal moves to the Eventstream path, making `cdc_postgres` an M1 prerequisite rather than M2 | [ ] |
| A-002 | Eventstream PostgreSQL CDC (DeltaFlow, **preview**) is reliable enough to depend on | Fallback is Mirroring for Postgres, which collapses the dual-paradigm MUST into a single paradigm | [ ] |
| ~~A-003~~ | ~~Eventstream MongoDB CDC works against Cosmos DB for MongoDB **vCore**~~ — **INVALIDATED 2026-12-04.** The MongoDB CDC wizard offers only *"MongoDB Atlas"* and *"MongoDB (Self-managed)"*; vCore is not listed. Azure Cosmos DB CDC is **NoSQL-API only** and **cannot capture deletes**, which alone breaks the tombstone requirement; Cosmos *Mirroring* is NoSQL-only too | **Resolved by scope reduction, not by a fallback:** the document source moves **M2 → M5** and off Cosmos entirely, to Atlas or self-managed MongoDB chosen against a live wizard (DESIGN ADR-16). This is the one v1.1 correction that *reduces* committed scope | [x] |
| A-004 | `dbt-fabric` against a Warehouse handles the Gold layer's incremental models and tests at `standard` scale | Gold moves to Spark or Materialized Lake Views, discarding the largest reuse asset | [ ] |
| A-005 | Spark notebooks can `MERGE` into Delta fast enough on the chosen SKU to keep Silver inside its SLA | Silver moves to Warehouse T-SQL `MERGE` over mirrored tables, changing the layer split | [ ] |
| A-006 | Activator on OneLake events fires reliably enough to replace a schedule for Bronze→Silver | Silver falls back to cron, loosening the Bronze→Silver coupling exactly as the OSS edition feared | [ ] |
| A-007 | The chosen capacity SKU absorbs always-on Mirroring + Eventstream + Eventhouse plus Spark bursts without sustained throttling | Workloads must be run in sequence rather than together, weakening the plane-separation and realtime demos | [ ] |
| A-008 | The Fabric Terraform provider covers workspaces and capacity well enough that `infra/` need not fall back to REST for most provisioning | `infra/` splits across Terraform and Python, and AT-016's "0 portal steps" becomes harder to hold | [ ] |
| A-009 | `fabric-cicd` parameterises connections cleanly across three workspaces | Promotion needs hand-editing per environment, breaking AT-017 | [ ] |
| A-010 | Azure Postgres Flexible Server exposes `wal_level=logical` and the needed replication slots as server parameters | Postgres CDC blocked; fallback is Mirroring or query-based polling, losing delete capture | [ ] |
| A-011 | rcd-corp installs cleanly into the generator image against Azure endpoints (ODBC 18 driver, TLS enforced) | Generator image needs more work; worst case rcd-corp's own image is reused with env overrides | [ ] |
| A-012 | Volume estimates are correct — derived from rcd-corp's row-count formulas, not measured. `attendance` at ~2.5M rows/day is the dominant unknown | Partitioning, compaction thresholds and the CU budget all need retuning; `docs/COST.md` figures invalidated | [ ] |
| A-013 | Mirroring and Eventstream both resume from their own offsets after a capacity **pause**, without duplicates or loss. **Narrowed at v1.1:** this is assumed for a pause only — a stop/start is documented to reseed every table, so it is not a cost lever at all | AT-014 fails; pause/resume stops being a safe cost lever, which materially raises the lab's running cost | [ ] |
| A-014 | Teaching correctness remains the tie-breaker when the four purposes conflict | Scope decisions lose their arbiter; the lab drifts toward whichever purpose is loudest | [ ] |
| A-015 | A Fabric-centric reading of "using Azure services" is correct (vs Synapse/ADF-centric with Fabric only for BI) | The approach changes, though the source layer, data contract and milestone shape survive. Flagged as the one reversal that would force an `/iterate` | [ ] |
| **A-016** | **New at v1.1.** The **delta change data feed** extended capability, which M1's SCD2 now requires, is affordable at lab scale — 3 CU-hours on the `DataMovementIncrementalCopy` meter, billed per *mirror* rather than per table | The M1 SCD2 MUST needs a different source of change history, or the lab accepts a cost the "zero-ETL is cheap" narrative does not survive. Core Mirroring **merges changes in place** and exposes no change log, so there is no free alternative on this path (DESIGN ADR-14) | [ ] |
| **A-017** | **New at v1.1.** A mirrored table's CDF read returns exactly `_change_type`, `_commit_version`, `_commit_timestamp` | Pattern 1's ordering key changes. The generic Fabric CDF page names these three; the Mirroring-specific CDF page never names any, so this is **unverified** and is asserted at runtime by `test_cdf_contract.py` rather than trusted (DESIGN ADR-14) | [ ] |

---

## Clarity Score Breakdown

| Element | Score (0-3) | Notes |
|---------|-------------|-------|
| Problem | 3 | One specific sentence naming the gap (managed-platform competence) and the artifact only two labs together produce. Grounded in an existing, inspected predecessor rather than asserted |
| Users | **2** | Five personas with distinct pain points, but **four are the same person**, and the fifth (reviewer) is *worse* served than in the OSS edition since standing the lab up now needs a tenant. The tie-breaker in A-014 is self-imposed, not stakeholder-validated |
| Goals | 3 | 23 goals, all MoSCoW-classified and milestone-mapped. The MUST set is genuinely non-negotiable for a Fabric reference architecture, and four MUSTs (dual CDC, Terraform, CI/CD, restated federation) are new rather than inherited |
| Success | 3 | 19 criteria, each carrying a number, a count or a binary assertion. Four were rewritten during extraction to add thresholds (mirror lag, terraform idempotency, pause/resume loss, attendance envelope) |
| Scope | 3 | 14 explicit exclusions plus 20 documented YAGNI removals upstream. Four exclusions (Iceberg, federation, data branching, sources-in-Fabric) are architecturally reasoned, not merely deferred |
| **Total** | **14/15** | Above the 12/15 gate. Matches the OSS edition's score, and for the same reason |

---

## Open Questions

Eight carried from Phase 0, plus two raised during extraction. None block Design; **Q2 is the one with teeth.**

1. ~~**Capacity SKU and lifecycle.**~~ **RESOLVED 2026-12-04 — F4 floor, scaling to F16.** The decision was taken out of our hands: **Eventstream requires a minimum of F4**, a hard platform floor independent of the KB's "don't run heavy Spark on F2" pitfall. Since Eventstream carries M2 and M3, F2 would cap the lab at M1, so it is excluded outright rather than weighed. Mirroring compute stays free on F2+ provisioned capacity, which F4 preserves. Trial capacity is separately unusable — the Terraform provider explicitly does not support it (DESIGN ADR-15).
2. **⚠️ M1 SCD2 rests on one table.** Grounded finding: `production_runs` is the **only** lifecycle-backed table in the SQL Server set (`ProductionRunStatus`, 100 rows/tick), while Postgres holds four (`orders`, `tickets`, `shipments`, `leads`). M1 leads with Azure SQL Mirroring, so the SCD2 MUST is satisfiable but thin. Three options: (a) keep M1 as scoped and accept thin SCD2 — current choice, since Mirroring is the most distinctive capability and deserves to lead; (b) promote `cdc_postgres` into M1 for richer SCD2, at the cost of two CDC mechanisms in the MVP; (c) swap M1 to Postgres-first, which maximises diffability with the OSS M1 but leads with a **preview** capability. Cheap to reverse either way, since the two paths are independent.
3. **DeltaFlow preview exposure.** If preview is unacceptable for the Postgres path, the fallback (Mirroring for Postgres) collapses the dual-paradigm MUST. Decide before M2 (A-002).
4. **Silver spec granularity.** One parameterised notebook driven by metadata, versus a notebook per source system. Current choice is parameterised — confirm before M2 multiplies it across 38 tables.
5. **Which mart is flagship?** Extraction found that `production_runs` carries **two documented cross-engine FKs** (`product_sku` → Postgres `products`, `operator_id` → Postgres `employees`), so `mart_production_yield` proves the cross-engine point as well as the OSS edition's `mart_order_to_cash` did — and arrives a milestone earlier. Possibly both, which makes it two artifacts.
6. **Seven KB gaps, and they are stale rather than absent.** Run `/create-kb` before Phase 3, or accept that Build grounds on guidance predating Mirroring, DeltaFlow, MLV and Activator. More urgent than the OSS edition's five gaps for exactly that reason.
7. ~~**Fabric Terraform provider maturity.**~~ **RESOLVED 2026-12-04.** The split is Microsoft's own published reference architecture (*"two planes, two tools"*), so A-008 is closed and DESIGN ADR-9 rises 0.80 → 0.95. The provider cannot create a capacity — `fabric_capacity` is a **data source only** — but **`azurerm_fabric_capacity` can**, which is what keeps AT-016's "0 portal steps" reachable. Caveat to carry: the `microsoft/fabric` provider is **partner**-tier and explicitly *"NOT covered by the Microsoft Fabric or Microsoft support policies"*, with 15 resources still requiring `preview = true`.
8. ~~**Mongo path.**~~ **RESOLVED 2026-12-04 by deferral** — neither candidate connector supports the planned source (see A-003). The document source moves to **M5** on Atlas or self-managed MongoDB; the Open-Mirroring alternative stays available but is no longer the live question (DESIGN ADR-16). A further unknown to settle at build time: **MongoDB CDC's replica-set requirement is never mentioned in the docs** either way.
9. **Cross-lab parity.** How strictly should Gold marts and dbt model names match `oss-lab` and `databricks-lab`? Strict parity sharpens `OSS_VS_FABRIC.md` but constrains each platform's idioms.
10. **`attendance` policy.** At ~2.5M rows/day it is the dominant CU and Mirroring-volume driver. Throttle the stream interval, exclude the table from Mirroring, or accept the cost and document it? Affects A-012 and AT-019.

---

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-12-03 | define-agent | Initial version from `BRAINSTORM_FABRIC_LAKEHOUSE_LAB.md`. Extracted 23 MoSCoW goals, 19 measurable success criteria, 20 acceptance tests, 15 assumptions. Grounded the schema contract in `rcd-corp/docs/sources/` and `routing.py`, which **surfaced the M1 SCD2 thinness** (`production_runs` is the only lifecycle-backed SQL Server table, vs four in Postgres — Open Question 2), **two documented cross-engine FKs** on `production_runs` that make an earlier flagship mart possible (Open Question 5), the `attendance` ~2.5M rows/day CU hazard (AT-019), and the non-balancing `transactions` ledger trap. Carried forward the insert-only, stale-`stream_*.parquet`, `session_id`-PK and missing-timestamp findings from the OSS edition after re-verifying each in source. Clarity 14/15 |
| **1.1** | **2026-12-04** | **iterate-agent** | **Cascade from `DESIGN` v1.1**, which rebuilt five ADRs on the re-validated `microsoft-fabric` KB and refuted four of v1.0's load-bearing assumptions. Edits here: **A-003 invalidated** — Cosmos DB for MongoDB vCore is supported by neither CDC connector, so the document source moves M2 → M5 and off Cosmos (the only v1.1 change that *reduces* committed scope); **Open Question 1 resolved** — F4 is a hard floor because Eventstream requires it, so F2 is excluded rather than weighed; **Open Questions 7 and 8 resolved**; **AT-014 restated** to require no unintended reseed and to stop implying a paused capacity is free; **AT-017 narrowed** to 100% of *promotable* items with enumerated exceptions, since `find_replace` cannot reach Warehouse, Eventhouse or Reflex; **success criterion (line 82) narrowed to match**; **A-013 narrowed** to pauses only; **A-016 and A-017 added**, covering the paid delta change data feed that M1's SCD2 now depends on and its unverified column contract. Status stays `✅ Complete (Designed)` — the design exists and is current; clarity stays 14/15, since v1.1 corrected facts rather than ambiguity |

---

## Next Step

**Ready for:** `/build .claude/sdd/features/DESIGN_FABRIC_LAKEHOUSE_LAB.md`

> Design complete: [DESIGN_FABRIC_LAKEHOUSE_LAB.md](./DESIGN_FABRIC_LAKEHOUSE_LAB.md) — **v1.1, confidence 0.90** (lowered from 0.95: three surviving facts rest on documented *absence* rather than a positive statement). Read DESIGN's v1.1 banner before building — ADR-2, ADR-3, ADR-4 and the M2 path all changed.
> Design resolved open questions **2** (ADR-10: M1 keeps the Azure SQL lead), **5** (`mart_production_yield` is the flagship cross-engine mart) and **10** (ADR-7: `attendance` excluded from Mirroring, daily batch instead).
> **Supersedes nothing in this document's behaviour**, but note AT-004's target is `silver.scd_production_runs`, computed by window function over the Bronze CDC log rather than by a stage-and-compare procedure — see DESIGN ADR-2.
