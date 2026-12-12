# Fabric Lakehouse Lab — Plan

> **Status (2026-12-11):** designed, decided and broken down. **Not yet built** — no application
> code exists. Next action: story **S01** (Part 7).

A Microsoft Fabric medallion lakehouse ingesting RCD Corp's heterogeneous sources through two
deliberately different CDC paradigms, provisioned by Terraform and promoted by `fabric-cicd`,
built to be diffed against its OSS twin in `../oss-lab`.

> ### This document is self-contained and authoritative
>
> It is the **only** specification for this project. It absorbs, in full, the requirements, the
> architecture, all 18 architecture decisions with their rationale, the complete file manifest, the
> code patterns, the test strategy and the ten build stories. Nothing it depends on lives outside
> this file.
>
> Everything here was derived from source-verified Microsoft documentation on **2026-12-03/04** and
> corrected against it (Part 9 records what changed and why). Where a claim could not be verified,
> it says so rather than implying certainty — those labels are load-bearing, not hedging.

---

## Contents

| Part | What it covers |
|---|---|
| **1** | Requirements — problem, users, goals, success criteria, 20 acceptance tests, data contract, 17 assumptions |
| **2** | Architecture — diagram, components, data flow, integration points |
| **3** | **The 18 decisions** (ADRs), each with context, rationale, alternatives rejected, consequences |
| **4** | File manifest — every file M1 creates, its owner and its dependencies |
| **5** | Code patterns — the five normative implementations |
| **6** | Testing, error handling, configuration, security, observability, pipeline architecture |
| **7** | **Build order** — ten dependency-ordered stories with full plans and acceptance criteria |
| **8** | Verified platform facts and limits, with citations |
| **9** | Provenance, open questions, known gaps, milestones |

---

# Part 1 — Requirements

### Problem Statement

A validated OSS lakehouse lab already exists for RCD Corp's seven-source landscape, but it demonstrates only self-managed engine competence: it teaches nothing about zero-ETL replication, capacity economics, governance or platform-native CI/CD, because none of those exist in the OSS stack. Rebuilding the same problem on Microsoft Fabric and Azure PaaS produces both the missing competence *and* the artifact neither lab can produce alone — a per-slot comparison showing what ported, what the managed platform improved, and what it genuinely took away.

---

### Target Users

| User | Role | Pain Point |
|------|------|------------|
| Lorenzo | Portfolio owner | Owns an OSS lakehouse artifact but nothing demonstrating managed-platform delivery — Mirroring, Direct Lake, governance, `fabric-cicd`, CU engineering |
| Lorenzo | Practitioner | No reusable Fabric reference architecture to lift into client or employer work; Fabric engagements currently start from scratch |
| Lorenzo | Learner | Mirroring vs Eventstream CDC, Eventhouse update policies, Direct Lake semantics, throttling/smoothing behaviour and `fabric-cicd` need hands-on operation, not reading |
| Students / team | Teaching audience | Fabric is taught feature-by-feature; no runnable stack shows one source landscape through every ingestion option with the trade-offs stated and the losses admitted |
| Reviewer / recruiter | Evaluator | Cannot judge platform *judgement* from a single-platform portfolio — and, unlike the OSS lab, **cannot stand this one up without a tenant**, so the written comparison carries the evidence instead |

**Known weakness (scored):** four of five personas are the same person. Their goals conflicted twice in Phase 0 of the OSS edition, and the documented tie-breaker (teaching correctness) is self-imposed rather than validated by an external stakeholder — see A-014.

---

### Goals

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

### Success Criteria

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

### Acceptance Tests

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

### Out of Scope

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

### Constraints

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

### Technical Context

| Aspect | Value | Notes |
|--------|-------|-------|
| **Deployment Location** | `fabric-lab/` (greenfield). `infra/` Terraform; `platform/N-*/` by runtime layer; `pipelines/<source>/` by source; `libs/fablab/` all Python; `notebooks/` Spark; `warehouse/` dbt; `workspaces/` fabric-cicd; `services/mutator/` | Hybrid layer+source axis ported from the OSS edition; ~230 planned files, ~95 in M1 |
| **KB Domains** | `microsoft-fabric`, `medallion`, `lakehouse`, `data-modeling`, `dbt`, `spark`, `streaming`, `data-quality`, `sql-server`, `postgresql`, `terraform`, `cicd-github-actions`, `python`, `testing`, `sql-patterns`, `cloud-platforms` | 16 domains apply (OSS edition: 13) |
| **KB Gaps** | **Mirroring, Eventstream/DeltaFlow CDC, Materialized Lake Views, Activator, `fabric-cicd` pattern, dbt-on-Fabric pattern, Fabric Terraform provider** | **Different in kind from the OSS gaps: the KB is *stale*, not silent.** `microsoft-fabric` is `mcp_validated: 2026-03-26` and its quick-reference decision matrix has **no Mirroring row at all** — the most architecturally significant capability here. Design must author these or accept that Build grounds on outdated guidance |
| **IaC Impact** | **New, and load-bearing** — Terraform for Azure Postgres Flexible Server, Azure SQL DB, Event Hubs, ADLS Gen2, identity/RBAC, **the Fabric capacity via `azurerm_fabric_capacity`** and Fabric workspaces; plus ~45 Fabric item definitions and `fabric-cicd` parameterisation. *(v1.1: Cosmos vCore removed per A-003)* | The OSS edition had no cloud IaC at all. Here the sources *are* cloud resources, so IaC moves from absent-and-optional to prerequisite |

---

### Data Contract

#### Source Inventory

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

#### Schema Contract (representative — M1 tables)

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

#### Freshness SLAs

| Layer | Target | Measurement |
|-------|--------|-------------|
| Bronze (Mirroring) | < 60 s from source commit | Source commit time vs mirrored Delta commit time |
| Bronze (Eventstream CDC) | < 60 s from source commit | CDC event timestamp vs Delta commit time |
| Bronze (batch files) | < 1 h from file appearance | Blob `last_modified` vs Delta commit time |
| Eventhouse hot path | **< 10 s p95** from source commit | Source commit vs dashboard query time |
| Silver | Rebuilt on Bronze change | Activator OneLake-event trigger → notebook completion |
| Gold marts | < 15 min behind Silver | dbt job completion timestamp |
| Power BI (Direct Lake) | No refresh step — reads Delta directly | Report query time vs Gold commit time |

#### Completeness Metrics

- 100% of source primary keys present in Bronze within the layer SLA
- 0 null primary keys in any Bronze table
- 0 orphan foreign keys in Silver core models
- 0 overlapping SCD2 validity windows
- 0 duplicate primary keys after a capacity pause/resume cycle (AT-014)
- Bronze row counts reconcile to rcd-corp's documented per-table formulas, or the discrepancy is explained by the stale-`stream_*.parquet` hazard

#### Lineage Requirements

- Table-level lineage source → Bronze → Silver → Gold, derivable from dbt's manifest plus `pipeline.yml`, and visible in Fabric's own lineage view for item-level dependencies
- Every Bronze table traceable to exactly one source system, mirroring rcd-corp's `routing.py`
- **Both cross-engine FKs documented and tested** — `production_runs.product_sku` → Postgres `products.sku`, `production_runs.operator_id` → Postgres `employees.id`
- Column-level lineage: **not required** for MVP (Purview deferred to M5 COULD)

---

### Assumptions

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

---

# Part 2 — Architecture

### Architecture Overview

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

### Components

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

### Data Flow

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

### Integration Points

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

---

# Part 3 — The 18 Decisions

> These are the decision record. ADRs 1-10 were taken on 2026-12-03; ADRs 2, 3, 4, 9 and
> 10 were **rewritten** on 2026-12-04 and ADRs 11-18 **added**, after source verification
> refuted four load-bearing assumptions (Part 9). Each ADR states its own status and date.

### Key Decisions

#### Decision 1: Bronze+Silver in a Lakehouse, Gold in a Warehouse

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-03 |
| **Confidence** | 0.95 — KB pattern + explicit KB capability matrix |

**Context:** The medallion layers must be placed across Fabric's two storage workloads. The DEFINE requires both streaming ingestion into Bronze (MUST) and RLS/CLS/masking proven on a Gold table (SHOULD, AT-018).

**Choice:** Bronze and Silver are Fabric **Lakehouses**; Gold is a Fabric **Warehouse**. Three separate items, promoted together.

**Rationale:** This is forced by platform capability, not preference. the verified Fabric guidance on Lakehouse vs Warehouse (Part 8) states plainly:

- **Streaming ingestion** — "Supported via Spark Structured Streaming" in Lakehouse, "**Not supported natively**" in Warehouse → Bronze *must* be a Lakehouse.
- **Row-level security** — "Workspace roles only" in Lakehouse, "RLS + column-level + masking" in Warehouse → the governance criterion is **unsatisfiable** outside a Warehouse.
- Its own scenario table recommends exactly this split twice: "BI/analytics team (SQL-first) → Lakehouse bronze + Warehouse gold" and "Regulated industry → Warehouse for gold".

It also matches the verified medallion-on-Fabric guidance (Part 8) **Pattern 2** ("Lakehouse + Warehouse, SQL-first gold") and respects its pitfall "Mix bronze/silver/gold in one lakehouse → separate lakehouses per medallion layer".

**Alternatives Rejected:**

1. **All-Lakehouse (Pattern 1)** — rejected because AT-018 becomes impossible; Lakehouse security is workspace-role granularity only.
2. **All-Warehouse** — rejected because Bronze cannot accept streaming ingestion natively, killing both CDC paths.
3. **Single Lakehouse with bronze/silver/gold schemas** — rejected by the KB pitfall, and it would collapse the per-layer access control the teaching goal needs.

**Consequences:**

- Accepted: two transformation languages (PySpark for Bronze→Silver, T-SQL/dbt for Silver→Gold), because one dbt run binds one adapter.
- Accepted: a Lakehouse→Warehouse hop, read via the SQL analytics endpoint.
- Gained: V-ORDER automatic on Warehouse write; full T-SQL DML and stored procedures for Gold; Direct Lake on both.

---

#### Decision 2: Silver SCD2 by window function over the CDC log — NOT stage-and-compare

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-03 |
| **Confidence** | 0.85 — the *method* is sound and unchanged; the **source** of the change log was wrong at v1.0 |
| **Supersedes** | the stage-and-compare SCD pattern (Part 8) for CDC-sourced tables |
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

#### Decision 3: Control plane strictly excludes both CDC paths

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

#### Decision 4: Mirrored tables are consumed via shortcut, never copied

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

- Accepted: the verified shortcut limits (Part 8) limits apply — **shortcuts are read-only** ("Cannot write through a shortcut") and **cannot nest**. Silver must therefore write to its own Lakehouse, never back through Bronze. This is the correct direction anyway.
- Accepted: the two feeds publish **different and non-overlapping** change vocabularies — CDF's `_change_type`/`_commit_version`/`_commit_timestamp` versus DeltaFlow's `__dbz_*`. `libs/fablab/silver/changetype.py` normalises both into one internal contract so the Silver notebooks stay source-agnostic. Core Mirroring, without CDF, publishes **no** change metadata at all — which is why ADR-14 exists.
- Accepted: Bronze carries **two** shortcuts per mirrored source — one to the table and one to its `_change_data` folder. Manifest row 65 covers both.
- Gained: AT-001 passes "with no pipeline having run", which is the Mirroring demo in one sentence.

---

#### Decision 5: One parameterised notebook per pattern, driven by `pipeline.yml`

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

#### Decision 6: File ingestion tracks ingested files, not a timestamp watermark

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-03 |
| **Confidence** | 0.85 — departs from the KB watermark pattern for a documented data hazard |

**Context:** AT-010. `rcd-data generate` overwrites `<table>/data.parquet` but does **not** clear prior `stream_*.parquet` files; upstream documents this as "the single most common source of confusing row counts".

**Choice:** An `ingest_control` Delta table keyed on `(pipeline, file_path, size_bytes, last_modified)`. Only unseen tuples are read. `data.parquet` being rewritten changes its size/mtime, so it is correctly re-ingested; `stream_*.parquet` already consumed is never re-read.

**Rationale:** the verified incremental-load pattern (Part 8) Pattern 1 uses a `max(watermark_column)` over a timestamp column. That fails here twice: `web_sessions` **has no timestamp column at all** (only `date`), and a timestamp watermark cannot distinguish an already-ingested stream file from a newly rewritten `data.parquet`. File identity is the only reliable key for this source.

**Alternatives Rejected:** timestamp watermark (fails on `web_sessions`, double-counts); path-only tracking (misses `data.parquet` rewrites); Structured Streaming `cloudFiles` auto-loader (would silently skip the rewrite, and adds an always-on stream for a per-tick batch source).

**Consequences:** Accepted: an extra control table to maintain and reset. Gained: AT-010's "never silently double-counts" is satisfiable, and `RUNBOOK.md` gets a single documented reset (`DELETE FROM ingest_control WHERE pipeline = ...`).

---

#### Decision 7: `attendance` is excluded from Mirroring and ingested on a throttled schedule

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

#### Decision 8: No V-ORDER on streaming Bronze; V-ORDER on Silver and Gold

| Attribute | Value |
|-----------|-------|
| **Status** | Accepted |
| **Date** | 2026-12-03 |
| **Confidence** | 0.95 — direct KB rule |

**Context:** Maintenance must improve read performance without fighting the write path (AT-013).

**Choice:** `OPTIMIZE ... ZORDER BY` on Bronze without `VORDER`. `OPTIMIZE ... VORDER` on Silver. Gold gets V-ORDER automatically on Warehouse write.

**Rationale:** the verified Fabric quick reference (Part 8) pitfall is explicit: "Use V-Order on streaming tables → **Don't**; use V-Order on batch Delta tables." V-ORDER rewrites row groups, which is wasted and contended work against continuously appending CDC tables. the verified Delta optimisation rules (Part 8) adds the hard rule: **never `CLUSTER BY` in Fabric** — `PARTITIONED BY` for partitioning, `ZORDER BY` inside `OPTIMIZE` for skipping.

**Consequences:** Accepted: Bronze reads are slower than they could be; irrelevant, since only Silver notebooks read Bronze. Gained: Power BI reads Gold at V-ORDER speed with no manual step.

---

#### Decision 9: Terraform owns Azure; `fabric-cicd` owns Fabric items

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

#### Decision 10: M1 leads with Azure SQL Mirroring despite thin SCD2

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

#### Decision 11: Gold DDL lives in dbt, not in a bootstrap SQL script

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

#### Decision 12: `dbt_project.yml` sits at the repository root, with models under `warehouse/`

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

#### Decision 13: DeltaFlow CDC lands in the Eventhouse; Bronze reads it through a shortcut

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

#### Decision 14: Opt into the paid delta change data feed on the mirrored database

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

#### Decision 15: F4 is the capacity floor; F2 is excluded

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

#### Decision 16: the document source moves to M5, and off Cosmos DB for MongoDB vCore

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

#### Decision 17: workspace↔Git integration is a documented manual step, not an automated one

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

#### Decision 18: `find_replace` is paired with a Variable Library, because it cannot reach the Warehouse or the Eventhouse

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

---

# Part 4 — File Manifest

### File Manifest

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

### Agent Assignment Rationale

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

---

# Part 5 — Code Patterns

### Code Patterns

#### Pattern 1: SCD2 by window function over the change feed (ADR-2)

> **Revised at v1.1.** Two corrections: the input is a normalised **change feed** (CDF on M1,
> DeltaFlow on M2), not "the Bronze CDC log" — core Mirroring has no such log; and ranking is by
> the feed's ordering key, not by timestamp, because an update emits two rows that share a
> timestamp. `row_hash` dedupe stays **load-bearing**: Eventstream delivery is **at-least-once**.

```python
## libs/fablab/src/fablab/silver/scd2.py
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

#### Pattern 2: Normalising CDF vs DeltaFlow change metadata (ADR-2, ADR-14)

> **Every identifier in v1.0's version of this pattern was invented.** `__change_type` with
> `{c,r,u,d}` does not exist, and `__rowMarker__` is an **input** contract for Open Mirroring's
> landing zone (values `0` Insert, `1` Update, `2` Delete, `4` Upsert — there is no `3`), not an
> output column, and it does not exist in database mirroring at all. The vocabularies below are
> transcribed from Learn and cross-checked against `MicrosoftDocs/fabric-docs`.

```python
## libs/fablab/src/fablab/silver/changetype.py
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

#### Pattern 3: File ingestion keyed on file identity (ADR-6)

```python
## libs/fablab/src/fablab/ingest/discover.py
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

#### Pattern 4: Delta maintenance honouring the V-ORDER rule (ADR-8)

```python
## libs/fablab/src/fablab/lakehouse/maintenance.py
from pyspark.sql import SparkSession

## Fabric: PARTITIONED BY for partitioning, ZORDER inside OPTIMIZE for skipping.
## CLUSTER BY is NOT supported in Fabric — never emit it.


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

#### Pattern 5: Pipeline specification (configuration over code — ADR-5)

```yaml
## pipelines/mirror_azuresql/pipeline.yml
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

---

# Part 6 — Testing, Operations and Configuration

### Testing Strategy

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

### Error Handling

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

### Configuration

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

### Security Considerations

- **No secrets in Git.** Terraform reads Key Vault; GitHub Actions uses OIDC federated credentials; `fabric-cicd` resolves connections from `parameter.yml` per environment (AT-017 greps for leakage).
- **SPN least privilege.** Separate identities for Terraform (Azure contributor, scoped RG), generator/mutator (DML on source DBs only), and deployment (Fabric workspace admin on the target workspace only).
- **Source exposure is the real risk.** Eventstream CDC needs public reachability or vNet injection. M1 uses firewall rules scoped to known egress; `docs/RUNBOOK.md` states plainly that a public Azure SQL endpoint is a lab-grade compromise and names vNet injection as the production answer.
- **PII.** `customer_id` is indirect PII across several tables; `web_sessions.customer_id` is null for ~30%. M5 applies CLS and dynamic data masking on Gold (Warehouse-only capability — ADR-1) and proves it with AT-018.
- **GDPR-erasure framing.** The mutator's DELETE path models erasure; SCD2 retains history with `is_deleted`, so `RUNBOOK.md` must state that lab history retention is *not* a compliant erasure implementation.
- **Shortcut security inheritance.** Bronze shortcuts inherit the MirroredDatabase item's permissions; granting Bronze access grants the mirrored source's data. Documented in `platform/1-onelake/README.md`.

---

### Observability

| Aspect | Implementation |
|--------|----------------|
| Logging | `libs/fablab/observability.py` — structured JSON with `run_id`, `pipeline`, `table`, row counts; surfaced in notebook output and Fabric monitoring |
| Metrics | Fabric Capacity Metrics app for CU; per-run row counts and file counts written to a `pipeline_runs` Delta table feeding `COST.md` |
| Tracing | Not for M1 — the OTel path (M3) carries rcd-corp's own traces to the Eventhouse; lab-internal tracing is out of scope |
| Alerting | **Activator** rules: `files_landed` (file-branch trigger), `pipeline_failed` (alert), plus M3 freshness/staleness rules. Silver on the Mirroring path runs on a **schedule**, not an event (ADR-3). Still **never a scheduled pipeline polling the ingest planes** — that is the distinction AT-012 tests. Limits to respect: 500 rules per Activator item, 10,000 events/sec/rule, **50 Fabric-item activations per user per minute**, same-region requirement, and latency documented as *"up to 10 minutes"* |
| Lineage | Fabric's native item lineage for item dependencies; dbt manifest for model-level; `pipeline.yml` declares source→Bronze mapping and the cross-engine FKs |
| Cost | `docs/COST.md` records measured CU-seconds per milestone, with the `attendance` figure called out separately (ADR-7) |

---

### Pipeline Architecture

#### DAG Diagram (control plane only — the streaming paths are absent by design)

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

#### Partition Strategy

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

Per the verified Delta optimisation rules (Part 8): `PARTITIONED BY` only — **`CLUSTER BY` is not supported in Fabric.**

#### Incremental Strategy

| Model | Strategy | Key Column | Lookback |
|-------|----------|------------|----------|
| `bronze.mirrored_azuresql.*` | Platform CDC (zero-ETL) | — | n/a |
| `bronze.cdc_*` *(M2)* | Eventstream append | `_change_ts` | n/a |
| `bronze.files_parquet.*` | **File identity** (ADR-6), not timestamp | `(path, size, mtime)` | full landing scan |
| `bronze.files_xlsx.*` *(M4)* | Full refresh (overwrite) | — | n/a — source rewrites wholly |
| `silver.scd_*` | **Full recompute from CDC log** (ADR-2) | `key` + `_change_ts` | table history |
| `silver.core_*` | Delta `MERGE` upsert | business key | 7 days |
| `gold.mart_*` | dbt incremental, `merge` strategy | mart grain | 3 days |

#### Schema Evolution Plan

| Change Type | Handling | Rollback |
|-------------|----------|----------|
| New column at source | DeltaFlow/Mirroring evolve Bronze additively; `schema.yml` must be updated or AT-011 fails the build | Drop from `schema.yml`; Bronze keeps the column harmlessly |
| Column renamed | Treated as drop+add; contract test fails loudly first (by design) | Revert `schema.yml` |
| Type widened | Bronze accepts; Silver cast made explicit in spec | Revert spec cast |
| Type narrowed/incompatible | Blocked at the contract test; needs a spec decision and a Silver migration | Revert spec |
| Column removed at source | Deprecate in `schema.yml`, keep Silver column nullable for one milestone, then drop | Re-add as nullable |
| Tracked-column set changed | SCD2 `row_hash` changes → recompute produces a new version boundary. Documented as expected, not a bug | Revert `tracked` list |

#### Data Quality Gates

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

---

# Part 7 — Build Order

Ten stories, dependency-ordered. Each is one independently mergeable unit: if it cannot ship alone
without breaking `main`, it is sized wrong. **Start at S01** — every other story either imports its
spec models or cites a decision it records.

| ID | Story | Specialist | Depends on |
|---|---|---|---|
| **S01** | Repo scaffold, `fablab` spec core, decision log of record | `@python-developer` | — |
| **S02** | Terraform the Azure estate, capacity, three workspaces | `@ci-cd-specialist` | S01 |
| **S03** | Seed the source estate; the mutator that makes CDC real | `@python-developer` | S02 |
| **S04** | Mirror Azure SQL, enable CDF, shortcut both into Bronze | `@fabric-architect` | S02, S03 |
| **S05** | Normalise change metadata; SCD2 by window function | `@spark-engineer` | S01, S04 |
| **S06** | Ingest ADLS files keyed on file identity | `@spark-engineer` | S01, S02 |
| **S07** | Gold in dbt — schemas, marts, the only FK control | `@dbt-specialist` | S05 |
| **S08** | Control plane: 3 pipelines, 2 Activator rules, scheduled Silver | `@fabric-pipeline-developer` | S06, S07 |
| **S09** | Promote dev→test: `fabric-cicd` + Variable Library | `@fabric-cicd-specialist` | S04, S07, S08 |
| **S10** | Direct Lake serving, reader docs, e2e spine | `@fabric-architect` | S08, S09 |

Dependency graph (verified acyclic):

```text
S01 ─┬─▶ S02 ─┬─▶ S03 ─▶ S04 ─┬─▶ S05 ─▶ S07 ─┬─▶ S08 ─┬─▶ S09 ─▶ S10
     │        │               │                │        │
     └────────┴──▶ S06 ───────┘                └────────┘
                      └────────────────────────▶ S08
```

### Three ordering constraints that fail silently

1. **`enable_cdf.py` must run before the mutator's first pass.** The change data feed does **not**
   backfill, so history starts when it is enabled. Get this wrong and there is no error — every
   SCD2 assertion passes trivially against empty history. S10's spine test asserts a non-empty
   `_change_data` read *first*, for exactly this reason.
2. **Never enable CDC on the Azure SQL source.** A CDC-enabled database **cannot be mirrored**, and
   Eventstream's own documentation states the converse. They are mutually exclusive on one
   database — the intuition that Mirroring is built on CDC is backwards. This failure is silent at
   design time and loud at deploy time.
3. **An update is two rows, not one.** Both change feeds emit a before-image *and* an after-image.
   Not filtering before-images doubles every SCD2 version and breaks the non-overlap requirement
   structurally, not occasionally.

---


### S01 — Repo scaffold, fablab spec core, and the decision log of record

| | |
|---|---|
| **Depends on** | nothing — start here |
| **Specialist** | `python-developer` |
| **Primary files** | [pyproject.toml, Makefile, libs/fablab/src/fablab/contracts.py, docs/decisions/] |

#### Description

Creates the repository skeleton, the installable `fablab` package, the pydantic spec models every
later story imports, and materialises DESIGN's 18 inline ADRs into `docs/decisions/` as the
decision log of record. **This is the foundation — no other story can land before it merges**,
because S02–S10 all either import `fablab.contracts` or cite an ADR file by path.

> **Greenfield note.** The working tree is empty apart from this plan. Every file in every story is
> `Create`, so plan steps cite exact paths and exact signatures, never line ranges — there are no
> lines to cite yet. Signatures below are **normative**: later stories are written against them.

#### Actual Plan

1. Root scaffold: `pyproject.toml` (ruff + pytest + mypy, workspace root), `Makefile` with targets
   `infra`, `sources`, `mutate`, `deploy`, `test`, `.env.example` carrying every `RCD_*` and
   `FABRIC_*` var, `.gitignore` (tfstate, `.env`, `__pycache__`), `README.md`.
2. `libs/fablab/pyproject.toml` — installable package, `src/` layout, Python 3.12.
3. `libs/fablab/src/fablab/config.py` — pydantic `Settings`; reads env, no literals.
4. `libs/fablab/src/fablab/contracts.py` — `PipelineSpec` and `TableSpec` models. Must validate
   the five fields `pipelines/*/pipeline.yml` uses (ADR-5): source, mechanism, tables, scd2_subject,
   orchestrated. `mechanism` is an enum: `mirroring | eventstream | files`.
5. `libs/fablab/src/fablab/observability.py` — structured logging with a `run_id`; one logger
   factory, no `print`.
6. `libs/fablab/src/fablab/__init__.py` — exports `Settings`, `PipelineSpec`, `TableSpec`.
7. `tests/conftest.py` — fixtures plus a **local** `SparkSession` (`master("local[2]")`) so S05/S06
   unit tests run without a capacity.
8. `tests/unit/test_pipeline_spec.py` — every `pipelines/*/pipeline.yml` in the repo validates
   against `PipelineSpec`; a spec with an unknown `mechanism` is rejected.
9. **Decision log.** Extract all 18 ADRs from
   `Part 3 of this plan into
   `docs/decisions/001-*.md` … `018-*.md`, one per ADR, preserving Status / Date / Confidence /
   Context / Choice / Rationale / Alternatives Rejected / Consequences verbatim. ADRs 11–18 carry
   the v1.1 corrections and must not be dropped (manifest rows 13–22 and 122–129).
10. `docs/decisions/README.md` — index table: number, title, status, the ADR it supersedes if any.

**Open question flag:** Open Question #4 (Silver spec granularity — one parameterised notebook vs
one per source) is settled as *parameterised* by ADR-5, and `PipelineSpec` encodes that choice.
DEFINE still says "confirm before M2". Proceeding with parameterised; confirm at `/define` before
M2 multiplies specs across 38 tables.

#### Architecture

```text
pyproject.toml ── ruff/pytest/mypy ──┐
                                     ├─▶ libs/fablab (installable)
.env.example ──▶ fablab.config ──────┘        │
                                              ├─ contracts.py  [PipelineSpec, TableSpec]
                                              └─ observability.py [run_id]
                                                      │
DESIGN ## Key Decisions (18 ADRs) ──extract──▶ docs/decisions/001..018-*.md
```

#### Acceptance Criteria

- [ ] `pip install -e libs/fablab` succeeds and `import fablab` exposes `Settings`, `PipelineSpec`, `TableSpec`
- [ ] `PipelineSpec` rejects an unknown `mechanism` value and accepts exactly `mirroring`, `eventstream`, `files`
- [ ] `docs/decisions/` contains **exactly 18** files numbered `001`–`018`, one per DESIGN ADR, none missing
- [ ] `docs/decisions/README.md` index lists all 18 with matching titles
- [ ] `tests/unit/test_pipeline_spec.py` passes under `make test` with a local Spark session, no Fabric capacity required
- [ ] `tests/conftest.py` Spark fixture is `local[2]` — zero network calls in unit tests
- [ ] No secrets in any committed file; `.env` is gitignored
- [ ] `ruff` and `mypy` clean on `libs/fablab`

### S02 — Terraform the Azure estate, the Fabric capacity, and three workspaces

| | |
|---|---|
| **Depends on** | S01 |
| **Specialist** | `ci-cd-specialist` |
| **Primary files** | [infra/terraform/, infra/modules/azure-sql/, infra/modules/adls/] |

#### Description

Provisions everything below Fabric's item layer from Terraform with **zero portal steps** (AT-016):
the Azure SQL source, ADLS Gen2 landing, identity/RBAC, the Fabric **capacity**, and the three
workspaces. Prerequisite for S03 (needs a database to seed) and S04 (needs a workspace to hold the
mirror). Carries ADR-9's cross-provider split.

#### Actual Plan

1. `infra/terraform/{providers,variables,main,outputs}.tf` — pin `hashicorp/azurerm` **>= 5.16**
   and `microsoft/fabric` **>= 1.15**; remote state backend.
2. `infra/modules/azure-sql/*.tf` — Azure SQL Database, firewall rules, **mirroring-capable** tier.
   Set the server's **primary** identity to a SAMI (UAMI is still preview). **Do not enable CDC** —
   per ADR-10 a CDC-enabled database *cannot be mirrored*, so there is no `sp_cdc_enable_db`
   anywhere in this story.
3. `infra/modules/adls/*.tf` — ADLS Gen2 with `landing/{parquet,csv,xlsx}/` containers.
4. `infra/terraform/identity.tf` — SPN, role assignments, Key Vault references. Workspace identity
   gets **Network Contributor** (needed later for M2's streaming vNet gateway).
5. `infra/terraform/sources.tf` — module calls, **plus `azurerm_fabric_capacity`** at SKU **F4**
   (ADR-15: Eventstream's documented floor; F2 would cap the lab at M1). Trial capacity is not
   supported by the provider — do not offer it as a variable.
6. `infra/terraform/fabric.tf` — `data.fabric_capacity` reading the capacity S02 just created, then
   three `fabric_workspace` resources (`ws_dev`, `ws_test`, `ws_prod`) bound to it, plus
   `fabric_workspace_role_assignment` with `principal = { id, type }` and `role = "Admin"`.
   The Fabric provider **cannot create a capacity** (`fabric_capacity` is a data source only).
7. `infra/terraform/outputs.tf` — emit exactly the values `workspaces/parameter.yml` consumes in
   S09: workspace ids, capacity id, SQL FQDN, ADLS account. This is ADR-9's documented handoff.
8. `tests/integration/test_terraform_idempotency.py` — AT-016: `terraform apply` twice; the second
   run reports **0 changes**. Pytest, matching S01's `conftest.py` fixtures.

**Note for the build agent:** any resource flagged `preview = true` in `microsoft/fabric` 1.15.1
(15 of them) must set that flag explicitly; `fabric_activator` is the resource name, **not**
`fabric_reflex`.

#### Architecture

```text
terraform apply
   │
   ├─▶ azurerm: Azure SQL (SAMI primary, NO CDC) ─┐
   ├─▶ azurerm: ADLS Gen2 landing/               ─┤
   ├─▶ azurerm: SPN + RBAC + Key Vault           ─┤
   └─▶ azurerm_fabric_capacity  [F4]             ─┘
              │
              ▼  data.fabric_capacity
       fabric_workspace × 3  (dev / test / prod)
              │
              ▼
       outputs.tf ──▶ (S09) workspaces/parameter.yml
```

#### Acceptance Criteria

- [ ] `terraform apply` from a clean state creates the full estate with **0 portal steps** (AT-016)
- [ ] A second `terraform apply` reports **0 changes**, asserted by `test_terraform_idempotency.py`
- [ ] Capacity is created by **`azurerm_fabric_capacity`**, never by `microsoft/fabric`; SKU is F4
- [ ] **No CDC is enabled anywhere** — `grep -ri "sp_cdc_enable\|enable_cdc" infra/ platform/` returns nothing
- [ ] `outputs.tf` emits every value `parameter.yml` needs; no output is unused and none is missing
- [ ] Every `microsoft/fabric` resource requiring it sets `preview = true` explicitly
- [ ] `terraform validate` and `terraform fmt -check` pass in CI

### S03 — Seed the source estate and run the mutator that makes CDC real

| | |
|---|---|
| **Depends on** | S02 |
| **Specialist** | `python-developer` |
| **Primary files** | [platform/0-sources/, services/mutator/, libs/fablab/src/fablab/mutate/] |

#### Description

Puts data and *change* into the Azure SQL source: the unmodified `rcd-corp` generator writes rows,
and a mutator service walks live rows through their lifecycle so the change feed carries updates
and deletes rather than inserts only. Without this story S05's SCD2 has exactly one version per
key and AT-004 is unprovable. Prerequisite for S04.

#### Actual Plan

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

#### Architecture

```text
rcd-data generate (ONCE)  ─┐
rcd-data stream  (loop)   ─┴─▶ Azure SQL  ──┐
                                            │ [rows: INSERT only]
services/mutator (loop + jitter)            │
   └─ fablab.mutate.runner                  │
        └─ lifecycles.ProductionRunStatus ──▶┘ [UPDATE / DELETE  ⇒ real change history]
```

#### Acceptance Criteria

- [ ] `03_grant_mirroring.sql` runs top-to-bottom on a fresh Azure SQL DB with no manual step
- [ ] No file in `platform/0-sources/` calls `sp_cdc_enable_db` or `sp_cdc_enable_table`
- [ ] `rcd-corp` source is byte-identical to upstream — configuration only, asserted by a checksum or pinned version
- [ ] `entrypoint.sh` refuses a second `generate` against a populated database unless `RCD_FORCE_REGENERATE=1` (AT-020)
- [ ] After 10 mutator passes, `production_runs` contains at least one row that has changed status **at least twice**
- [ ] `tests/unit/test_lifecycles.py` rejects `completed → scheduled` and accepts both documented cycles
- [ ] Mutator issues zero illegal transitions across a 100-pass run

### S04 — Mirror Azure SQL, enable the delta change data feed, and shortcut both into Bronze

| | |
|---|---|
| **Depends on** | S02, S03 |
| **Specialist** | `fabric-architect` |
| **Primary files** | [platform/3-streaming/mirroring/azuresql/, platform/1-onelake/mirroring/enable_cdf.py, platform/1-onelake/shortcuts/] |

#### Description

Stands up the zero-ETL path: a MirroredDatabase over Azure SQL, the **paid** delta change data feed
that gives S05 something to window over, and the two Bronze shortcuts (table + `_change_data`).
Delivers AT-001 — Bronze is populated **with no pipeline having run**. Prerequisite for S05; this
is where ADR-14's ordering constraint bites hardest.

#### Actual Plan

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

#### Architecture

```text
Azure SQL ──(zero-ETL, no pipeline)──▶ MirroredDatabase item
                                            │  [merge in place: current-state replica]
                                            ├─ <table>            ──shortcut──▶ lh_bronze/mirrored_azuresql/*
                                            └─ <table>/_change_data ─shortcut─▶ lh_bronze/.../_change_data
                                                   ▲                                   │
                                   enable_cdf.py ──┘ [BEFORE mutator; no backfill]      ▼
                                                                                 (S05 reads this)
```

#### Acceptance Criteria

- [ ] Bronze shows mirrored rows **with zero Data Factory pipelines having run** (AT-001)
- [ ] `tables.json` names 8 tables explicitly; `attendance` is absent; "Mirror all data" is not used
- [ ] `enable_cdf.py` is idempotent — a second run makes no change and exits 0
- [ ] `make sources` runs `enable_cdf.py` **before** the mutator; reordering them fails a test
- [ ] A read of `_change_data` after 10 mutator passes returns rows whose `_change_type` includes `update_postimage` and at least one `delete`
- [ ] `test_cdf_contract.py` asserts the actual CDF column set and **fails loudly** if it differs from the three documented columns
- [ ] Two shortcuts exist per mirrored table (table + `_change_data`); neither is a shortcut-to-shortcut
- [ ] `wh_gold` deploys as a shell with **0** tables — Gold DDL is absent from this story

### S05 — Normalise change metadata and build SCD2 by window function

| | |
|---|---|
| **Depends on** | S01, S04 |
| **Specialist** | `spark-engineer` |
| **Primary files** | [libs/fablab/src/fablab/silver/changetype.py, libs/fablab/src/fablab/silver/scd2.py, notebooks/silver_scd2.py, tests/unit/test_scd2.py] |

#### Description

The analytical heart of the lab, and the story v1.1 rewrote most heavily. Projects two
incompatible published change vocabularies onto one internal contract, then derives SCD2 history as
a pure ranking problem over that feed. Delivers AT-004 (≥2 non-overlapping versions) and AT-005
(deletes as a terminal version). Prerequisite for S07.

#### Actual Plan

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

#### Architecture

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

#### Acceptance Criteria

- [ ] `normalise` maps **both** published DeltaFlow vocabularies to the same `_ct` values, case-insensitively
- [ ] `update_preimage` and `pre_update` rows are dropped before ranking — an update produces **exactly one** SCD2 version
- [ ] Zero occurrences of `__rowMarker__` or `__change_type` in the codebase: `grep -r '__rowMarker__\|__change_type' libs/ notebooks/` returns nothing
- [ ] A four-hop lifecycle walk yields **4** versions with **0** overlapping validity windows (AT-004)
- [ ] A replayed (duplicate) change batch adds **0** new versions — full recompute is byte-identical (idempotent)
- [ ] A deleted key has `is_deleted = true`, `is_current = false`, and its history retained (AT-005)
- [ ] Ordering never uses `event_ts` alone; `build_scd2` ranks on `order_col` first
- [ ] An unmapped change-type value leaves `_ct = NULL` and fails `test_changetype_vocab.py` rather than being silently filtered
- [ ] `notebooks/silver_scd2.py` contains no transformation logic — it only reads a spec and calls `fablab`

### S06 — Ingest ADLS files keyed on file identity, not a timestamp watermark

| | |
|---|---|
| **Depends on** | S01, S02 |
| **Specialist** | `spark-engineer` |
| **Primary files** | [libs/fablab/src/fablab/ingest/, platform/1-onelake/bootstrap/ingest_control.sql, notebooks/bronze_files.py] |

#### Description

The batch branch, independent of Mirroring and landable in parallel with S04/S05. Tracks which
files have been ingested rather than a high-water timestamp, because `web_sessions` has no
timestamp column and a watermark cannot detect `rcd-corp` rewriting `data.parquet` in place
(ADR-6). Delivers AT-009, AT-010, AT-015. Prerequisite for S08.

#### Actual Plan

1. `platform/1-onelake/bootstrap/ingest_control.sql` — the `ingest_control` Delta table:
   `pipeline`, `path`, `size`, `mtime`, `run_id`, `ingested_at`. This is the only bootstrap SQL
   that survives v1.1 (row 66 was retired — Gold DDL moved to dbt).
2. `platform/1-onelake/shortcuts/adls_landing.json` — Files-section shortcut to ADLS `landing/`.
3. `libs/fablab/src/fablab/ingest/discover.py` — DESIGN Pattern 3, normative:

   ```python
   CONTROL_TABLE = "ingest_control"

   @dataclass(frozen=True)
   class FileId: path: str; size: int; mtime: int

   def unseen(spark: SparkSession, pipeline: str, candidates: list[FileId]) -> list[FileId]
   def mark_ingested(spark, pipeline: str, files: list[FileId], run_id: str) -> None
   ```

   Identity is the `(path, size, mtime)` triple — so a rewritten `data.parquet` with the same path
   but a new size/mtime reads as **unseen** and is re-ingested. That is the behaviour a watermark
   cannot produce.
4. `libs/fablab/src/fablab/ingest/files.py` — Parquet reader for M1 (CSV/XLSX land in M4).
5. `libs/fablab/src/fablab/ingest/delta.py` — Bronze write plus audit columns (`_ingested_at`,
   `_run_id`, `_source_path`).
6. `notebooks/bronze_files.py` — thin adapter over `fablab.ingest`.
7. `pipelines/files_parquet/{pipeline.yml,schema.yml,README.md}` — spec for 6 tables with the
   **`session_id` PK override** for `web_sessions`; README documents the stale-`stream_*.parquet`
   hazard and the reset procedure.
8. `tests/unit/test_discover.py` — an unchanged file is skipped; a file rewritten at the same path
   with a new size **or** a new mtime is re-ingested; an empty candidate list is a no-op.
9. `tests/integration/test_files_parquet.py` — AT-009, AT-010, AT-015.
10. `tests/contracts/test_schema_matches_rcd_docs.py` (AT-011) and
    `test_every_source_has_a_pipeline.py` — schema drift guard against
    `rcd-corp/docs/sources/parquet.md`, and an inventory check against `routing.py`.

#### Architecture

```text
ADLS landing/parquet/<table>/{data,stream_*}.parquet
      │  (Files shortcut, read-only)
      ▼
discover.unseen(pipeline, candidates)   ◀── ingest_control  [path+size+mtime]
      │   [rewritten data.parquet ⇒ new size/mtime ⇒ UNSEEN ⇒ re-ingest]
      ▼
files.read_parquet ──▶ delta.write_bronze  [+_ingested_at, _run_id, _source_path]
      │
      ▼
discover.mark_ingested(..., run_id)  ──▶ ingest_control (append)
```

#### Acceptance Criteria

- [ ] Re-running ingestion with no new files ingests **0** rows and appends **0** control entries
- [ ] A `data.parquet` rewritten in place (same path, new size/mtime) **is** re-ingested — the case a watermark misses (AT-010)
- [ ] `web_sessions` uses `session_id` as its PK via the spec override, not an inferred key
- [ ] Every Bronze file table carries `_ingested_at`, `_run_id`, `_source_path`
- [ ] `test_schema_matches_rcd_docs.py` fails if `rcd-corp/docs/sources/parquet.md` drifts from `schema.yml` (AT-011)
- [ ] `test_every_source_has_a_pipeline.py` fails if a source in `routing.py` has no `pipeline.yml`
- [ ] No timestamp watermark appears anywhere in `fablab.ingest`
- [ ] Ingestion is re-runnable after a mid-run failure without duplicating rows

### S07 — Build Gold in dbt — schemas, marts, and the only FK control that exists

| | |
|---|---|
| **Depends on** | S05 |
| **Specialist** | `dbt-specialist` |
| **Primary files** | [dbt_project.yml, warehouse/profiles.yml, warehouse/models/, warehouse/tests/] |

#### Description

Turns Silver into star-schema marts in `wh_gold`, and owns Gold DDL outright because the Warehouse
deploys as a shell (ADR-11). Delivers AT-008's cross-engine FK integrity — which the engine will
never enforce, so the dbt test is the sole control. Prerequisite for S08 and S09.

#### Actual Plan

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

#### Architecture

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

#### Acceptance Criteria

- [ ] `dbt_project.yml` sits at the **repo root** with `model-paths: ["warehouse/models"]`, and its header explains why
- [ ] `profiles.yml` contains **no `driver:` key** and does not point at a SQL analytics endpoint
- [ ] `dbt run` creates every Gold schema from an empty `wh_gold` — no bootstrap SQL, no `.sqlproj`, no DACPAC in the repo
- [ ] `assert_no_orphan_fk.sql` **fails** when an orphan row is injected, and passes when it is removed (AT-008)
- [ ] `assert_scd2_no_overlap.sql` returns 0 rows against S05's output (AT-004)
- [ ] `mart_production_yield` joins across both documented cross-engine FKs
- [ ] No ephemeral models and no `indexes` config anywhere in the project
- [ ] `test_crossdb_join.py` proves a three-part-name join with < 60 s lag (AT-007)
- [ ] Project compiles under dbt-core **1.11** (the Job runtime), not only under 1.12 locally

### S08 — Control plane: three pipelines, two Activator rules, and a scheduled Silver

| | |
|---|---|
| **Depends on** | S06, S07 |
| **Specialist** | `fabric-pipeline-developer` |
| **Primary files** | [platform/2-orchestration/pipelines/, platform/2-orchestration/activator/, libs/fablab/src/fablab/lakehouse/maintenance.py] |

#### Description

Builds the orchestration layer and — just as importantly — proves what it does **not** own.
Data Factory gets exactly three pipelines; neither CDC path appears in any of them. Delivers AT-006
and AT-012. Carries v1.1's most behavioural correction: Silver on the Mirroring path runs on a
**schedule**, because shortcut-backed data emits no OneLake events (ADR-3).

#### Actual Plan

1. `platform/2-orchestration/pipelines/files_parquet/definition.json` — Notebook activity over
   `notebooks/bronze_files.py`, with retry.
2. `platform/2-orchestration/pipelines/warehouse/definition.json` — dbt Job activity invoking the
   root `dbt_project.yml` (S07).
3. `platform/2-orchestration/pipelines/maintenance/definition.json` — the OPTIMIZE/VACUUM sweep.
4. `libs/fablab/src/fablab/lakehouse/maintenance.py` — DESIGN Pattern 4, normative:

   ```python
   def optimize(spark, table: str, zorder: list[str], *, streaming: bool) -> None
   def vacuum(spark, table: str, retain_hours: int = 168) -> None
   ```

   `PARTITIONED BY` for partitioning and `ZORDER` **inside** `OPTIMIZE` for skipping.
   **`CLUSTER BY` is not supported in Fabric — never emit it.** Per ADR-8, V-ORDER is **off** for
   streaming Bronze and **on** for Silver and Gold, so `streaming=True` must suppress it.
5. **Silver trigger — scheduled, 15 minutes.** On the Mirroring path there is no event to react to:
   *"shortcut-backed data"* emits no OneLake events, no event type is commit-grained, and Mirroring
   is not a Fabric job, so Job events do not cover it either. This is what DEFINE A-006 held as a
   fallback; it is now the design.
6. `platform/2-orchestration/activator/files_landed.json` — Activator rule on
   `Microsoft.Fabric.OneLake.FileCreated`, triggering the file-ingest notebook. **File branch
   only.** Respect the documented limits: same region required, 500 rules per Activator item,
   10,000 events/sec/rule, **50 Fabric-item activations per user per minute**, latency "up to 10
   minutes", actions are fire-and-forget.
7. `platform/2-orchestration/activator/pipeline_failed.json` — failure alert rule.
8. `platform/2-orchestration/README.md` — **what the control plane does not own**, stated plainly;
   this README is a teaching artifact, not boilerplate.
9. `pipelines/README.md` — which paths are orchestrated and which are deliberately not.
10. `tests/contracts/test_no_orchestration_for_streaming_paths.py` — **AT-012** structural guard:
    parses every pipeline `definition.json` and asserts **0** activities reference `mirror_*`,
    `cdc_*` or `otel_*`. This test is the enforcement mechanism for the whole plane-separation
    claim, so it must fail loudly if someone adds such an activity later.

#### Architecture

```text
CONTROL PLANE (Data Factory — exactly three pipelines)
  files_parquet  ──▶ notebooks/bronze_files.py      ◀─ Activator: FileCreated   [file branch]
  warehouse      ──▶ dbt Job (root dbt_project.yml)
  maintenance    ──▶ fablab.lakehouse.maintenance   [ZORDER in OPTIMIZE; no CLUSTER BY]
                                                     [V-ORDER off on streaming Bronze]

  silver_scd2    ──▶ 15-min SCHEDULE  [no OneLake events on shortcut-backed data — ADR-3]

NOT ORCHESTRATED (and a test proves it)
  mirror_azuresql · cdc_* · otel_*   ──▶ 0 pipeline activities  [AT-012]
```

#### Acceptance Criteria

- [ ] Exactly **three** pipeline definitions exist; no fourth appears
- [ ] **0** pipeline activities reference `mirror_*`, `cdc_*` or `otel_*`, asserted by `test_no_orchestration_for_streaming_paths.py` (AT-012)
- [ ] With **every** Data Factory pipeline disabled, rows still arrive in Bronze from the Mirroring path (AT-006)
- [ ] Silver on the Mirroring path is triggered by a 15-minute schedule, not an Activator rule
- [ ] `files_landed.json` subscribes only to file-path events; it does not attempt to watch mirrored tables
- [ ] `maintenance.py` never emits `CLUSTER BY`: `grep -r 'CLUSTER BY' libs/` returns nothing
- [ ] `optimize(..., streaming=True)` suppresses V-ORDER; `streaming=False` applies it (ADR-8)
- [ ] `platform/2-orchestration/README.md` states what the control plane excludes and why

### S09 — Promote dev to test with fabric-cicd, find_replace plus a Variable Library

| | |
|---|---|
| **Depends on** | S04, S07, S08 |
| **Specialist** | `fabric-cicd-specialist` |
| **Primary files** | [workspaces/parameter.yml, workspaces/variables/variable_library.json, .github/workflows/] |

#### Description

Closes the promotion loop: every Fabric item deploys dev→test→prod from Git with no hardcoded
connection string. Delivers AT-017, narrowed at v1.1 to **promotable** items because `find_replace`
cannot reach three of this design's most environment-specific item types (ADR-18). Depends on the
items existing, so it lands after S04, S07 and S08.

#### Actual Plan

1. `workspaces/parameter.yml` — legal top-level keys are exactly `extend`, `find_replace`,
   `key_value_replace`, `spark_pool`, `semantic_model_binding`. Nothing else parses.
   - `$sqlendpointfqdn` is available from 1.5.0; `$ENV:` needs
     `enable_environment_variable_replacement`.
   - `key_value_replace` entries must use **filter-expression** JSONPath, e.g.
     `$.properties.activities[?(@.name=="Copy Data")].typeProperties...` — all 11 documented
     examples use filters, **none uses an array index**. An indexed path is a fabricated form and
     will not match.
2. `workspaces/variables/variable_library.json` — carries environment values for the item types
   `find_replace` **skips**: **`Warehouse`** (Gold), **`Eventhouse`** (M2/M3) and **`Reflex`**
   (Activator's item-type name) — three of nine excluded types, and three of the most
   environment-specific items here. Learn recommends Variable Library over `find_replace` where
   both are possible, so this is the documented route, not a workaround.
3. `workspaces/{dev,test,prod}/workspace.yml` — item sets per environment.
4. `libs/fablab/src/fablab/fabric_api/deploy.py` — `fabric-cicd` wrapper. **`token_credential` is
   required**; `DefaultAzureCredential` and implicit notebook auth are no longer supported. Every
   deploy is a **full deploy with no commit diffs** — do not build a diffing layer and assume it.
5. `.github/workflows/terraform-plan.yml` — plan on PR; the AT-016 idempotency check.
6. `.github/workflows/fabric-deploy.yml` — dev→test via `fabric-cicd`, then **grep the deployed
   definitions for any dev connection string** and fail on a hit (AT-017).
7. **Workspace↔Git integration is out of scope by decision (ADR-17).** SPN-based Git connection to
   GitHub is unsupported — Azure DevOps only — and `fabric_workspace_git` cannot be
   `terraform import`ed. `fabric-cicd` reads a local repository directory and needs no workspace Git
   link, so AT-016's "0 portal steps" stays literally true. Document the manual link as an optional
   demo; do **not** wire it into CI.
8. Note for the build agent: Notebook and Environment **Resources** are never deployed by
   `fabric-cicd`, so anything a notebook needs at runtime must come from the Environment item or
   OneLake — never from a `resources/` folder.

#### Architecture

```text
git push ──▶ .github/workflows/fabric-deploy.yml
                  │
                  ├─ fabric-cicd  (token_credential; FULL deploy, no diffs)
                  │     ├─ find_replace      ──▶ Notebook · Pipeline · Lakehouse · SemanticModel
                  │     └─ Variable Library  ──▶ Warehouse · Eventhouse · Reflex   [find_replace SKIPS these]
                  │
                  ▼
            ws_dev ──▶ ws_test ──▶ ws_prod
                  │
                  └─ grep deployed defs for dev connection strings ⇒ FAIL on hit   [AT-017]

NOT wired: workspace↔GitHub Git integration  [SPN unsupported — ADR-17]
```

#### Acceptance Criteria

- [ ] `parameter.yml` uses only the five legal top-level keys
- [ ] Every `key_value_replace` JSONPath uses a **filter expression**, never an array index
- [ ] `variable_library.json` covers `Warehouse`, `Eventhouse` and `Reflex`; `find_replace` is not relied on for any of them
- [ ] **100% of promotable items** land in test bound to test connections, with the exceptions enumerated in the workflow output (AT-017)
- [ ] `fabric-deploy.yml` **fails** when a dev connection string is present in a deployed definition
- [ ] Deployment uses `token_credential`; no `DefaultAzureCredential` anywhere
- [ ] CI performs **0** portal steps and does not attempt a workspace Git link (AT-016)
- [ ] No notebook depends on a `resources/` folder for runtime files

### S10 — Direct Lake serving, the reader docs, and the end-to-end spine test

| | |
|---|---|
| **Depends on** | S08, S09 |
| **Specialist** | `fabric-architect` |
| **Primary files** | [platform/4-serving/powerbi/, docs/, tests/e2e/test_spine.py] |

#### Description

Makes the lab legible and provable: a Direct Lake semantic model and report over Gold, the
reader-facing documentation including the cost model, and the single e2e test that walks the whole
spine. Lands last because the spine test depends on every path being live.

#### Actual Plan

1. `platform/4-serving/powerbi/semantic_model/definition/*` — Direct Lake model over `wh_gold`.
   Note the identity-passthrough gap: with Direct Lake over SQL or T-SQL in **Delegated** identity
   mode the caller's identity is **not** passed to a shortcut target — use Direct Lake over OneLake
   or T-SQL **User** identity mode.
2. `platform/4-serving/powerbi/reports/production_yield.json` — the AT-012 report over the flagship
   mart.
3. `docs/ARCHITECTURE.md` — this design, reader-facing. Must state the three things a reader will
   otherwise get wrong: Mirroring **merges in place** (so CDF is why history exists), CDC and
   Mirroring are **mutually exclusive on one database**, and Silver is **scheduled** on the
   Mirroring path rather than event-driven.
4. `docs/RUNBOOK.md` — boot order (**`enable_cdf.py` before the mutator**), reset procedures, and
   AT-020 recovery after an accidental `generate`.
5. `docs/COST.md` — the CU model, and three cost facts v1.0 lacked:
   - the delta change data feed is a **paid** extended capability, 3 CU-hours on the
     `DataMovementIncrementalCopy` meter, billed **per mirror** not per table;
   - **pausing does not eliminate cost** — mirroring storage is billed while the capacity is paused;
   - **a stop/start is not a pause**: restarting replication reseeds every table from scratch, and
     a long pause can force a full reseed to release the source transaction log.
6. `docs/TEACHING.md`, `docs/TOOL_EVALUATION.md`, `docs/OSS_VS_FABRIC.md` (stub in M1 — the full
   per-slot comparison lands in M5).
7. `tests/e2e/test_spine.py` — AT-004, AT-005, AT-006, AT-014. The AT-014 case asserts
   **0 rows lost, 0 duplicate PKs, and no unintended reseed**, and must **pause** the capacity
   rather than stop/start it, since those are different operations with different consequences.
   Guard against a false green: assert a **non-empty** `_change_data` read before asserting on SCD2
   versions, or an empty history will pass every version check trivially.

#### Architecture

```text
wh_gold.mart_production_yield
      │ Direct Lake  [User identity mode — Delegated breaks shortcut passthrough]
      ▼
Power BI semantic model ──▶ production_yield report

tests/e2e/test_spine.py
  1. assert _change_data read is NON-EMPTY        [else every later assert passes trivially]
  2. mutate ⇒ ≥2 SCD2 versions, 0 overlap         [AT-004]
  3. delete ⇒ is_deleted, history retained        [AT-005]
  4. disable ALL pipelines ⇒ rows still arrive    [AT-006]
  5. PAUSE capacity 10 min ⇒ resume: 0 lost, 0 dup, NO reseed   [AT-014]
```

#### Acceptance Criteria

- [ ] Direct Lake report renders from `wh_gold` with no import refresh
- [ ] Semantic model uses an identity mode that preserves shortcut passthrough
- [ ] `docs/COST.md` states the CDF charge, that pausing shifts cost into storage, and that stop/start reseeds
- [ ] `docs/RUNBOOK.md` boot order puts `enable_cdf.py` **before** the mutator
- [ ] `docs/ARCHITECTURE.md` states merge-in-place, CDC/Mirroring exclusivity, and the scheduled Silver trigger
- [ ] `test_spine.py` asserts a non-empty CDF read **before** asserting on versions
- [ ] AT-014 case **pauses** the capacity (not stop/start) and asserts 0 lost, 0 duplicate PKs, **and no reseed**
- [ ] All five spine steps pass against a live F4 capacity
- [ ] `docs/OSS_VS_FABRIC.md` exists as a stub with the per-slot table skeleton

---

# Part 8 — Verified Platform Facts

Every decision in Part 3 rests on these facts. They were gathered from `learn.microsoft.com` and
first-party repositories, then **independently fact-checked by a separate pass** that re-fetched
each primary source and tried to refute the claim. That pass returned FAIL on eight claims and
forced 36 corrections before this content was accepted — including two that would have shipped
broken code (a fabricated JSONPath, and a `GRANT` block that could not run).

**How to read the confidence figures and the hedges.** A confidence below 0.90 means a load-bearing
claim rests on documented *absence* or on a single source. Sentences of the form *"not documented in
Microsoft Learn as of 2026-12-03"* are deliberate: they mark the boundary of what the vendor
actually states, and removing them would convert an open question into a false certainty. Several
pages carry Microsoft's own `ai-usage: ai-assisted` flag, noted where it matters.

**Source tiering used throughout:** `learn.microsoft.com` and first-party repositories are
authoritative; `blog.fabric.microsoft.com` is secondary and used for GA dates only; community
sources are demoted and never anchor a limit, a column name or a status label.

> These eight documents were validated on **2026-12-03** and are reproduced here in full and
> unedited. Fabric moves quickly: treat anything version-sensitive as needing a re-check against
> Learn before it drives a decision. The validation date is on each one.


## Mirroring

*Verified 2026-12-03 · confidence 0.80 · originally `02-data-engineering/concepts/mirroring.md`*

### Mirroring

> **Purpose**: Zero-ETL replication of external databases into OneLake as Delta tables; what it exposes, what it costs, and when to use something else
> **Confidence**: 0.80 (several load-bearing Learn pages carry `ai-usage: ai-assisted`; see Confidence Notes)

#### Overview

Mirroring continuously replicates a source into OneLake as Delta tables with no pipeline to build. Fabric runs a replicator that "immediately merges incoming changes into the target delta table"; changes can be published as fast as every 15 seconds. A mirrored table is therefore a **current-state merged replica**, not a change log. Three approaches exist: **database mirroring** (data copied), **metadata mirroring** (catalog only; data stays at source and is reached via OneLake shortcuts) and **open mirroring** (any producer writes change files to a landing zone).

#### Supported Sources (Learn source table, 2026-12-03)

Status key: Learn's source table publishes "(preview)" labels (MySQL, Dremio, SharePoint List). It never states the rest are GA -- "generally available" below is an inference from label absence.

| Source | Type | Status |
|--------|------|--------|
| Azure SQL Database, Azure SQL Managed Instance, SQL Server | Database | GA |
| Azure Cosmos DB (NoSQL API only) | Database | GA |
| Azure Database for PostgreSQL | Database | GA |
| Azure Database for MySQL | Database | Preview |
| Oracle, SAP, Google BigQuery | Database | GA |
| Snowflake | Database + metadata | GA |
| SharePoint List | Database + metadata | Preview |
| Azure Databricks (Unity Catalog) | Metadata only | GA |
| Dremio catalog | Metadata only | Preview |
| Open mirrored databases | Open | GA |
| Fabric SQL database | Database, automatic, cannot be turned off | GA |

- Azure Monitor appears in a troubleshooting table but not in the source table; type and status not documented in Microsoft Learn as of 2026-12-03.
- Exact per-source GA dates: not documented in Microsoft Learn as of 2026-12-03 (blog posts only; not verified).
- **Cosmos DB for MongoDB vCore** is supported by neither mirroring (the Cosmos matrix lists "DocumentDB (vCore-based): No" and RU-based MongoDB: No) nor, per the connector pages reviewed, either Eventstream CDC connector (MongoDB CDC offers Atlas and self-managed; Azure Cosmos DB CDC is NoSQL API only). The CDC half is read from absence in the wizard options.
- Per-source limit pages for Oracle, Snowflake, SQL Server, SAP, BigQuery, PostgreSQL, MySQL, SQL MI and others were not reviewed. Limits below are **Azure SQL Database-specific unless stated**; they differ per source (for example `varchar(max)` is 1 MB for SQL sources, 2 MB for Cosmos DB).

#### Per-Table Selection

Supported for Azure SQL Database at configuration time: disable **Mirror all data** and pick tables. Changeable later via **Configure replication**.

| Behaviour | Documented outcome |
|-----------|--------------------|
| Remove a table from mirroring | "no longer replicated and its data is deleted from OneLake"; re-adding implies a fresh seed |
| Source table dropped, selective mode | Mirrored table stays, monitoring shows "source table doesn't exist" until you remove it |
| Source table dropped, Mirror all data | Mirrored table is deleted too |
| More than 1,000 tables | Hard cap. With Mirror all data, the first 1,000 sorted by schema then table name win; the rest are not mirrored |
| Cosmos DB | Container-level selection |
| Views | Not replicated by core mirroring |

#### Cost and CU Model

| Item | Rule |
|------|------|
| Replication compute | Free and not charged to capacity on provisioned **F2 or higher**. F0 is charged (meter values not verified here) |
| Storage | Free up to 1 TB per CU purchased (F64 = 64 TB), exclusively for mirroring; billed beyond that **or when the capacity is paused** |
| Scaling capacity down | May create a storage charge because the free allowance shrinks |
| Querying (SQL, Power BI, Spark) and direct OneLake reads | Normal consumption rates |
| Ingress | Not charged. Cross-region source to capacity incurs egress |

Wording drift: the extended-capabilities pages say flatly "storage for mirroring is free", omitting the cap and the paused exception. The overview is more complete and governs.

#### Paused Capacity and Stop/Start

- A running capacity is required. Paused or deleted: mirroring stops, nothing replicates, and the mirrored item cannot be listed or accessed. Storage is still billed while paused.
- On resume, status shows Paused and you must select **Resume replication**. After a long pause mirroring "might not resume from its stopping point and reseeds data from the beginning" (releases source log space).
- **Stop/start is not a pause.** Starting mirroring "reseeds all the tables, effectively starting from scratch." Stop replication leaves OneLake files as is.
- Throttled capacity: replication continues once capacity recovers. Any DDL on a mirrored table restarts that table's snapshot.

#### Change Metadata Columns (qualifier-critical)

| Mode | Change-metadata columns on the mirrored table |
|------|-----------------------------------------------|
| **Core** mirroring | None documented. Applies to **core mirroring only** |
| CDF extended capability **enabled** | Statement above is false: CDF reads add `_change_type`, `_commit_version`, `_commit_timestamp` |
| Open mirroring | `__rowMarker__` is a **landing-zone input contract**, not an output column you read |

- The core-mirroring negative is **partly absence-of-evidence**: no Learn page says "no change-metadata columns", and none states `__rowMarker__` is dropped from the target. It is inferred from merge semantics and from Microsoft selling CDF as a separate paid feature.
- `__rowMarker__` values are `0` Insert, `1` Update, `2` Delete, `4` Upsert. **There is no `3`.** Unmarked initial-load files are treated as inserts.

#### CDF Extended Capability

- Optional, **paid** add-on; enabled **per mirrored database**, not per table. Available for all mirroring sources including open mirroring partners.
- Rate: **3 CU-hours** on the `DataMovementIncrementalCopy` meter, reported per mirrored database item. Learn gives no unit denominator, and the same figure is listed for Mirroring views.
- Billed for incremental replication work and user-error failures; not for idle time or system-error iterations.
- **Does not backfill**: only changes after enablement are captured. It adds `_change_data` files, so storage grows and `VACUUM` retention limits how far back you can read.
- **GA/Preview status of the CDF capability is documented nowhere.** Adversarial verification found no page stating CDF is GA (or Preview); do not assert GA.
- A **Lakehouse shortcut is required to query CDF from Spark/notebooks** (and currently Copy Job), not for all consumption. The **Mirrored Database Change Feed** connector streams CDF into Eventstream, which can "route to destinations such as Eventhouse or set up Activator alerts", with no shortcut: **Preview** (stated only on the mirroring CDF page, `ai-usage: ai-assisted`). Data pipelines have no native incremental copy from CDF.

#### CDC Mutual Exclusion

**CDC-enabled Azure SQL Database cannot be mirrored.** This is a database-level limitation (whole database, matching the scope of `sys.sp_cdc_enable_db`), not table- or column-level. The Eventstream Azure SQL CDC page says the converse: "Don't enable mirroring in your Azure SQL database." Verified for Azure SQL Database only; **SQL MI and SQL Server 2025 were not checked.** Synapse Link for SQL, delayed transaction durability and a database already mirrored in another workspace also block it.

#### Decision Table

| Need | Mirroring | Eventstream CDC | Copy activity |
|------|-----------|-----------------|---------------|
| Effort | No pipeline; pick tables | Configure connector and stream | Author and schedule pipeline |
| Landing shape | Delta, current state (CDF optional) | Stream; DeltaFlow is Preview and schema-associated | Whatever the sink is |
| Latency | Seconds to minutes (15 s publish floor) | Streaming | Schedule-bound |
| Row-level change history | Only with paid CDF | Yes, as events | Only via your own watermark |
| Same Azure SQL DB | Excludes CDC | Requires CDC; excludes mirroring | Neutral |
| Cost | Compute free on F2+; CDF paid | Eventstream consumption | Pipeline CU |
| Pick when | Replica, minimal ops | Event-driven, sub-minute reactions | Unsupported source, transforms, batch |

Rows beyond the exclusion and CDF facts are authors' judgement, not Learn statements. Eventstream restrictions on Lakehouse destinations are scoped to the existing (non-schema-aware) experience and are not repeated here.

#### Common Mistakes

##### Wrong

```text
"Mirrored tables never have change-metadata columns."
"The Lakehouse shortcut is required to consume mirrored CDF."
"Enable CDC on Azure SQL, then mirror it."
"__rowMarker__ tells me the operation on a mirrored row."
"Pausing the capacity stops mirroring cost."
```

##### Correct

```text
Core mirroring documents none; with CDF enabled, read _change_type etc.
Shortcut is needed for Spark/Copy Job; Eventstream connector (Preview) needs none.
Pick one per database: CDC (Eventstream) or mirroring.
__rowMarker__ is what a producer writes into the Open Mirroring landing zone.
Paused capacity still bills mirroring storage; stop/start reseeds all tables.
```

#### Confidence Notes

- Pages marked `ai-usage: ai-assisted`: Azure SQL limitations (CDC exclusion), Mirroring CDF, extended-capabilities billing (3 CU-hours), Fabric Delta CDF (column names). Claims on them are quoted but less independently corroborated.
- That a *mirrored* table's CDF read returns exactly the three columns is inferred from the generic Delta CDF page; no Mirroring page names them.
- Open mirroring partner count: not asserted (page changes frequently).

#### Related

- *Shortcuts*
- *Mirroring Setup (pattern)* (Part 8: Mirroring - setup procedure)
- *Incremental Load*
- *Slowly Changing Dimensions*

---

## Mirroring — setup procedure

*Verified 2026-12-03 · confidence 0.75 · originally `02-data-engineering/patterns/mirroring-setup.md`*

### Mirroring Setup with Change Data Feed

> **Purpose**: End-to-end procedure to mirror an Azure SQL Database, enable the paid change data feed (CDF), expose it through a Lakehouse shortcut and read row-level changes from PySpark
> **Confidence**: 0.75 (CDF pages are `ai-usage: ai-assisted`; the three CDF columns are documented on the generic Fabric Delta CDF page, not on a Mirroring page)

#### Overview

Core mirroring gives a merged current-state replica with no change-metadata columns. The CDF extended capability adds row-level change records readable through Delta `readChangeFeed`. This pattern covers Azure SQL Database as the source. Concepts, costs and limits are in *Mirroring* (Part 8: Mirroring).

#### When to Use

- You need inserts, updates and deletes as rows (for history building or incremental downstream loads) from a mirrored source, and can pay the CDF add-on (3 CU-hours rate; unit denominator undocumented).
- You read from Spark/notebooks. For Eventstream, Eventhouse or Activator routing use the Mirrored Database Change Feed connector (Preview) instead; it needs no shortcut.
- Skip CDF if a current-state replica suffices. Skip mirroring if you must enable CDC on the same Azure SQL database (they are mutually exclusive).

#### Implementation

##### Step 1: Prerequisites

| Requirement | Detail |
|-------------|--------|
| Capacity | Running Fabric capacity (F2 or higher, or trial) |
| Workspace role | Admin or Member |
| Tenant settings | "Service principals can call Fabric public APIs" and "Users can access data stored in OneLake with apps external to Fabric" |
| Source type | Writable primary Azure SQL Database; same Entra tenant as the workspace |
| Server identity | SAMI or UAMI enabled and set as the server's **primary** identity (UAMI is preview) |
| Source permissions | `SELECT`, `ALTER ANY EXTERNAL MIRROR`, `VIEW DATABASE PERFORMANCE STATE`, `VIEW DATABASE SECURITY STATE`. Entra server principals are **preview** for Azure SQL Database |
| Other blockers | Delayed transaction durability enabled; Synapse Link for SQL; already mirrored in another workspace |

```sql
-- Documented on Learn (azure-sql-database-tutorial, ms.date 2026-10-08).
-- Step 1, in [master] -- SQL auth, or FROM EXTERNAL PROVIDER for Entra/SPN/workspace identity:
CREATE LOGIN [fabric_login] WITH PASSWORD = '<strong password>';
-- CREATE LOGIN [bob@contoso.com] FROM EXTERNAL PROVIDER;

-- Step 2, in the user database to be mirrored:
CREATE USER [fabric_user] FOR LOGIN [fabric_login];
GRANT SELECT, ALTER ANY EXTERNAL MIRROR, VIEW DATABASE PERFORMANCE STATE, VIEW DATABASE SECURITY STATE TO [fabric_user];
```

##### Step 2: CDC mutual-exclusion check (do this first)

CDC-enabled Azure SQL Database cannot be mirrored, a whole-database rule. Confirm CDC is off before creating the mirror and do not run CDC scripts (for example `sys.sp_cdc_enable_db`) against a mirrored database. Verified for Azure SQL Database only; SQL MI and SQL Server 2025 not checked.

```sql
-- sys.databases.is_cdc_enabled: bit, "1 = Database is enabled for change data
-- capture" (sys.databases catalog view, ms.date 2026-04-27; in scope for Azure SQL DB).
SELECT name, is_cdc_enabled FROM sys.databases WHERE name = DB_NAME();
```

##### Step 3: Create the mirror and select tables

1. In the workspace, create a mirrored database for Azure SQL Database and connect with the principal above.
2. On **Configure mirroring**, turn **Mirror all data** off and tick individual tables (maximum 1,000; with Mirror all data the first 1,000 alphabetically win and the rest are silently not mirrored).
3. Start mirroring and wait for tables to reach running status.
4. Change the selection later with **Configure replication**. Removing a table deletes its data from OneLake; re-adding means a new seed.

Excluded by core mirroring: views, tables with `json`/`vector` columns, clustered columnstore, temporal/ledger history, Always Encrypted, in-memory, graph and external tables. A DDL change reseeds that table; `SWITCH PARTITION` and `ALTER PRIMARY KEY` are disallowed.

##### Step 4: Enable CDF **before** changes you need

CDF does not backfill. Enable it before the workload whose history you need starts writing.

- Portal: mirrored database settings (gear), **Delta table management**, tick **Enable delta change data feed**. It is per mirrored database, not per table.
- API: call `POST .../mirroredDatabases/{id}/getDefinition`, decode the Base64 `mirroring.json`, add the property below under `target.typeProperties`, re-encode and `POST .../updateDefinition` (URL prefix elided in the notes).

```json
{"defaultSchema": "dbo", "format": "Delta", "enableDeltaChangeDataFeed": true, "retentionInDays": 1}
```

Billing begins at the mirror level (tables and any views together, one unified charge).

##### Step 5: Create the Lakehouse shortcut

A Lakehouse shortcut is required to query CDF from Spark/notebooks; you cannot query CDF directly from the mirrored database item.

1. In a Lakehouse (same or another workspace): **Get data**, **New shortcut**, **Microsoft OneLake**.
2. Pick the mirrored database, tick the tables, **Next**, **Create**.
3. Wait up to a minute for Table API recognition. Shortcut names cannot contain spaces (not recognised as Delta), `%`, `+` or non-Latin characters; Tables-folder shortcuts sit at the top level only.

##### Step 6: Read CDF from PySpark

```python
LAKEHOUSE, TABLE = "<lakehouse_name>", "<table_name>"

changes = (
    spark.read.format("delta")
    .option("readChangeFeed", "true")
    .option("startingVersion", 0)          # or startingTimestamp / endingTimestamp
    .table(f"{LAKEHOUSE}.{TABLE}")
)
changes.printSchema()   # confirm _change_type, _commit_version, _commit_timestamp are present

### Drop before-images; keep inserts, after-images, deletes
current_view = changes.filter("_change_type != 'update_preimage'")
current_view.select("_change_type", "_commit_version", "_commit_timestamp", "*").show(20)
```

SQL equivalent: `SELECT * FROM table_changes('<lakehouse_name>.<table_name>', 0)`.

| Column | Documented meaning |
|--------|--------------------|
| `_change_type` | `insert`, `update_preimage`, `update_postimage`, `delete` |
| `_commit_version` | "The Delta table version where the change was committed" |
| `_commit_timestamp` | "The commit timestamp for that table version" |

`UPDATE` and `MERGE` emit both preimage and postimage; `OPTIMIZE`/`REORG` emit nothing. **`_commit_version` is documented only as the Delta table version of the commit.** Docs do not state it is monotonic, increasing or gap-free; validate any ordering or high-water-mark logic empirically.

##### Step 7: Verify

```python
from pyspark.sql import functions as F

changes.groupBy("_change_type").count().show()
changes.agg(F.min("_commit_version"), F.max("_commit_version"),
            F.max("_commit_timestamp")).show()

### Make a known source change (UPDATE one row), wait for replication, re-read
### from the last version you saw, and expect one update_preimage + one update_postimage.
last_seen = changes.agg(F.max("_commit_version")).first()[0]
(spark.read.format("delta").option("readChangeFeed", "true")
    .option("startingVersion", last_seen + 1)
    .table(f"{LAKEHOUSE}.{TABLE}").groupBy("_change_type").count().show())
```

Pass criteria: schema shows the three columns, the test update yields a pre/post pair, and rows changed before Step 4 are absent (no backfill). If the columns are missing, CDF may not be enabled or the table name is wrong; whether the read on a mirrored table returns exactly these three columns is inferred, not documented on a Mirroring page.

#### Configuration

| Setting | Where | Notes |
|---------|-------|-------|
| `enableDeltaChangeDataFeed` | `target.typeProperties` in `mirroring.json` | Per mirrored database |
| `retentionInDays` | Same; or Delta table management | Vacuum retention: 1 day for mirrors created from the portal after mid-June 2025, 7 days for older ones |
| Mirror all data | Configure mirroring | Off for per-table selection |
| Throttling | Platform | 1 TB of change data per mirrored database per day, then throttled |

#### Common Mistakes

| Wrong | Correct |
|-------|---------|
| Enabling CDC on the source "to feed" mirroring | CDC blocks mirroring on Azure SQL Database; mirroring does not use it |
| Querying CDF from the mirrored item | Query through a Lakehouse shortcut, or use the Eventstream connector (Preview) |
| Enabling CDF after the data of interest changed | Enable first; there is no backfill |
| Treating `update_preimage` as a version | Filter it out before building versions |
| Assuming `_commit_version` ordering from docs | Not documented as monotonic or gap-free; verify |
| Expecting `__rowMarker__` in output | It is an Open Mirroring input column only |
| Assuming pausing capacity removes cost | Mirroring storage still bills; stop/start reseeds every table |

#### See Also

- *Mirroring (concept)* (Part 8: Mirroring)
- *Shortcuts*
- *Incremental Load*
- *Slowly Changing Dimensions*

---

## Eventstream CDC and DeltaFlow

*Verified 2026-12-03 · confidence 0.70 · originally `02-data-engineering/concepts/eventstream-cdc.md`*

### Eventstream CDC and DeltaFlow

> **Purpose**: Choosing and configuring Fabric Eventstream database CDC connectors, DeltaFlow output, destinations and network reach
> **Confidence**: 0.70 overall (connector, F4 and network facts 0.90; change-metadata values 0.50, see Change-Metadata Contract)

#### Overview

Eventstream CDC connectors read a source database's change log (Debezium-based) and emit change events. DeltaFlow (**Preview**) is an optional output transformation that flattens the nested Debezium envelope into tabular rows and manages destination tables and schemas. Enable it by choosing "Analytics-ready events & auto-updated schema" at the schema handling step; the alternative is "Raw CDC events". Several key pages carry `ai-usage: ai-assisted`; treat them as documentation claims, not product-verified behaviour.

#### Connectors

Status below is read from the "(preview)" label; no page says "generally available" for an individual connector, so "no label" is an inference.

| Connector | Status in docs | DeltaFlow | Reach |
|-----------|----------------|-----------|-------|
| Azure SQL Database CDC | no Preview label | Yes (Preview) | public, or vNet injection |
| Azure SQL Managed Instance CDC | no Preview label | Yes (Preview) | public endpoint must be on, or vNet injection |
| SQL Server on VM CDC | no Preview label | Yes (Preview) | Azure VM, AWS RDS/RDS Custom, GCP Cloud SQL (not Express on AWS/GCP) |
| PostgreSQL CDC | no Preview label | Yes (Preview) | Azure, Amazon RDS/Aurora, Google Cloud SQL; publicly reachable |
| MySQL CDC | no Preview label | not documented | Azure, Amazon RDS/Aurora, Google Cloud SQL; publicly reachable |
| MongoDB CDC | no Preview label | not documented | Atlas or self-managed |
| Azure Cosmos DB CDC | no Preview label | not documented | NoSQL API only; **deletes not captured** |
| Oracle Database CDC | **Preview** | not documented | on-premises or cloud (12c+, LogMiner, ARCHIVELOG) |
| Mirrored Database Change Feed | **Preview** | **not supported** (stated) | needs change feed enabled on the mirror |

DeltaFlow connectors are exactly four (rows marked Yes). A Fabric blog reportedly claims more; blogs are secondary evidence and the docs win. MongoDB CDC does not support Git integration or deployment pipelines.

#### Capacity Floor

Eventstream needs at least **F4**: "Use the Fabric eventstreams feature with at least four capacity units: F4" (a Note phrased as guidance; "requires" is a paraphrase). F2 is excluded.

#### Network Reachability

- Default: the source must be publicly accessible and not behind a firewall or vNet.
- Protected network: use **streaming connector virtual network injection**, backed by a *streaming virtual network data gateway*. It is a third gateway type, not the on-premises gateway and not the Power BI vNet gateway. All eight CDC connectors on the vNet list are supported; Mirrored Database Change Feed is not on it.
- Setup: register `Microsoft.MessagingConnectors`; delegate a subnet to "Messaging Connectors"; vNet in the eventstream's region; no overlap with 10.240.0.0/16 or 10.224.0.0/12; at least 16 IPs (/27 minimum suggested); workspace identity with Network Contributor on the vNet.
- On-premises or non-Azure sources: VPN or ExpressRoute into the vNet.
- "Test connection" is not supported through a gateway.
- SQL-family and PostgreSQL connectors accept Basic authentication only.
- Source-side: Azure SQL needs `sys.sp_cdc_enable_db`; PostgreSQL needs `wal_level=logical`, `max_worker_processes >= 16`, restart, and `ALTER ROLE ... WITH REPLICATION`.
- Azure SQL: Eventstream CDC says "Don't enable mirroring"; core mirroring cannot mirror a CDC-enabled Azure SQL Database. Verified for Azure SQL Database only (not MI or SQL Server).

#### Change-Metadata Contract (contested)

Microsoft publishes two incompatible vocabularies. Neither is confirmed against a live table.

| Source | Operation values | Metadata columns | Dates |
|--------|------------------|------------------|---------|
| DeltaFlow page (sole source, `ai-assisted`) | `Insert`, `Delete`, `Pre_Update`, `Post_Update` | "the five metadata columns" | 2026-03-09 |
| Four connector pages | `insert`, `update`, `delete` | "change type and timestamp" (two) | ms.date 2026-04-02 / 2026-04-03 / 2025-05-23 / 2026-06-10; republished 2026-09-29 or 2026-11-24 |

The DeltaFlow page names the five as `__dbz_operation`, `__dbz_timestamp`, `__dbz_server`, `__dbz_schema`, `__dbz_table`. Case-sensitivity is stated nowhere. By republication date (`updated_at` 2026-09-29/2026-11-24) recency favours the lowercase three-value list; by author-set `ms.date` it does **not** -- the SQL Server on VM page is still stamped 2025-05-23, nine months older than the DeltaFlow page. The five-column page is the only one naming columns at all, and the only `ai-assisted` page of the five. The `__dbz_timestamp` data type is not documented in Microsoft Learn as of 2026-12-03 (examples show ISO-8601 UTC strings).

**Practical rule:** compare case-insensitively (KQL `=~`), accept both the 3-column and 5-column shapes, and treat `Pre_Update` as a before-image to filter out. Confirm once against a live table before relying on either.

**Update ordering:** an update arrives as two rows (`Pre_Update`, `Post_Update`) sharing one timestamp, with no LSN, sequence or transaction-id column documented. A consumer cannot order an update pair, or two same-instant updates, by timestamp alone. Delivery is at-least-once, so consumers must tolerate duplicates. An initial snapshot row appears as `Insert`.

Raw mode emits the nested Debezium envelope (`op`, `ts_ms`, `before`, `after`, `source`). The full set of raw `op` values is not documented in Microsoft Learn as of 2026-12-03 (only `"op": "c"` appears); do not switch on raw `op` without live confirmation.

#### Destinations

| Destination | CDC suitability |
|-------------|-----------------|
| Eventhouse | Documented target for DeltaFlow auto-table creation and schema evolution |
| Custom endpoint, derived stream | Listed in the schema-association restriction below |
| Lakehouse | **Not recommended for CDC** (durable guidance) |
| Activator | **Not** in the legacy schema-association supported set. Reaching it via a derived stream is an inference, not documented. The mirroring CDF page (`ai-assisted`) says this connector can "route to destinations such as Eventhouse or set up Activator alerts" (Preview); the connector's own page never mentions Activator |

**Durable guidance (independent of any destination list):** "using a lakehouse to receive such streaming data, such as database CDC data, isn't recommended." Reason: the Lakehouse table schema is fixed from the first record; extra columns are silently dropped and missing ones null-filled. Microsoft suggests Eventhouse with OneLake availability.

**Scoped restriction:** "only the Eventhouse, custom endpoint, and derived stream destinations support Eventstreams with associated schemas" appears only in the **existing (legacy) Eventstream experience**; each occurrence is followed by "The procedures in this section apply to the existing Eventstream experience." Under **schema-aware Eventstreams (Preview)** no destination list is published, so Lakehouse support there is not documented in Microsoft Learn as of 2026-12-03.

#### Schema Evolution

DeltaFlow documents **additive** changes (new columns, new tables): it updates registered schemas and adjusts destination tables, documented for Eventhouse. Column drop, rename and type change are not documented in Microsoft Learn as of 2026-12-03. Do not edit auto-discovered schemas in the registry editor.

#### Other Limits

Max message 1 MB; max retention 90 days; at-least-once delivery. No throughput figure is published.

#### Decision Table

| Need | Use |
|------|-----|
| Analytics-ready CDC rows from SQL/PostgreSQL, accept Preview | DeltaFlow into Eventhouse |
| Other CDC sources (MySQL, MongoDB, Cosmos, Oracle) | Raw CDC events; parse the envelope |
| Row-level history from a mirrored database | Mirrored Database Change Feed (Preview) |
| CDC into Delta tables for batch use | Eventhouse + OneLake availability, then shortcut |

#### Common Mistakes

##### Wrong

```kql
T | where __dbz_operation == "Insert"   // assumes case is literal
```

##### Correct

```kql
T | where __dbz_operation =~ "insert" and __dbz_operation !~ "Pre_Update"
```

##### Wrong

```text
"Schema-aware Eventstreams can never write to a Lakehouse"
```

##### Correct

```text
Legacy experience: Eventhouse/custom endpoint/derived stream only. Schema-aware (Preview):
undocumented. Either way, Microsoft advises against Lakehouse for CDC.
```

##### Wrong

```text
Order an update pair by __dbz_timestamp
```

##### Correct

```text
Drop Pre_Update; tie-break with a source-table column; dedupe for at-least-once delivery.
```

#### Related

- *Eventhouse Basics*
- *Activator* (Part 8: Activator)
- *Shortcuts*

---

## Activator

*Verified 2026-12-03 · confidence 0.75 · originally `01-logging-monitoring/concepts/activator.md`*

### Activator

> **Purpose**: What Fabric Activator is, which sources can trigger it, and what OneLake events can and cannot do
> **Confidence**: 0.75 overall (Activator facts 0.90; shortcut exclusion 0.40, thin evidence)

#### Overview

Activator is a no-code event detection engine: it watches data sources and runs an action when a condition or pattern is met. Microsoft states it became Generally Available in November 2024. Legacy names persist: "Data Activator" (docs still live under `/data-activator/` paths) and **"Reflex"**, which still appears in tooling, source-control item names and APIs. Alerting-rule basics are in *Alerting Rules*; this file covers trigger-path decisions.

#### Trigger Sources

| Source | Notes |
|--------|-------|
| Eventstream | Fan-in from many upstream sources, including CDC (see *Eventstream CDC* (Part 8: Eventstream CDC and DeltaFlow)) |
| Fabric events | Workspace item events, Job events (for example `Microsoft.Fabric.JobEvents.ItemJobFailed`), OneLake events |
| Azure events | For example Blob Storage events |
| Power BI report, Real-Time dashboard | Poll-based; Power BI default once per hour |
| KQL queryset | Poll-based; default 5 minutes |
| Warehouse SQL query results | Preview |
| Business events, ontology | Business events publisher and ontology entities are Preview |

Creating alerts from a SQL analytics endpoint is not currently supported.

#### OneLake Events

Six event types, spanning **file and folder** granularity:

- `Microsoft.Fabric.OneLake.FileCreated`
- `Microsoft.Fabric.OneLake.FileDeleted`
- `Microsoft.Fabric.OneLake.FileRenamed`
- `Microsoft.Fabric.OneLake.FolderCreated`
- `Microsoft.Fabric.OneLake.FolderDeleted`
- `Microsoft.Fabric.OneLake.FolderRenamed`

(Published tables show a stray space after "Microsoft."; the real ids have none.) The payload is blob-shaped: `subject`, `eTag`, `contentLength`, `blobUrl`, `api`, `sequencer`. **No commit-grained, table-grained or transaction-grained OneLake event type exists** in any published list. How many events one Delta commit produces is not documented in Microsoft Learn as of 2026-12-03; do not assume one commit equals one event. Documented: "File uploads through the Fabric portal might generate storage events with `contentLength = 0`. Don't filter events by using `contentLength > 0`, as this condition might exclude valid events." OneLake-event-to-action latency has no published figure.

Constraints: source and consumer in the **same region**; `SubscribeOneLakeEvent` permission (the real-time-hub page spells it correctly; an Eventstream include publishes the typo `SusbcribeOneLakeEvent`); sources can be Lakehouse, Warehouse, KQL Database, SQL Database or Mirrored Database.

#### Shortcut Exclusion (low confidence)

Verbatim: "events for data in OneLake via shortcuts aren't yet available." Evidence is thin:

- It appears on **1 of 4** OneLake-events pages: the set-alerts page (`ms.date` 2025-12-14), one of the two oldest. The explore-events page is marginally older (2025-12-11) and omits the sentence.
- It sits inside a wizard step, not a limitations section.
- It is worded "aren't *yet*", a forward-looking gap.
- The two most recently **authored** pages (`ms.date` 2026-04-02: create-streams and the Eventstream OneLake source) omit it, as does the shortcuts page's own limitations list.

Treat it as a real but possibly stale caveat; validate empirically before designing around it.

**Do NOT conclude that shortcut-backed data cannot drive Activator.** The **Mirrored Database Change Feed connector (Preview)** streams change data feed output from a mirrored database into Eventstream, then "to destinations such as Eventhouse or set up Activator alerts" -- documented only on the mirroring CDF page (`ai-usage: ai-assisted`), not on the connector page -- with no shortcut and no OneLake event. See *Shortcuts*. The change data feed capability is paid and its GA status is not stated in Microsoft Learn as of 2026-12-03.

#### Actions and Limits

> **Unaudited block.** The figures and status claims in this section were not reached by the independent fact-check pass of 2026-12-04 (it ran out of budget here). Nothing in them looked anomalous, but treat every number below as unverified until re-checked against Learn.

- Actions: Dataflow, Pipeline, Spark job, Notebook, Function, Copy job, Publish business event (Preview), email, Teams, Power Automate custom action. No native webhook; route through Eventstream. Fabric-item actions are GA (September 2026 listing).
- Parameter passing to Fabric items is Preview; Copy job accepts no parameters.
- Actions are fire-and-forget: Activator does not wait for completion.
- Limits: 500 rules per Activator item; 10,000 events/sec/rule (above that "Activator stops your rule"); 50 Fabric-item activations per user per minute.
- Latency: "can be up to 10 minutes" in some cases; default late-arrival tolerance 2 minutes.
- Source control: items break Git and deployment pipelines when they use a Blob Storage source, a Power BI source or a UDF action. A Lakehouse OneLake-events source is not on that list.
- Doc defect: the limitations page says Teams channels are unsupported while the actions page documents Channel post. Treat channel posting as unreliable.

#### Decision Table

| Writer / need | Trigger path |
|---------------|--------------|
| File lands in a OneLake folder | OneLake `FileCreated` events, filter on `subject` |
| Writer is a Fabric notebook or pipeline | Job events (coarser, avoids file-cardinality issue) |
| Mirrored-database row changes | Mirrored Database Change Feed via Eventstream (Preview) |
| Database CDC | Eventstream CDC, then derived stream to Activator |
| Delta table commit as the unit | No native event; use a schedule |
| Event-driven refresh of materialized lake views | Preview feature built on OneLake or Job events |

#### Common Mistakes

##### Wrong

```text
Subscribe to a table-updated event for a Delta table (no such type exists)
```

##### Correct

```text
Use file/folder events with narrow subject filters and an idempotent action,
or Job events, or a schedule.
```

##### Wrong

```text
"Shortcut data cannot ever trigger Activator."
```

##### Correct

```text
OneLake events on shortcuts: "aren't yet available" (thin, low-confidence note).
Other paths (Mirrored Database Change Feed via Eventstream, Preview) do not use them.
```

#### Related

- *Alerting Rules*
- *Eventhouse Basics*
- *Eventstream CDC* (Part 8: Eventstream CDC and DeltaFlow)
- *Shortcuts*

---

## Materialized Lake Views

*Verified 2026-12-03 · confidence 0.85 · originally `02-data-engineering/concepts/materialized-lake-views.md`*

### Materialized Lake Views

> **Purpose**: What a Fabric materialized lake view (MLV) is, how declarative refresh works, its documented limits, and when to choose it over a notebook or dbt
> **Confidence**: 0.85 (all limits from Microsoft Learn, but both load-bearing MLV pages carry `ai-usage: ai-assisted`; GA label for the feature as a whole is not clearly stated, see Status; MLV-vs-dbt guidance is authors' judgement)

#### Overview

An MLV is a Spark SQL `SELECT` that Fabric persists "as a Delta table in your lakehouse" and keeps fresh by itself. Once materialized it "acts like a standard lakehouse table in terms of storage, access patterns, and security". Fabric derives the dependency graph (lineage) from the definitions and refreshes upstream views before downstream ones, so you do not write orchestration.

#### Status (read before citing GA)

| Item | Position |
|------|----------|
| Learn What's-new | `September 2026 \| Materialized lake views (Generally Available)` |
| Community claim of a **March 2026** GA | **Unverified.** Both originating blog URLs return HTTP 403 and no Microsoft page showing a March row could be read. Do not cite a blog as authoritative |
| Preview banner on core docs | None on the overview page |
| Current status label on the overview page | Not clearly stated; the only dated GA marker is the What's-new row |
| Still **Preview** (named by Learn) | PySpark authoring, `REFRESH_HINT`, event-triggered refresh, Refresh Materialized Lake View activity in Data Factory pipelines |

#### What It Is (and Is Not)

| Compared with | Difference |
|---------------|-----------|
| Plain view | An MLV's result is persisted (materialized) as Delta and refreshed on a schedule or on demand. The plain-view side is the general SQL meaning, not restated in the verified notes |
| Delta table you write | No `INSERT`/`UPDATE`/`DELETE` against an MLV; "data is populated only by the `SELECT` query in the definition". No time-travel in the defining query |
| Notebook-built table | Refresh order, retries and constraint checks are managed by Fabric. Learn: "don't orchestrate their refresh from a notebook" |

#### Where MLVs Live

- **Lakehouse only**, with **lakehouse schemas enabled** (prerequisite); Contributor or higher on the workspace.
- Authoring is **Spark SQL** (quickstart: New > New notebook > Create with Spark SQL) or PySpark (Preview). It is not a Warehouse or T-SQL surface.
- Identifier can be `workspace.lakehouse.schema.name`; names are lowercased; all-uppercase schema names are unsupported.
- **Warehouse source:** "you must create a table shortcut in your lakehouse" first.
- Lineage treats **all shortcuts as source entities**: it will not trace through a shortcut into the source item.
- Whether T-SQL reads of an MLV through the SQL analytics endpoint behave like any lakehouse table is not established in the verified notes.

```sql
CREATE SCHEMA IF NOT EXISTS silver;

CREATE MATERIALIZED LAKE VIEW IF NOT EXISTS silver.cleaned_order_data
(
    CONSTRAINT positive_qty CHECK (quantity > 0) ON MISMATCH DROP
)
AS
SELECT o.order_id, o.order_date, o.product_id, p.product_name,
       o.quantity, o.quantity * p.price AS revenue
FROM bronze.orders o
JOIN bronze.products p ON o.product_id = p.product_id;
```

Grammar also allows `OR REPLACE` (`CREATE OR REPLACE` is the documented way to update a view), `PARTITIONED BY`, `COMMENT`, `TBLPROPERTIES`, a `REFRESH_HINT` block, and `USING OneLake_Files` file ingestion with `OPTIONS`/`schema_mode`/`refresh_mode`. Related statements: `SHOW MATERIALIZED LAKE VIEWS <IN|FROM> <schema>`, `SHOW CREATE`, `ALTER ... RENAME TO`, `DROP`, `REFRESH MATERIALIZED LAKE VIEW <name> FULL`.

#### Dependency-Ordered Refresh and Lineage

- A scheduled run "refreshes views in dependency order, so downstream views always read fresh data from their upstream views". Independent branches run in parallel.
- **Standard lineage:** current lakehouse plus one level of cross-lakehouse parents. **Extended lineage:** full recursive chain across lakehouses, including other workspaces.
- Extended lineage needs read access upstream; an inaccessible dependency shows as a **faulted node** and "the lineage refresh won't run".
- "Since when" cross-workspace lineage exists: not documented in Microsoft Learn as of 2026-12-03.

| Trigger | Status |
|---------|--------|
| Time-based schedule (minute to monthly) | GA; **5-minute minimum effective interval** |
| On demand (UI, three ad-hoc lineage modes) | Documented |
| REST job type `RefreshMaterializedLakeViews` on the Lakehouse | Documented |
| Event-triggered (OneLake or Notebook/Pipeline job events) | **Preview**; depends on auto-created "FMLV Refresh" Notebook and Activator items; no private link |
| Data Factory refresh activity | **Preview**; refreshes all MLVs in the lakehouse, no per-MLV selection |

Run rules: a run fails after **24 hours**; a refresh that starts while another is in progress is **skipped**; failure e-mail is available **only for time-based schedules**.

#### Refresh Strategy and Limits

Per run Fabric picks no refresh, incremental, or full.

| Rule | Detail |
|------|--------|
| CDF required for incremental | `delta.enableChangeDataFeed=true` on **all** source tables; otherwise only no-refresh or full |
| Updates/deletes in sources | Incremental only with a row-identity `REFRESH_HINT` (Preview); else full |
| Always full | PySpark-defined MLVs; non-Delta source tables |
| Incremental SQL subset | Deterministic expressions only; **no `DISTINCT`, no window functions**, no `rand()`/`uuid()`/`current_timestamp()` |
| Joins | Outer/semi/anti joins stay incremental only while the opposite-side table is unchanged |
| Unsupported construct | Does not block creation; it forces full refresh |

Hard limits: no DML, no time travel, **no UDFs**, no temporary views as sources, session-level `spark.conf.set` not applied on scheduled refresh (set at lakehouse or workspace level), file ingestion CSV/Parquet only with no spaces in paths. Do not alter the `_mlv_system` schema.

**Constraints:** `CONSTRAINT <n> CHECK (<expr>) ON MISMATCH DROP | FAIL`; `DROP` silently removes the row, `FAIL` stops the refresh; **default is `FAIL`**. Only deterministic built-in functions are allowed in constraints.

#### MLV vs Notebook vs dbt

| Reach for | When |
|-----------|------|
| **MLV** | Microsoft's fit list: medallion bronze-silver-gold defined in SQL, frequent aggregations, complex joins, uniform quality rules, reporting datasets |
| **Spark notebook** | Microsoft: non-SQL logic (ML inference, API calls, complex Python), one-off queries. Also anything needing UDFs or DML |
| **Real-Time Intelligence** | Microsoft: not MLVs for sub-second streaming |
| **dbt model** | **No Microsoft page compares MLV to dbt** (not documented in Microsoft Learn as of 2026-12-03). Authors' judgement: choose dbt for Warehouse targets, tests, or multi-engine projects; MLV buys declarative lineage ordering and built-in constraints at the cost of the limits above |

dbt job in Fabric Data Factory is listed GA (September 2026) in What's new.

#### Common Mistakes

##### Wrong

```text
Scheduling a notebook to refresh each MLV in turn, or assuming incremental refresh
without enabling change data feed on every source table.
```

##### Correct

```text
Rely on lineage plus one schedule; set delta.enableChangeDataFeed=true on sources;
expect full refresh for DISTINCT, window functions, PySpark definitions, non-Delta sources.
```

Also wrong: citing a March 2026 GA date from a blog; pointing an MLV directly at a Warehouse table (create a shortcut first).

#### Related

- *Lakehouse*
- *Shortcuts*
- *Spark Notebooks*
- *dbt on Fabric* (Part 8: dbt on Fabric)
- *Medallion on Fabric*
- *Lakehouse vs Warehouse*

---

## dbt on Fabric

*Verified 2026-12-03 · confidence 0.85 · originally `02-data-engineering/patterns/dbt-on-fabric.md`*

### dbt on Fabric

> **Purpose**: Choosing and configuring dbt adapters for Fabric Warehouse and Lakehouse, running dbt natively or externally, and guarding integrity the Warehouse does not enforce
> **Confidence**: 0.85 (adapter source, PyPI and Learn dbt Job pages are authoritative; `dbt-fabricspark` profile keys, several Warehouse limits and the dbt-core-layer "one adapter per run" rest on dbt Labs docs or inference and are labelled)

#### Overview

Fabric has two dbt adapters, one per engine, and a native **dbt Job** item in Data Factory (stated GA on Learn; dbt Fusion 2.0.0 inside it is Preview, Warehouse and Snowflake only). Three traps dominate: Learn's `profiles.yml` example is stale, the dbt Job's project-location rules depend on the Git provider, and Warehouse keys are not enforced.

#### When to Use

| Situation | Choice |
|-----------|--------|
| T-SQL transformations into a Warehouse | `dbt-fabric` |
| Spark transformations into a Lakehouse | `dbt-fabricspark` |
| Declarative SQL-only lakehouse chain, no dbt tests | consider *MLVs* (Part 8: Materialized Lake Views) (authors' judgement; no Microsoft comparison exists) |
| Scheduled run inside Fabric, no CI runner | native dbt Job |
| Fusion, custom runtime, or full control of versions | external runner (CI, Airflow Job) |

Engine trade-offs: *Lakehouse vs Warehouse*.

#### Implementation

##### Adapter split

| | `dbt-fabric` | `dbt-fabricspark` |
|---|---|---|
| Target | Warehouse (T-SQL) | Lakehouse (Spark, via Livy API) |
| Profile `type` | `fabric` | `fabricspark` |
| Latest on PyPI (2026-12-03) | 1.12.0 (needs dbt-core >= 1.12) | 1.13.14 (dbt-core >= 1.8.0) |
| In dbt Job runtime V1.0 | 1.10.0 (dbt-core 1.11, Python 3.12) | 1.12.2 |
| Unsupported | read-only SQL analytics endpoint | Warehouse |

The Job runtime **lags PyPI**; a project that works locally on 1.12.0 may meet the older adapter in the native job.

##### One adapter per run

Documented at the dbt-core layer: a profile "consists of _targets_"; the selected `target` "must be one of the targets you define in your profile" and "specifies the type of warehouse you are connecting to" -- one profile, one target, one `type`. The native dbt Job matches: "The **Change adapter** control in **Adapter settings** lets you change the adapter and connection used by the dbt Job" (singular, one control per job item). Consequence for a project that spans Lakehouse and Warehouse: use **two dbt projects (or two profiles and two invocations)**, and two job items. A Warehouse model may still read Lakehouse data via shortcuts or three-part names; reading across targets is not one run writing to both.

##### Working `profiles.yml` (dbt-fabric 1.12.x, Warehouse)

**Learn's own example is stale and will fail.** `/fabric/data-warehouse/tutorial-setup-dbt` (`ms.date` 2024-09-04) tells you to install ODBC Driver 18, set `driver: ODBC Driver 18 for SQL Server`, and put the **SQL analytics endpoint** in `host`. The dbt-fabric **1.10+ series** uses the **bundled `mssql-python` driver**: there is **no ODBC install and no `driver:` key** (no `driver` or `port` field in the credentials class). The SQL analytics endpoint is **read-only**, so it is unsupported for dbt -- dbt Labs: "SQL analytics endpoints are read-only and so are not appropriate for Transformation workloads, use a Warehouse instead." This is a documented limitation, **not an adapter-side guard**: v1.12.0 contains no analytics-endpoint check and fails at write time, not at connect time. `host` must be the **Warehouse** connection-string host. (docs.getdbt.com's Fabric page is equally stale -- it still documents `driver`, `port: 1433` and ODBC Driver 18.)

```yaml
my_project:
  target: dev
  outputs:
    dev:
      type: fabric
      authentication: CLI            # default is ActiveDirectoryDefault; CLI per Learn and dbt Labs
      host: <warehouse-connection-string-host>   # Warehouse endpoint, NOT the analytics endpoint
      database: <warehouse-name>
      schema: dbo
      threads: 4
    prod:
      type: fabric
      authentication: ServicePrincipal           # -> ActiveDirectoryServicePrincipal
      tenant_id: "{{ env_var('AZURE_TENANT_ID') }}"
      client_id: "{{ env_var('AZURE_CLIENT_ID') }}"
      client_secret: "{{ env_var('AZURE_CLIENT_SECRET') }}"
      workspace_id: "<workspace-guid>"           # alternative to host
      database: <warehouse-name>
      schema: dbo
      threads: 4
      query_timeout: 30
```

- Required: `database`, `schema`. "Either `host` or `workspace_id` must be provided"; with `workspace_id` the adapter calls the Fabric API for the connection string. `server` is an alias for `host`.
- Adapter-source auth modes dbt Labs does not document: `token_credential` (needs `credential_class`) and `workload_identity`. Managed Identity "is not supported at this time" (dbt Labs).
- The identity must be a Fabric **workspace admin** for database-level work (dbt Labs).

##### `dbt-fabricspark` profile (community tier)

Keys come from docs.getdbt.com only. **Re-verify against `microsoft/dbt-fabricspark` source before copying.** Within Livy submission, only `session-jobs` mode is supported; the adapter also offers `method: session` (in-process PySpark) and `livy_mode: local`.

```yaml
my_project:
  target: dev
  outputs:
    dev:
      type: fabricspark
      method: livy
      endpoint: https://api.fabric.microsoft.com/v1
      workspaceid: <WORKSPACE_ID>
      lakehouseid: <LAKEHOUSE_ID>
      lakehouse: <LAKEHOUSE_NAME>
      schema: <SCHEMA_NAME>
      threads: 1
      authentication: CLI            # CLI | SPN | fabric_notebook | token_credential
```

##### Native dbt Job: where `dbt_project.yml` must live

The rule is **path-specific**. Do not state "must be at repo root" without "for GitHub".

| Path | `dbt_project.yml` location | Auth | Source `ms.date` |
|------|---------------------------|------|------------------|
| **GitHub-connected run** | **Repository root.** "Fabric doesn't currently support dbt projects located in a subdirectory"; no subdirectory setting documented | **Classic PAT only** | 04/20/2026 (run page), 08/19/2026 (overview) |
| **Azure DevOps** | **Any folder.** "Point the dbt Job to the folder that holds `dbt_project.yml`. One repository can hold several dbt projects." Set via **Folder path** (blank = repo root) | Entra ID / service principal | 11/16/2026 |

So a monorepo with a nested dbt project **can** use the native job, via Azure DevOps. On the ADO path you cannot edit project files inside Fabric.

**5,000-file limit.** "You can't currently import dbt projects with more than 5,000 files." It is an **import** limit. Its documented escape hatch is the **GitHub-connected run path** ("or split it into smaller projects"). It and the root-folder rule belong to **mutually exclusive paths and never co-apply**; neither ADO page mentions a file limit.

Other dbt Job notes: no build caching; `dbt docs generate` writes artifacts to OneLake but Fabric does not render them; triggers are schedule, manual, or the dbt job activity in a pipeline; Warehouse auth is Microsoft Entra (OAuth); workspace Contributor or higher plus read/write on the target. `fabric-cicd` deploys it as `DataBuildToolJob` (since v1.1.0); no Terraform provider resource for it exists at v1.15.1.

##### Warehouse keys are `NOT ENFORCED`: assert them with a test

Warehouse PRIMARY KEY and UNIQUE are `NONCLUSTERED NOT ENFORCED`; FOREIGN KEY is `NOT ENFORCED` and must reference the same database. Per the adapter README the Warehouse "does not enforce those keys during subsequent DML". **The engine will not reject an orphan row**, so referential integrity needs a test. Declared `NOT NULL` in an enforced model contract is the only constraint dbt Labs says is checked at build time.

```sql
-- tests/assert_no_orphan_fk.sql  (singular test: any returned row = failure)
select f.customer_key
from {{ ref('fct_orders') }} as f
left join {{ ref('dim_customer') }} as d
  on f.customer_key = d.customer_key
where f.customer_key is not null
  and d.customer_key is null
```

Use the same shape for uniqueness: `select key from {{ ref('m') }} group by key having count(*) > 1`. dbt's built-in `unique` and `relationships` generic tests compile to plain ANSI SQL valid on T-SQL, and dbt-fabric deliberately does not override them -- it overrides only `accepted_values`, for a documented T-SQL boolean-literal issue, and supplies the T-SQL `top (n)` wrapper via `fabric__get_test_sql`. Residual gap: no primary page asserts this in words, and dbt-fabric's generic-test CI class exercises only `not_null`. The singular tests above stay useful where you need custom failure semantics.

#### Configuration

| Setting | Guidance |
|---------|----------|
| `threads` | 4 (4 to 8) for 500+ models or concurrent runs; Fabric DDL holds catalog locks |
| `query_timeout` | 30 recommended in the same case (adapter default 86400 s) |
| `flags: cache_selected_only: true` | In `dbt_project.yml` (or `--no-populate-cache`), same case |
| Incremental default | `merge` (since 1.9.7, dbt Labs); also `append`, `delete+insert`, `microbatch` |
| Materializations | `table` (default), `view`, `table_clone` |
| Seeds | 400-row batches (dbt Labs) |

#### Known Limits (Warehouse)

- **Ephemeral models unsupported** (no nested CTEs); `indexes` config ignored; `check` constraints unsupported (all dbt Labs).
- Grants with auto Entra provisioning unsupported (dbt Labs).
- `dbt snapshot` **is** supported on the Warehouse adapter: dbt-fabric ships a full snapshot materialization (`macros/materializations/snapshots/`) and dbt Labs documents one caveat -- "Columns in source tables can not have any constraints. If, for example, any column has a `NOT NULL` constraint, an error will be thrown." Not to be confused with Fabric's own "Warehouse snapshots" (point-in-time copies), a different feature.
- Packages are partial: `dbt_utils` 1.4.1 has Fabric overrides per Microsoft's README (dbt Labs says "not supported"; Microsoft wins); regex-based package tests are not covered; `dbt_artifacts` needs a patch.
- Seven Learn pages used here carry `ai-usage: ai-assisted` (`dbt-job-overview`, `dbt-run-github`, `dbt-run-azure-devops`, `dbt-job-sample-tutorial`, `dbt-v2-public-preview`, `common-dbt-job-patterns`, `whats-new`); weigh their claims accordingly.

#### Common Mistakes

##### Wrong

```yaml
### copied from Learn's tutorial
driver: ODBC Driver 18 for SQL Server
host: <your SQL analytics endpoint>
```

##### Correct

```yaml
### dbt-fabric 1.12.x: no driver key; Warehouse host or workspace_id
host: <warehouse-connection-string-host>
```

Also wrong: one project mixing `fabric` and `fabricspark` outputs in a single run; asserting "the dbt Job needs the repo root" for Azure DevOps; stacking the 5,000-file limit on the root-folder rule; trusting declared FKs to block orphans.

#### See Also

- *Materialized Lake Views* (Part 8: Materialized Lake Views)
- *Lakehouse vs Warehouse*
- *Medallion on Fabric*
- *Warehouse Basics*
- *Incremental Load*

---

## The `fabric-cicd` library

*Verified 2026-12-03 · confidence 0.90 · originally `07-cicd-automation/patterns/fabric-cicd-library.md`*

### fabric-cicd Python Library

> **Purpose**: Deploy Fabric items from a Git-exported directory to a target workspace with `fabric-cicd`, including `parameter.yml`, the `find_replace` exclusion checklist, shell-only deployment rules, and Git-integration limits
> **Confidence**: 0.90 (first-party repo docs; no formal GA declaration exists, see Status)

#### Overview

`fabric-cicd` is a Microsoft-owned, MIT-licensed Python library that wraps the Fabric REST APIs for code-first deployment. It reads a local repository directory of Git-exported items and creates or updates them in a target workspace. All facts below were checked at **fabric-cicd 1.5.0** (PyPI upload 2026-12-02); this surface moves fast, so re-check against the release you pin.

Governing rules from the docs home page:

- Every deployment is a **full deployment**; commit diffs are not considered.
- Only item types that support source control and public create/update APIs are supported.
- Deployment targets the tenant of the identity running the code.
- `token_credential` is a **required** keyword argument; the implicit Default Credential fallback and implicit Fabric-notebook auth "are no longer supported". (Passing a `DefaultAzureCredential()` instance explicitly is still seen in a Learn tutorial; prefer `AzureCliCredential` or `ClientSecretCredential`.)
- Python: trust PyPI and the docs site (3.9 to 3.14). Several Learn pages quote older, conflicting ranges.
- Fabric deployment plans are not supported by fabric-cicd.

##### Status

Not documented as of 2026-12-03: any GA or preview label for the library, and any support policy or SLA. PyPI publishes no `Development Status` classifier. Defensible framing only: Microsoft-owned, post-1.0 (v1.0.0 on 2026-04-20; the earliest changelog entry is "Initial public preview release"), described by a Learn tutorial as "official".

#### When to Use

| Situation | Use fabric-cicd? |
|-----------|------------------|
| Promote notebooks, pipelines, models, reports across workspaces from a pipeline (GitHub Actions, Azure DevOps) | Yes. Target workspace needs no Git connection |
| Need per-environment substitution of IDs and connection strings | Yes, via `parameter.yml` (with limits below) |
| Create workspaces, capacities, connections, tenant settings, RBAC | No. Not Fabric items; see *Terraform Fabric Provider* (Part 8: The Fabric Terraform provider) |
| Portal-driven promotion with approval gates | Use *Deployment Pipelines* instead |

#### Supported Item Types

34 types at 1.5.0, verbatim from the docs home page: ApacheAirflowJob, CopyJob, CosmosDBDatabase, DataAgent, DataBuildToolJob (added v1.1.0), DataPipeline, Dataflow, Environment, Eventhouse, Eventstream, GraphModel, GraphQLApi, KQLDashboard, KQLDatabase, KQLQueryset, Lakehouse, Map, MirroredAzureDatabricksCatalog, MirroredDatabase, MLExperiment, MountedDataFactory, Notebook, Ontology, OrgApp, OrgAppAudience, PaginatedReport, Reflex, Report, SemanticModel, SparkJobDefinition, SQLDatabase, UserDataFunction, VariableLibrary, Warehouse.

Notes: Activator ships under the legacy name `Reflex` in this list (the docs headings say "Activator"). `KQLDatabase` and `OrgAppAudience` live in a `.children` folder under their parent. No authoritative page lists *unsupported* types; anything absent from the list (for example Datamart, classic Dashboard, SQL analytics endpoint, MLModel) is unsupported by inference only.

#### Implementation

```python
from azure.identity import AzureCliCredential
from fabric_cicd import FabricWorkspace, publish_all_items, unpublish_all_orphan_items

target = FabricWorkspace(              # all arguments are keyword-only
    workspace_id="<target-workspace-guid>",   # or workspace_name=
    environment="PROD",                # must match a key in parameter.yml
    repository_directory="./workspace",
    item_type_in_scope=["Notebook", "DataPipeline", "Lakehouse"],
    token_credential=AzureCliCredential(),
)
publish_all_items(target)
unpublish_all_orphan_items(target)     # DELETES in-scope-type items absent from the repo
```

`unpublish_all_orphan_items` only touches types in `item_type_in_scope`; Learn warns not to call it after a narrowed selective deploy. Unpublish is opt-in per type for Lakehouse, Warehouse, SQLDatabase, Eventhouse, CosmosDBDatabase and GraphModel via `enable_<type>_unpublish` flags. `repository_directory` holds item folders named `<item-name>.<item-type>` plus `parameter.yml` (the only non-committed file allowed).

#### Configuration: parameter.yml

Documented top-level keys are `extend`, `find_replace`, `key_value_replace`, `spark_pool`, `semantic_model_binding`; all optional. (The validator also accepts a sixth, deprecated and undocumented `gateway_binding`, which emits a deprecation warning.) The `environment` passed to `FabricWorkspace` selects the key inside each `replace_value` map.

```yaml
find_replace:
  - find_value: "<dev-lakehouse-guid>"
    replace_value:
      PPE: "<ppe-lakehouse-guid>"
      PROD: "$items.Lakehouse.my_lakehouse.$id"   # resolved in the target workspace
    item_type: "Notebook"                          # optional filters, case-sensitive
    item_name: "my_notebook"
  - find_value: "<dev-workspace-guid>"
    replace_value:
      PROD: "$workspace.$id"

key_value_replace:             # JSONPath verbatim from the docs' DataPipeline case
  - find_key: $.properties.activities[?(@.name=="Copy Data")].typeProperties.source.datasetSettings.externalReferences.connection
    replace_value:
      PROD: "<prod-connection-guid>"
    item_type: "DataPipeline"
    item_name: "Example Pipeline"
```

- `find_replace`: `find_value` and `replace_value` required; `is_regex`, `ignore_case` (find_replace only), and filters `item_type`, `item_name`, `file_path` optional. `find_value` supports `$workspace.*` only and cannot combine with `is_regex: "true"`.
- `key_value_replace`: `find_key` is a JSONPath with no variables; `replace_value` allows variables. All 11 documented `find_key` values use filter expressions (`[?(@.name=="...")]`); no documented example uses an array index.
- Variables: `$workspace.$id`, `$workspace.$name`, `$items.<Type>.<Name>.$id`, plus `$sqlendpoint`, `$sqlendpointid`, `$queryserviceuri`; `$sqlendpointfqdn` is new in 1.5.0. Item types and names are case-sensitive.
- `$ENV:NAME` substitution requires the `enable_environment_variable_replacement` feature flag; an unset variable leaves the token unchanged.
- `.platform` files are intentionally excluded from parameterization.
- `semantic_model_binding` binds **one** connection per model; failures only log unless `enable_strict_semantic_model_binding` is set.

##### find_replace exclusion checklist (9 item types at 1.5.0)

`find_replace` is **not applied** to these item types. Use this as a checklist; an incomplete list ships a broken deployment.

- [ ] Activator (`Reflex` in source control)
- [ ] Cosmos DB Database
- [ ] Environment
- [ ] Eventhouse
- [ ] KQL Database
- [ ] ML Experiment
- [ ] Mounted Data Factory
- [ ] SQL Database
- [ ] Warehouse

Qualifiers: this is **`find_replace`-specific**, not a property of every parameter type (`key_value_replace`, `spark_pool` and `semantic_model_binding` are documented separately). The list is documented at `/reference/item_types/` on the docs site; the parameterization page carries **no** item-type exclusions. Deployment Plan joins this list in the next release (same note on the `main` docs branch, `DeploymentPlan` in `main`'s `ItemType` enum) but is absent from 1.5.0 and from the 34-type list above. Lakehouse is not on the list but is conditional: `find_replace` applies to definition files only when definition publishing is enabled, not during shell-only publishing.

**Route for excluded types: Variable Library.** Learn recommends Variable Library over `find_replace` for environment-specific values where possible. `VariableLibrary` is itself a supported type and holds per-environment value sets. This is the route to use for the excluded types. How each excluded type consumes Variable Library values is not documented in the research notes as of 2026-12-03.

#### Shell-Only Deployment (qualified)

"No DDL" is **false as a blanket statement**. Rule: by default an item deploys as a **shell** (metadata only). Two exceptions run in opposite directions.

| Item | Behaviour |
|------|-----------|
| Lakehouse | Shell-only **by default**. `enable_lakehouse_definition_publish` adds metadata and ALM settings. Even enabled, tables and stored data are **never** deployed. Shortcuts need `enable_shortcut_publish` |
| Warehouse | Shell-only **by default**. **Exception:** `enable_warehouse_definition_publish` deploys "the schema, shared queries, and any pre/post-deployment scripts from Git-exported SQL projects". Stays shell-only with a non-null creation payload or no `.sqlproj` |
| SQL Database | **Unconditionally** shell-only: "Only the item shell is deployed. The SQL database schema (DDL) must be deployed separately using a DACPAC or other tools such as dbt." (dbt-fabric 1.12.0 was current when checked) |
| KQL Database | Table data is not source controlled and may be empty after deployment |
| ML Experiment | Shell only, no definition |

Also not deployed: Notebook and Environment **Resources**. Connections are not source-controlled for DataPipeline, CopyJob, Dataflow, Airflow, MirroredDatabase, PaginatedReport and GraphQLApi, so the connection must pre-exist and its ID be substituted through parameterization. Mirrored Azure SQL databases need manual SAMI grants after deploy.

#### Git Integration Limits

- **A service principal cannot automate workspace Git integration against GitHub; Azure DevOps only** (per Learn's end-to-end tutorial). Consequence for an SPN-driven pipeline: either accept a one-time manual portal Git link for a GitHub repo, use Azure DevOps for the workspace link, or skip workspace Git integration. fabric-cicd itself needs no workspace Git link (it reads a local directory), so SPN deployments from GitHub Actions work; only the link is blocked.
- **5,000-file import limit:** this is an *import* limit on the native Fabric dbt Job (`DataBuildToolJob`), not a fabric-cicd limit. Documented escape hatch: connect the project from GitHub to the dbt job for execution (or split the project). The file ceiling (import path) and the repo-root rule (GitHub-connected path) apply to mutually exclusive paths and do not co-apply. See *Git Integration*.

#### Authentication and Permissions

fabric-cicd docs state no required Fabric or Entra permissions. Per Learn: SPN is **Member or Admin** on each target workspace, and a Fabric admin enables "Service principals can use Fabric APIs". `Permission denied` from the Fabric API usually means the SPN lacks workspace access. Pipeline SPN also needs access to any connections the deployed items use.

#### Common Mistakes

##### Wrong

```python
FabricWorkspace("<guid>", "PROD", "./workspace")   # positional args: rejected
```

##### Correct

```python
FabricWorkspace(workspace_id="<guid>", environment="PROD",
                repository_directory="./workspace", token_credential=cred)
```

| Mistake | Fix |
|---------|-----|
| Relying on `find_replace` for Warehouse, Eventhouse or any of the ten | Use a Variable Library |
| Assuming "Lakehouse/Warehouse deploy their DDL" or "nothing deploys DDL" | Apply the table above; Warehouse needs the flag **and** a `.sqlproj` |
| Expecting incremental deploys | Every run is a full deploy |
| Using `parameter_file_path=` from a Learn sample | Not in the published signature (falls into `**kwargs`) |
| Omitting `token_credential` | Required; no implicit fallback |
| Running orphan cleanup after a narrowed deploy | Deletes in-scope items missing from the repo |

#### See Also

- *Terraform Fabric Provider* (Part 8: The Fabric Terraform provider)
- *Deployment Pipelines*
- *Azure DevOps Pipeline*
- *Git Integration*
- *Environment Promotion*

---

## The Fabric Terraform provider

*Verified 2026-12-03 · confidence 0.90 · originally `07-cicd-automation/patterns/terraform-fabric-provider.md`*

### Terraform Fabric Provider

> **Purpose**: Provision the stable Fabric platform (capacity, workspaces, RBAC, Git wiring) with Terraform, and divide responsibility with `fabric-cicd`
> **Confidence**: 0.90 (first-party registry and repo docs; support posture and `azurerm` resource verified, HCL composition is synthesised and not applied end to end)

#### Overview

Versions checked on 2026-12-03: **`microsoft/fabric` 1.15.1** (published 2026-11-11; 71 resources, 136 data sources) and **`hashicorp/azurerm` 5.16.0**. Learn's tutorial still pins `microsoft/fabric` 1.12.0, so Learn samples lag the registry. Terraform required version: `>= 1.8, < 2.0` (1.11+ preferred per the provider docs).

##### Capacity provisioning is cross-provider (key takeaway)

- `microsoft/fabric` 1.15.1 has **zero capacity resources**. `fabric_capacity` and `fabric_capacities` exist as **data sources only**.
- `hashicorp/azurerm` 5.16.0 has resource **`azurerm_fabric_capacity`** ("Manages a Fabric Capacity").
- So zero-portal-step provisioning **is** achievable: **azurerm creates the capacity, `data.fabric_capacity` consumes it.** A config using only the Fabric provider cannot create one.
- Trial capacity is explicitly unsupported by the Fabric provider; only self-provisioned Azure Fabric capacity works.
- Misquote warning: Learn's text is *"manages workspaces, capacities, connections, Git links, and RBAC through the Fabric REST APIs"*. The standalone phrase "manages capacities" is not verbatim anywhere, and the Fabric provider does not create capacities (Learn's own HCL only reads one via a data source).

##### Support posture

- README: the provider is "an open-source project that is **NOT covered by the Microsoft Fabric or Microsoft support policies**"; maintainers "will respond to the best of their abilities". Pull requests are not accepted at this time; use GitHub Issues.
- Registry tier is **partner** (namespace `microsoft`), not official.
- There is **no provider-wide GA label**. Maturity is per resource: 15 resources at 1.15.1 still need `preview = true` at provider level (Terraform emits a warning when used). A Fabric blog post claims GA, but a blog cannot anchor the claim (secondary source).
- Learn presents the provider as the recommended control-plane tool; that is a recommendation, not a support commitment.
- "Not all Fabric resources support Service Principals yet" (provider docs); no required Fabric/Entra roles are documented in the provider docs.

#### When to Use

| Use Terraform for | Why |
|-------------------|-----|
| Capacity (via azurerm), workspaces and settings, domains, connections, tenant settings, RBAC, Git wiring | Stable, provisioned once, benefits from `terraform plan` drift detection |
| Not: notebooks, pipelines, models, reports, Variable Library values | Volatile; flows through Git and *fabric-cicd* (Part 8: The fabric-cicd library) |

#### Implementation

Generic composition: azurerm creates the capacity, the Fabric provider looks it up and attaches workspaces.

```hcl
terraform {
  required_version = ">= 1.8, < 2.0"
  required_providers {
    azurerm = { source = "hashicorp/azurerm", version = "5.16.0" }
    fabric  = { source = "microsoft/fabric",  version = "1.15.1" }
  }
}

provider "azurerm" {
  features {}
}
provider "fabric" {}   # auth via env (FABRIC_TENANT_ID / FABRIC_CLIENT_ID / FABRIC_CLIENT_SECRET) or Azure CLI

### Plane 1a: capacity, created in Azure.
resource "azurerm_fabric_capacity" "main" {
  name                = "examplecapacity"
  resource_group_name = var.resource_group
  location            = var.location
  administration_members = [var.admin_upn]
  sku {
    name = "F8"
    tier = "Fabric"
  }
}

### Plane 1b: consumed by the Fabric provider (data source, lookup by display name).
data "fabric_capacity" "main" {
  display_name = azurerm_fabric_capacity.main.name
  depends_on   = [azurerm_fabric_capacity.main]
}

resource "fabric_workspace" "dev" {
  display_name = "example-dev"
  capacity_id  = data.fabric_capacity.main.id
}

resource "fabric_workspace_role_assignment" "dev_admin" {
  workspace_id = fabric_workspace.dev.id
  principal    = { id = var.spn_object_id, type = "ServicePrincipal" }
  role         = "Admin"
}

output "dev_workspace_id" { value = fabric_workspace.dev.id }   # feeds fabric-cicd
```

All argument names above are verbatim from the registry docs (`azurerm_fabric_capacity`, `fabric_workspace`, `fabric_workspace_role_assignment`, `data.fabric_capacity`); `display_name` is `fabric_workspace`'s only required argument and `capacity_id` is optional. Two things remain undocumented: that the azurerm capacity `name` always equals the Fabric `display_name` the data source matches on, and the lag between Azure creation and visibility in Fabric (the `depends_on` is a precaution, not a documented requirement). The data source errors on an inactive capacity unless you set `skip_capacity_state_validation`.

#### Two Planes, Two Tools

Microsoft's published recommended pattern (Learn end-to-end automation tutorial): *"provision the stable platform once with Terraform, then let volatile items flow continuously through Git and fabric-cicd."* Both tools are optional; Learn also lists portal deployment pipelines, Git integration and the bulk REST API as alternatives. See *Deployment Pipelines*.

| Artifact | Owner | Reason |
|----------|-------|--------|
| Capacity | Terraform (azurerm resource, Fabric data source) | Azure resource, rarely changes |
| Workspaces, settings, role assignments, domains, tenant settings | Terraform | Stable, drift-detectable |
| Connections (`fabric_connection`) | Terraform | Not source-controlled in many item types; ID is then substituted into items by fabric-cicd `parameter.yml` |
| Workspace Git link (`fabric_workspace_git`) | Terraform, one-time bootstrap | See traps below |
| Notebooks, lakehouses and warehouses (shells), semantic models, reports, pipelines, dataflows | Git + fabric-cicd | Change every sprint |
| Variable Library values | Git + fabric-cicd | Per-environment value sets activated at deploy |
| dbt job item | fabric-cicd (`DataBuildToolJob`) | No Terraform resource exists in 1.15.1 |

**Why mixing causes drift.** **35** of the 71 resources at 1.15.1 accept a `definition` (including `fabric_notebook`, `fabric_data_pipeline`, `fabric_eventstream`, `fabric_lakehouse`, `fabric_semantic_model`, `fabric_variable_library`), so Terraform *can* manage item content, and fabric-cicd does a full publish on every run. **Authors' inference, not documented:** if both write the same item each overwrites the other, and `terraform plan` should then show recurring diffs against Git-driven changes. No Microsoft or provider page states this -- the provider repo never mentions fabric-cicd, and Learn frames `terraform plan` drift detection only against *portal* changes. Pick one writer per item; the split above gives Terraform the platform and fabric-cicd the content. fabric-cicd's `unpublish_all_orphan_items` also deletes in-scope items missing from the repo, so Terraform-managed items of a type in `item_type_in_scope` are at risk.

Handoff: Terraform outputs (for example workspace id or name) feed the fabric-cicd `--workspace_name`/`workspace_id` argument; one SPN can authenticate both, but Terraform reads `FABRIC_*` variables while fabric-cicd's `DefaultAzureCredential` reads `AZURE_*`.

#### Configuration

- **Auth keys** (provider block): `tenant_id`, `client_id`; methods `use_cli` (default), `use_dev_cli`, `use_msi`, OIDC (`use_oidc`, `azure_devops_service_connection_id`), client certificate, client secret. Environment variables documented: `FABRIC_ENDPOINT`, `FABRIC_ENVIRONMENT`, `FABRIC_DISABLE_TERRAFORM_PARTNER_ID`, `FABRIC_USE_WORKSPACE_PRIVATE_LINK_ENDPOINT`. Sovereign cloud `environment = "gcchigh"` since 1.15.0, which also removed the `ARM_ENVIRONMENT` fallback.
- **Preview opt-in:** `provider "fabric" { preview = true }` for the 15 preview resources (including `fabric_activator`; there is no `fabric_reflex`).
- **Permissions (Learn):** tenant setting "Service principals can use Fabric APIs" enabled for a group containing the SPN; SPN is capacity contributor or admin to create workspaces on it.
- **State:** use a shared remote backend; `fabric_connection` supports write-only `client_secret_wo` plus `client_secret_wo_version`, but still protect state as sensitive.

#### Resource Coverage at 1.15.1 (selected)

Resources: `fabric_workspace`, `fabric_lakehouse`, `fabric_warehouse`, `fabric_notebook`, `fabric_data_pipeline`, `fabric_eventstream`, `fabric_mirrored_database`, `fabric_deployment_pipeline` (+ `_role_assignment`), `fabric_workspace_role_assignment`, `fabric_workspace_git`, `fabric_connection`, `fabric_variable_library`.

Data sources only: capacity, `fabric_lakehouse_table(s)` (preview), datamarts, SQL endpoints, mirrored warehouses. Absent entirely: dbt job, GraphModel.

#### Common Mistakes

| Mistake | Fix |
|---------|-----|
| Expecting `fabric_capacity` to be a resource | Create with `azurerm_fabric_capacity`; read with the data source |
| Writing "the Fabric provider manages capacities" | Learn says "manages workspaces, capacities, ..."; the provider only reads capacity |
| Treating the provider as Microsoft-supported or GA | README disclaims support; partner tier; per-resource preview flag |
| Using `terraform import` on `fabric_workspace_git` | Not supported; treat as a one-time bootstrap persisted in remote state |
| Passing ADO project/repo names as-is | The API lowercases them; wrap in `lower()` or apply fails with "provider produced inconsistent result after apply" |
| Automating workspace Git link to GitHub with an SPN | Unsupported; Azure DevOps only for the automated flow. For GitHub, a one-time portal link is needed |
| Missing branch or `ado_directory_name` folder before apply | `GitProviderResourceNotFound`; create them first |
| Copying Learn's pinned `1.12.0` | Re-check the registry; 1.15.1 was latest on 2026-12-03 |
| Using a trial capacity | Unsupported by the provider |

#### See Also

- *fabric-cicd Library* (Part 8: The fabric-cicd library)
- *Azure DevOps Pipeline*
- *Deployment Pipelines*
- *Git Integration*
- *Environment Promotion*

---

# Part 9 — Provenance, Open Questions, Gaps

## 9.1 What was corrected, and why it matters

The Fabric knowledge this design was first written against was nine months stale — it predated
Mirroring's change data feed, DeltaFlow, Materialized Lake Views and Activator, and its decision
matrix contained no Mirroring row at all. It was rebuilt on **2026-12-03** (Part 8), and the
verification **refuted four load-bearing assumptions.** The design was revised in place on
**2026-12-04**. The earlier version was not buildable.

| Originally assumed | Verified reality | Fixed in |
|---|---|---|
| Mirroring lands an append-only CDC log that Silver can window over | Mirroring **merges changes in place** — no operation column, no sequence, no commit timestamp. A change log requires the **paid** delta change data feed | ADR-2, ADR-14 |
| Eventstream CDC can land in a Bronze Lakehouse | A schema-associated (DeltaFlow) stream supports **Eventhouse, custom endpoint and derived stream only** — and Learn advises against a Lakehouse for CDC regardless, because it pins the first record's schema and silently drops extra columns | ADR-13 — **the Eventhouse moves from M3 to M2** |
| Activator on OneLake events triggers Silver | **Shortcut-backed data emits no OneLake events**, and no event type is commit-grained. Mirroring is not a Fabric job either, so job events do not cover it | ADR-3 — schedule is M1's trigger |
| `__rowMarker__` / `__change_type` carry the change type | `__rowMarker__` is an **input** contract for Open Mirroring's landing zone and does not exist in database mirroring; DeltaFlow publishes `__dbz_*`. Both vocabularies originally written down were invented | Part 5, Pattern 2 |

Two assumptions were **confirmed and strengthened**:

- The two-plane Terraform / `fabric-cicd` split is **Microsoft's own published reference
  architecture** — *"provision the stable platform once with Terraform, then let volatile items flow
  continuously through Git and fabric-cicd."* ADR-9 rose from 0.80 to **0.95**, and its rationale
  changed from "the provider has gaps" to "this is the documented pattern".
- The Bronze shortcut is **mandatory**, not merely tidy: *"You can't query CDF data directly from
  the mirrored database item."* ADR-4 became load-bearing for M1's SCD2.

Design confidence moved **0.95 → 0.90**. Three surviving facts rest on documented *absence* rather
than a positive statement, and are labelled as such throughout rather than smoothed over:

1. No Microsoft sentence states in so many words that mirrored tables carry no change-metadata
   columns. It is a strong reading across the merge semantics, the per-source limitation pages, and
   the fact that Microsoft sells a separate paid feature to obtain row-level change visibility.
2. `_commit_version` is documented only as *"the Delta table version where the change was
   committed"* — **monotonicity is never stated**. Pattern 1's tie-break exists so ordering does not
   depend on it.
3. Whether a *mirrored* table's change feed returns exactly `_change_type` / `_commit_version` /
   `_commit_timestamp` is unverified: the generic Fabric page names those three, the
   Mirroring-specific page names none. A runtime contract test measures it instead of trusting it.

## 9.2 Open questions still live

| # | Question | Default taken | Settle before |
|---|---|---|---|
| 9 | How strictly must Gold mart and model names match `../oss-lab` and `../databricks-lab`? | Keep the OSS names — the cross-platform comparison is a deliverable and divergence weakens it | S10 writes the comparison |
| 3 | Is DeltaFlow's preview status acceptable for the Postgres path? | Proceed. The only fallback (Mirroring for Postgres) collapses the dual-paradigm requirement | M2 |
| 4 | Silver spec granularity — one parameterised notebook vs one per source | Parameterised (ADR-5), encoded in `PipelineSpec` | M2 multiplies specs across 38 tables |
| 2 | M1's SCD2 rests on a single table (`production_runs`, ~100 rows/tick) | Accepted deliberately (ADR-10); M2 widens it fourfold via Postgres | — a documented property, not a defect |

**Resolved during this cycle:** the capacity SKU (F4 floor — ADR-15), the stale Fabric knowledge
(rebuilt, Part 8), the Terraform provider's maturity and capacity gap (ADR-9), and the document
source (deferred — ADR-16).

## 9.3 Known gaps — read before trusting this plan

- **The contract gate never ran.** The spec linter the workflow calls for (`tools/spec-linter/`)
  does not exist in this repository. Both source documents were checked **by hand** against the
  required-sections contract and pass, but that is a manual structural check, **not a linter
  verdict**, and the contract's own rule is that an unavailable linter is a visible skip rather than
  an assumed pass.
- **One section of the Activator research is unaudited.** The independent fact-check pass ran out of
  budget before reaching Activator's Actions and Limits content (rule counts, event rates, latency
  figures, the GA date). It is flagged in place in Part 8. Nothing in it looked anomalous; nothing in
  it is verified either. Re-check those numbers against Learn before relying on them.
- **Story plans cite no line numbers.** The breakdown method requires plan steps to cite real file
  paths *and line ranges* verified against the working tree. There is no working tree — every file
  is `Create`. The stories therefore cite exact paths and **normative signatures** (Part 5) instead.
  This is a deliberate substitution, not an oversight.
- **Ten stories sits at the breakdown method's flag threshold**, which suggests three to eight and
  flags more than ten. This is an MVP platform rather than a feature increment and the seams are
  real, but S10 is the widest and splits cleanly if a tighter slice is wanted.
- **Scope was reduced exactly once:** the document source (MongoDB) left M2 for M5, because it is
  supported by neither candidate connector. Every other correction re-routed work rather than
  dropping it.
- **Nine KB domains' worth of general Fabric reference material is not reproduced here** — only the
  eight documents this design actually rests on. Anything else needed will have to be re-researched.

## 9.4 Milestones

| Milestone | Contents |
|---|---|
| **M1** | Azure SQL Mirroring + change data feed → Bronze → SCD2 Silver → dbt Gold → Direct Lake. File ingestion by identity. Terraform estate + `fabric-cicd` promotion. **This is what Part 7's ten stories build.** |
| **M2** | Postgres CDC via Eventstream DeltaFlow → **Eventhouse** → Bronze shortcut. SCD2 widens fourfold (`orders`, `tickets`, `shipments`, `leads`). Capacity floor binds here (F4). |
| **M3** | Event Hubs + OpenTelemetry → the Eventhouse that M2 already stood up, Real-Time Dashboard, Activator freshness rules. Lighter than originally planned. |
| **M4** | CSV and XLSX ingestion, Dataflow Gen2. |
| **M5** | Governance (RLS, CLS, masking), the Materialized-Lake-View-vs-dbt comparison, the Airflow Job alternative, the **deferred document source** (MongoDB Atlas or self-managed), and the completed cross-platform comparison. |
