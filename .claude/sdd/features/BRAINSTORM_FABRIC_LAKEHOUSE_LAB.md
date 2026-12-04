# BRAINSTORM: Fabric Lakehouse Lab

> Exploratory session to clarify intent and approach before requirements capture
> **Replan of** `BRAINSTORM_OSS_LAKEHOUSE_LAB.md` onto Microsoft Fabric + Azure PaaS

## Metadata

| Attribute | Value |
|-----------|-------|
| **Feature** | FABRIC_LAKEHOUSE_LAB |
| **Date** | 2026-12-03 |
| **Author** | brainstorm-agent |
| **Status** | ✅ Complete (Defined) |
| **Predecessor** | `BRAINSTORM_OSS_LAKEHOUSE_LAB.md` (OSS edition, Status: Complete/Defined) |

---

## Initial Idea

**Raw Input:** *"understand this plan here — BRAINSTORM_OSS_LAKEHOUSE_LAB.md / my goal is to reuse and redo on Fabric"*, then: *"Don't worry about the decisions, I want to literally redo the whole stuff but using Azure services, let's replan all."*

**Interpretation:** a full architectural replan — not a port with tool substitutions. Same problem, same source landscape, same medallion goal, same four purposes (portfolio, reference architecture, learning, teaching). Entirely Azure/Fabric-native implementation. The user explicitly delegated the decisions, so this document makes them and records the reasoning rather than deferring them as questions.

**Platform scope assumption (stated, since it was not specified):** Microsoft Fabric is the analytics platform; Azure PaaS supplies the *source systems* and the infrastructure Fabric does not provide. Fabric is the centre because this is `fabric-lab` and `databricks-lab` exists as a separate sibling. If the intent was instead Azure-PaaS-centric (Synapse / ADF / standalone Databricks with Fabric only for BI), this is the one decision to reverse before `/define` — it changes Approach selection but not the source layer or the milestone shape.

**Context Gathered:**

- `fabric-lab` is greenfield — only `.claude/` (35 KB domains, 70+ agents, SDD scaffolding). No source, no git repository, no `CLAUDE.md`.
- The OSS brainstorm has been seeded identically into `confluent-lab` and `databricks-lab`. This is a **platform-port series**, not a one-off, which raises the value of keeping the layers that are *comparable across platforms* (dbt, medallion shape, source inventory, success criteria) and makes a cross-lab comparison document a first-class deliverable.
- `rcd-corp` remains the source generator: 52 tables, 10 business domains, 7 destinations via `rcd_data/routing.py`.
- **Critical reuse finding (verified in source):** every writable sink reads its connection from an environment variable — `RCD_POSTGRES_URL`, `RCD_SQLSERVER_URL`, `RCD_MONGODB_URL`, `RCD_OTLP_ENDPOINT`. Both SQL sinks are plain SQLAlchemy `create_engine(url)`. **Repointing the generator at Azure PaaS is pure configuration, zero code change.** The OSS lab's "rcd-corp repository stays unmodified" constraint therefore holds on Azure for exactly the same reason.
- `microsoft-fabric` KB domain is substantial — 52 files across 8 numbered sections — but `mcp_validated: 2026-03-26`, which **predates several GA dates this design depends on**. Verified the load-bearing facts against Microsoft Learn (see Platform Verification below).
- The OSS lab's `services/mutator` is still required, for an unchanged reason: Mirroring and Eventstream CDC both only emit changes if changes happen.

**Technical Context Observed (for Define):**

| Aspect | Observation | Implication |
|--------|-------------|-------------|
| Likely Location | `fabric-lab/` root (greenfield). Hybrid layer+source axis ported from the OSS lab, plus a new top-level `infra/` for Azure IaC and `workspaces/` for Git-synced Fabric item definitions | ~230 planned files, ~95 in M1. See Proposed Repository Structure |
| Relevant KB Domains | `microsoft-fabric`, `medallion`, `lakehouse`, `data-modeling`, `dbt`, `spark`, `streaming`, `data-quality`, `sql-server`, `postgresql`, `terraform`, `cicd-github-actions`, `python`, `testing`, `sql-patterns`, `cloud-platforms` | 16 domains bear on this build (13 in the OSS edition) |
| IaC Patterns | **None existing** — same gap as the OSS lab, but here it is load-bearing rather than optional: the source systems are cloud resources. Adopt Terraform (`azurerm` + Fabric provider) with per-resource modules | `infra/terraform/` is new scope the OSS edition never had |
| KB Gaps Identified | **Mirroring**, **Eventstream / DeltaFlow CDC**, **Materialized Lake Views**, **Activator**, **`fabric-cicd` pattern**, **dbt-on-Fabric pattern**, **Fabric Terraform provider** — 7 gaps, all in Fabric surface that GA'd *after* the KB's validation date | Candidate `/create-kb` work before or during Phase 3. Higher priority than the OSS lab's gaps because the KB is stale here, not merely absent |

---

## Platform Verification (2026-12-03)

The KB predates several capabilities this design relies on, so the load-bearing facts were checked against Microsoft Learn rather than assumed.

| Capability | Status found | Why it matters here |
|---|---|---|
| **Eventstream CDC connectors** | Postgres CDC, Azure SQL DB CDC, Azure SQL MI CDC, SQL Server-on-VM CDC, MongoDB CDC (GA), Cosmos DB CDC, Oracle CDC (preview) | **Replaces the entire Debezium + Kafka Connect + Apicurio layer.** Source DBs must be publicly reachable or use connector vNet injection |
| **DeltaFlow** (preview) | Converts raw Debezium CDC events into tabular rows mirroring the source table, adds change-type + timestamp metadata, auto-creates Eventhouse destination tables, handles schema evolution | Confirms Eventstream CDC *is* Debezium underneath — the OSS lab's CDC semantics knowledge ports directly. Removes hand-written change-type parsing |
| **Mirroring** | Azure SQL DB, Azure SQL MI, Azure Database for PostgreSQL, Cosmos DB (NoSQL API only), Fabric SQL DB, SQL Server, Snowflake; MySQL preview. **Open Mirroring** for own/partner apps (MongoDB listed) | A zero-ETL CDC path with **no OSS equivalent at all**. Lands Delta in OneLake with no pipeline |
| **OneLake Delta ↔ Iceberg** | Bidirectional metadata virtualization. Read-only on the virtual side; Parquet data files only; <5,000 commits; Delta→Iceberg emits **V2** metadata, so V3-only features do not convert | Delta is the write format. Iceberg readability is free, which preserves cross-lab comparability — but the OSS lab's *Iceberg v3* choice does not survive |
| **Materialized Lake Views** | GA March 2026. Declarative SQL medallion with automatic dependency ordering (bronze→silver→gold refresh in lineage order) | Fabric's most distinctive transformation answer; competes directly with the OSS lab's dbt layer |
| **dbt on Fabric** | `dbt-fabric` (Warehouse) Microsoft-maintained; `dbt-fabricspark` (Lakehouse); managed **dbt Job** item reported GA, runtime dbt-fabric 1.10 / dbt-core 1.11 / Python 3.12. One adapter per run | The OSS lab's `warehouse/` dbt project is the single largest reusable asset |
| **Apache Airflow Job** | GA. Can trigger Fabric items (notebooks, pipelines, Copy jobs, dbt jobs); programmatic DAG-run APIs. **Billed on environment uptime in CUs, not per DAG run**; starter pool pauses after ~20 min idle | Airflow survives as a real option — but an always-on Airflow is a standing CU drain, which is a genuine lab-cost finding |
| **Activator + OneLake events** | Event-driven triggering on OneLake/job events | **Closes OSS open question #5** (how Bronze asset updates reach the orchestrator) natively — no watcher DAG needed |

Preview-status items (DeltaFlow, Mirroring extended capabilities) are flagged in the design so Phase 2 can choose GA fallbacks where a preview is unacceptable.

---

## Discovery Questions & Answers

The user directed a full replan with decisions delegated, so this phase ran in **evidence-first mode**: the questions below were answered from the predecessor document, the verified platform surface, and the KB rather than by interrogation. This is an honest deviation from the skill's one-question-at-a-time default and is recorded as such — the open items are listed in Confirmation Required rather than silently assumed.

| # | Question | Answer (and where it came from) | Impact |
|---|----------|--------|--------|
| 1 | Does the lab's purpose change on Fabric? | **No.** Same four purposes, inherited from OSS Q1. Confirmed by the port-series pattern across three sibling labs | Keeps market-standard-tool, real-engine and reproducibility constraints. Replaces "runs on a laptop" with "reproducible from IaC" |
| 2 | Who reads Gold? | **Unchanged:** BI dashboards + ad-hoc SQL + a seconds-fresh operational dashboard (OSS Q2) | Still forces **two serving engines**. Power BI Direct Lake + Eventhouse |
| 3 | Can the sources stay local, with a gateway? | **No.** Eventstream CDC requires public reachability or connector vNet injection; Mirroring targets Azure PaaS. The on-premises gateway does not serve either path | **Sources move to Azure PaaS.** This is the single largest structural change from the OSS edition |
| 4 | Does `rcd-corp` still stay unmodified? | **Yes** — verified in source: all five writable sinks are env-var driven SQLAlchemy/driver URLs | Constraint holds. `fabric-lab` owns the Azure source infrastructure as `oss-lab` owned the containers |
| 5 | Are the sources still insert-only? | **Yes** — `if_exists="append"`, and `StateMachine.run()` still returns the terminal state | **Mutator service still mandatory**, and ports nearly verbatim. Without it Mirroring shows appends only and SCD2/deletes/tombstones are dead code again |
| 6 | Which CDC mechanism? | **Both**, deliberately split by source | Mirroring for Azure SQL DB, Eventstream CDC for Postgres and Mongo. Yields an in-lab paradigm comparison the OSS edition could not have |
| 7 | Does "streaming is not orchestrated" still hold? | **Yes, more strongly.** Mirroring and Eventstream are managed always-on data planes | OSS decision 15 survives. Contract test is restated, not dropped |
| 8 | Does Trino's federation requirement survive? | **No — it genuinely breaks.** Fabric's model is "mirror or shortcut it in", not "query out" | A success criterion must be **restated**, not quietly dropped. See decision 7 |
| 9 | What replaces Nessie's write-audit-publish? | **Nothing cleanly.** Partial equivalents: workspace + deployment pipelines, Warehouse zero-copy clone, Git branching | Honest loss. Recorded as a comparison point, deferred to M5 |
| 10 | Which transformation engine? | **dbt for Gold, Spark notebooks for Bronze→Silver**, MLV as a measured head-to-head | Maximises reuse of the OSS `warehouse/` project and keeps the layer that is comparable across all sibling labs |
| 11 | What does Fabric let the lab teach that OSS could not? | CI/CD, governance, IaC, zero-ETL, capacity/cost engineering | Four KB sections unused by the OSS lab become scope here. This is the answer to "why redo it" |

**Minimum Questions:** 3 — **11 resolved** (evidence-based, not interrogated)

---

## Sample Data Inventory

| Type | Location | Count | Notes |
|------|----------|-------|-------|
| Input files (Parquet) | `rcd-corp/output/parquet/` | 6 tables / 40 MB | Already generated at `demo`. M1 batch fixture, uploaded to ADLS/OneLake Files |
| Input files (CSV) | `rcd-corp/output/csv/` | 3 files / 2.1 MB | `fx_rates`, `recruitment_pipeline`, `training_records` |
| Input files (XLSX) | `rcd-corp/output/xlsx/` | 2 files / 2.2 MB | `budgets`, `social_ad_spend`. Full rewrite per tick |
| Database sources | Azure Postgres Flex / Azure SQL DB / Cosmos for Mongo | 0 rows | **Not provisioned.** `fabric-lab` owns them via Terraform, CDC prerequisites set as server parameters |
| OTel sources | Event Hubs (Kafka endpoint) | 0 | Not provisioned. Collector gains a `kafka` exporter pointed at Event Hubs |
| Ground truth (schemas) | `rcd-corp/docs/sources/*.md` | 7 docs / 93 KB | Authoritative per-table schemas, row-count formulas, streaming cadence, write semantics |
| Ground truth (business) | `rcd-corp/foundation/data-dictionary/` | 10 domain docs | Column-level business meaning; drives Gold mart naming |
| Ground truth (ERD) | `rcd-corp/docs/erd.html` | 1 | Cross-table relationships |
| Related code (routing) | `rcd-corp/rcd_data/routing.py` | 1 | Authoritative table→destination map; generates the pipeline inventory |
| Related code (lifecycles) | `rcd-corp/rcd_data/utils/state_machines.py` | 6 classes | Reused by the mutator to produce realistic `UPDATE` sequences |
| Related code (sinks) | `rcd-corp/rcd_data/sinks/*.py` | 8 | Verified env-var driven — the basis of the zero-change repointing claim |
| **Prior art (the big one)** | `oss-lab/.claude/sdd/features/{BRAINSTORM,DEFINE}_OSS_LAKEHOUSE_LAB.md` | 2 docs | Validated requirements, success criteria and 16 decisions to diff against rather than re-derive |
| KB ground truth | `.claude/kb/microsoft-fabric/` | 52 files | Workload selection, medallion patterns, capacity planning, RLS/CLS, CI/CD. Stale on 7 newer capabilities |

**How samples will be used:**

- `docs/sources/*.md` as the schema contract behind every `pipelines/*/schema.yml` — unchanged from the OSS edition, and the same contract test catches drift.
- `state_machines.py` imported by `libs/fablab/mutate/lifecycles.py` — the mutator's logic is platform-independent and ports verbatim.
- `routing.py` as the generator of the pipeline inventory, so the source list cannot silently drift from upstream.
- Existing Parquet output as the M1 batch fixture — zero setup, already on disk.
- `foundation/data-dictionary/` as business-meaning input for Gold marts and the Power BI semantic model.
- **The OSS `DEFINE` document as the comparison baseline** — success criteria are ported, restated, or explicitly dropped with a reason, and that diff becomes `docs/OSS_VS_FABRIC.md`.

---

## Approaches Explored

### Approach A: Fabric-native dual-path lakehouse ⭐ Recommended

**What:** Azure PaaS hosts the source systems, provisioned by Terraform. Two deliberately different CDC paths prove two paradigms: **Mirroring** (zero-ETL, declarative) for Azure SQL Database, and **Eventstream CDC / DeltaFlow** (streaming, event-level) for Postgres and Mongo. Files land in ADLS and reach Bronze via Copy job / shortcut. Bronze and Silver live in a Lakehouse — Silver built by parameterised **Spark notebooks** doing Delta `MERGE` and SCD2, because that is where CDC change-type logic genuinely belongs. Gold lives in a **Warehouse**, built by **dbt-fabric**, serving Power BI via **Direct Lake**. OTel signals stream to an **Eventhouse** for the seconds-fresh dashboard. **Data Factory pipelines** are the control plane; **Activator** on OneLake events provides the Bronze→Silver trigger. Git integration + `fabric-cicd` + deployment pipelines promote dev→test→prod.

**Pros:**

- Every slot is the Fabric-native answer, so the lab defends itself as a reference architecture rather than as a transplant.
- **Lakehouse-for-Bronze+Silver, Warehouse-for-Gold is literally KB `medallion-fabric.md` Pattern 2** ("SQL-first gold"), and respects the KB pitfall "don't mix bronze/silver/gold in one lakehouse".
- Keeps dbt, which is the one layer that stays comparable across `oss-lab`, `databricks-lab`, `confluent-lab` and `snowflake-lab` — it is what makes the labs diffable.
- The two CDC paths give a genuine in-lab architectural comparison; the OSS edition could only show Debezium-for-everything.
- Opens four KB sections the OSS lab never used: CI/CD, governance, APIs/SDKs, capacity planning.
- `services/mutator` and the whole contract-test idea port with almost no change.

**Cons:**

- Costs money, continuously, and cannot be stood up by a reviewer without a tenant — a real regression against the OSS lab's "clone and `make`".
- Two CDC paths mean two mechanisms to document and operate; slightly more surface than strictly needed for the MVP.
- Spark-for-Silver plus dbt-for-Gold means two transformation languages, since one dbt run binds one adapter.
- DeltaFlow is preview; a GA fallback must be designed rather than assumed.

**Why I recommend:** it is the honest Fabric answer, and it is the one that makes the *second* lab worth building. A faithful transplant (Approach B) would mostly demonstrate that Fabric can imitate OSS, which is neither true nor interesting. The dual CDC path costs little and is the single most instructive thing in the design. Evidence: KB `03-architecture-patterns/patterns/medallion-fabric.md` Pattern 2 and `concepts/workload-selection.md` both at 0.90, matching the Lakehouse/Warehouse split directly; Mirroring and Eventstream CDC verified on Learn — **confidence 0.90** (KB pattern + verified platform surface, no codebase precedent since the repo is greenfield).

---

### Approach B: Faithful transplant — keep the OSS topology, swap only hosting

**What:** Self-hosted Debezium, Kafka and Flink on AKS or Container Apps, writing Iceberg to ADLS, with Fabric used only as the query and BI surface over Iceberg shortcuts. Airflow Job replaces Airflow. Trino kept on AKS to preserve federation.

**Pros:** every OSS success criterion survives verbatim, including true federation and Iceberg v3; maximal code reuse; the cross-lab diff is trivially clean.

**Cons:** it is not a Fabric lab — it is the OSS lab with an Azure bill. Mirroring, Eventstream, Eventhouse, Direct Lake, Activator, deployment pipelines and the entire governance surface go unused, which is to say the reason for building it goes unused. Also *more* operational burden than the OSS edition, not less, since the engines now run on infrastructure that has to be managed and paid for.

**Why not recommended:** it maximises the metric that does not matter (diff cleanliness) at the cost of the one that does (demonstrating Fabric competence). Keeping Iceberg v3 is also not free — OneLake's virtualization emits Iceberg **V2** metadata, so V3 features would not round-trip anyway.

---

### Approach C: Fabric-minimal — Mirroring + Materialized Lake Views only

**What:** Mirror all three databases (Mongo via Open Mirroring), land files with Copy jobs, and express the entire medallion as **Materialized Lake Views** — a declarative SQL lineage Fabric refreshes in dependency order. No Spark, no dbt, no Eventstream. Power BI on top.

**Pros:** by far the smallest build, probably under 50 files; cheapest to run; shows off Fabric's newest and most distinctive capability; MLV's automatic dependency ordering removes most orchestration code.

**Cons:** **fails the realtime requirement** (no Eventhouse, no seconds-fresh path) — the same way OSS Approach C failed the federation requirement. Discards the reusable dbt project. Produces almost no transferable skill, since MLV is Fabric-only. Too little surface to teach medallion architecture or to serve as a portfolio piece, and MLV's SCD2 and change-type story is weaker than Spark `MERGE` or dbt snapshots.

**Why not recommended:** it contradicts the freshness requirement inherited from OSS Q2, and optimises for build speed when the stated purposes are learning and teaching. **MLV is still worth having** — Approach A adopts it as a deliberate M5 head-to-head on one Gold mart, which captures its value without betting the architecture on it.

---

### Tool evaluation — Azure/Fabric winners per slot

| Slot | OSS choice | Fabric/Azure selection | Rationale | Confidence |
|---|---|---|---|---|
| Source: relational A | Postgres container | **Azure Database for PostgreSQL Flexible Server** | `wal_level=logical` is a server parameter; supported by Eventstream Postgres CDC *and* Mirroring | 0.90 |
| Source: relational B | SQL Server container | **Azure SQL Database** | Native CDC without SQL Agent; first-class Mirroring source | 0.90 |
| Source: document | MongoDB container | **Azure Cosmos DB for MongoDB (vCore)** | Managed change streams; Eventstream MongoDB CDC is GA and supports cloud-hosted clusters | 0.80 |
| Source: files | local volume | **ADLS Gen2** + OneLake shortcut | Shortcut avoids a copy; keeps a real "external landing zone" in the story | 0.90 |
| Source: events | OTel → Kafka | **Azure Event Hubs** (Kafka endpoint) | Collector keeps its `kafka` exporter — a config change, not a rewrite | 0.90 |
| CDC — zero-ETL | Debezium | **Fabric Mirroring** | No OSS equivalent; the most distinctive thing Fabric does. Lands Delta with no pipeline | 0.85 |
| CDC — streaming | Debezium + Kafka Connect | **Eventstream CDC / DeltaFlow** | Debezium underneath, so the semantics knowledge ports; gives change-type metadata and in-flight processing | 0.85 (preview) |
| Event bus | Kafka 4.0 | **Eventstream** (+ Event Hubs for OTel) | Native Fabric item, Git-syncable, has its own CI/CD story | 0.90 |
| Schema registry | Apicurio | **none — removed** | DeltaFlow handles schema evolution; Eventstream carries schema. Azure Schema Registry available if ever needed | 0.85 |
| Stream processing | Flink SQL | **Eventstream processor + Eventhouse update policies**; Spark Structured Streaming as escape hatch | Covers the lab's transforms. Honest caveat: materially shallower than Flink | 0.80 |
| Object store | MinIO | **OneLake** | Slot disappears | 0.95 |
| Catalog | Nessie | **OneLake + Lakehouse schemas** | Slot disappears. Branching/WAP does *not* port cleanly — see decision 8 | 0.85 |
| Table format | Iceberg v3 | **Delta Lake** (Iceberg readable via virtualization) | OneLake-native. V3 features would not round-trip through V2 virtual metadata | 0.95 |
| Batch processing | DuckDB | **Spark notebooks** (+ Dataflow Gen2 for XLSX) | Spark where CDC `MERGE` needs real code; Power Query is genuinely the best XLSX reader in either stack | 0.90 |
| Transformation | dbt-trino | **dbt-fabric** (Gold, Warehouse) + Spark (Silver) | Keeps the reusable project and the cross-lab comparable layer | 0.85 |
| Query engine / DW | Trino | **Warehouse + SQL analytics endpoint** | Cross-database T-SQL over Lakehouses, Warehouses and mirrored DBs. **Not** federation to live external systems | 0.90 |
| Realtime serving | ClickHouse | **Eventhouse (KQL Database)** | Identical role and identical justification: Delta small-file latency cannot meet a seconds SLA | 0.90 |
| Orchestration | Airflow 3.x + assets | **Data Factory pipelines** (+ Activator for event triggers); Apache Airflow Job as M5 comparison | Native, cheapest, has first-class item activities. Activator closes OSS open question #5 | 0.85 |
| BI | Superset | **Power BI, Direct Lake** | No import, no DirectQuery penalty — a better story than Superset-over-Trino | 0.95 |
| Ops dashboards | Grafana + Prometheus | **Real-Time Dashboard + Activator + workspace monitoring** | KQL-native over the same Eventhouse | 0.85 |
| CI/CD | 2 GitHub Actions | **`fabric-cicd` + Git integration + deployment pipelines** | Strictly better than the OSS edition; whole KB section 07 becomes usable | 0.90 |
| IaC | none | **Terraform** (`azurerm` + Fabric provider) | New and load-bearing: sources are cloud resources now | 0.80 |
| Governance | none | **RLS, CLS, dynamic data masking, sensitivity labels** | Whole KB section 06, unused by the OSS lab | 0.90 |

**Net slot count: 14 OSS tool slots become 11 Fabric/Azure slots, and 4 slots vanish entirely** (MinIO, Nessie, Apicurio, Kafka-as-infrastructure) while 4 new disciplines appear (IaC, CI/CD, governance, capacity/cost).

---

## Data Engineering Context

### Source Systems

| Source | Azure service | Type | Volume (demo → standard) | Freshness | Ingestion mode |
|--------|---|------|-----------------|-------------------|---|
| RCD Commerce Platform | Azure Postgres Flexible Server | OLTP, 16 tables | ~50k → ~2M rows | continuous | **Eventstream CDC (DeltaFlow)** |
| RCD ERP | Azure SQL Database | OLTP, 9 tables | ~30k → ~1.5M rows | continuous | **Mirroring (zero-ETL)** |
| RCD Documents | Cosmos DB for MongoDB vCore | Document, 13 collections | ~40k → ~2M docs | continuous | **Eventstream MongoDB CDC** |
| CSV vendor feeds | ADLS Gen2 | Flat file, 3 tables | 2.1 MB | per tick, append | Batch incremental |
| XLSX workbooks | ADLS Gen2 | Spreadsheet, 2 tables | 2.2 MB | per tick, **full rewrite** | Batch full-refresh (Dataflow Gen2) |
| Parquet event streams | ADLS Gen2 | Columnar, 6 tables | 40 MB → ~4 GB | per tick, new file | Batch incremental (shortcut + Copy) |
| OTel signals | Event Hubs | Logs/traces/metrics, 6 | ~20k events/tick | continuous OTLP | **Eventstream → Eventhouse** |

### Data Flow Sketch

```text
rcd-corp generator (pip-installed; repo unmodified; sinks repointed by env var)
  │
  ├─> Azure SQL Database ──────> Fabric MIRRORING ──────────────┐   (zero-ETL, no pipeline)
  ├─> Azure Postgres Flex ─────> Eventstream CDC (DeltaFlow) ───┤
  ├─> Cosmos DB for Mongo ─────> Eventstream MongoDB CDC ───────┼─> Lakehouse BRONZE (Delta)
  ├─> ADLS Gen2 (csv/xlsx/pq) ─> shortcut + Copy / Dataflow ────┘        in OneLake
  └─> OTLP ─> Collector ─> Event Hubs ─> Eventstream ─> EVENTHOUSE (KQL)

  Lakehouse BRONZE ──Spark notebooks (MERGE + SCD2)──> Lakehouse SILVER
                                                           │
                                              dbt-fabric   ▼
                                                    Warehouse GOLD
                                                           ├─> Power BI (Direct Lake)
                                                           └─> cross-DB T-SQL join
                                                               with MIRRORED Azure SQL
  Eventhouse ──> Real-Time Dashboard + Activator alerts

  mutator service ──UPDATE/DELETE──> Azure SQL + Azure Postgres  (makes CDC real)

  Control plane: Data Factory pipelines + Activator on OneLake events
                 (Airflow Job as an M5 alternative)
  Promotion:     Git integration ─> fabric-cicd ─> deployment pipelines (dev→test→prod)
```

### Key Data Questions Explored

| # | Question | Answer | Impact |
|---|----------|--------|--------|
| 1 | Expected volume? | ~200k rows (demo) → ~15M (standard); `loadtest` still excluded | Comfortable on F2–F16. Spark on F2 is a documented KB pitfall, so Silver notebooks size the capacity floor |
| 2 | Freshness SLA? | Seconds for the ops dashboard; minutes for BI marts | **Still forces two serving engines.** Eventhouse for seconds, Direct Lake over Gold for minutes |
| 3 | Do sources UPDATE or DELETE? | **No — still insert-only**, verified unchanged | Mutator service still mandatory. This is the finding most at risk of being forgotten in a replan |
| 4 | Do Postgres and SQL Server overlap? | Zero shared tables, by design | Cross-source conformance remains a real Silver responsibility, and the flagship Gold mart still earns its place |
| 5 | How do OTel signals reach Fabric? | Collector `kafka` exporter → Event Hubs → Eventstream | Same ~10-line config change as the OSS edition, different endpoint |
| 6 | How does Silver know Bronze moved? | **Activator on OneLake events** | OSS open question #5 is closed by the platform — no watcher DAG, no polling, no Flink→Airflow bridge |
| 7 | What is the cost shape? | CU-seconds, smoothed over 24h, with throttling above 100% and rejection above 120% | A new engineering discipline. Always-on Eventstream/Eventhouse/Airflow bill continuously; `docs/COST.md` and pause/resume are real deliverables |

### Critical Finding 1: insert-only sources (inherited, still unresolved by the platform)

`PostgresSink.write()` and `SQLServerSink.write()` still use `if_exists="append" if append else "replace"`, and `StateMachine.run()` still returns the **terminal** state. Neither Mirroring nor Eventstream CDC changes this: both faithfully report that nothing but inserts happened.

| Capability | Exercisable insert-only? |
|---|---|
| Mirroring / Eventstream initial snapshot → incremental handoff | Yes |
| `u`/`d` change rows, before/after images, tombstones | **No** |
| Delta `MERGE` / upsert, deletion vectors | **No** — dead code |
| SCD Type 2 in Silver | **No** |
| Out-of-order updates, last-write-wins | **No** |

**Resolution:** unchanged from the OSS edition. `services/mutator` reuses the six lifecycle state machines via `libs/fablab/mutate/lifecycles.py` to walk live rows through realistic transitions with `UPDATE`, plus occasional `DELETE` for tombstones. It now targets Azure endpoints instead of containers — a connection-string change. **This is the highest-value verbatim reuse in the whole replan.**

### Critical Finding 2: the binding constraint inverts

The OSS lab's hard limit was 15 GB of RAM on one host — a *static* ceiling that a profile-gated compose file could manage. Fabric's limit is CU-seconds on a billed capacity — a *flow* that accrues whenever anything is on.

This is not a cosmetic difference. Three OSS design points need restating:

1. **"Always-on streaming data plane" now bills continuously.** Eventstream and Eventhouse have no off switch short of pausing the capacity. The OSS lab's proudest architectural property becomes its main running cost.
2. **"A reviewer can stand it up in minutes" is no longer true.** It needs a tenant and a capacity. Mitigation: Terraform plus `fabric-cicd` make it *reproducible* rather than *free*, and `docs/COST.md` states the bill honestly.
3. **Profile-gating is replaced by capacity pause/resume and per-milestone cost notes.** The OSS `make <layer>` ergonomics should still be preserved for the parts that are local (generator, mutator, collector).

### Critical Finding 3: the KB is stale where this design is newest

`microsoft-fabric` is validated to 2026-03-26, but Mirroring, Eventstream CDC/DeltaFlow, Materialized Lake Views, Activator and dbt Jobs all either GA'd or materially changed after that. The quick-reference decision matrix has **no row for Mirroring at all** — the most architecturally significant capability in this design. Seven KB gaps are listed in Technical Context; these are a `/create-kb` prerequisite rather than a nice-to-have, because Phase 3 agents will otherwise ground on stale guidance.

---

## Selected Approach

| Attribute | Value |
|-----------|-------|
| **Chosen** | **Approach A — Fabric-native dual-path lakehouse** |
| **User Confirmation** | **Directed continuation, 2026-12-03.** The user delegated the decisions ("don't worry about the decisions… let's replan all") and then directed continuation past the three open confirmations without per-decision review. Approach A proceeds as recommended. This is a delegated approval, *not* an explicit per-decision sign-off — the three items in Confirmation Required remain reversible on request, and decisions 7 and 8 (restated federation criterion; no data-branching equivalent) are the two most worth a second look |
| **Reasoning** | It is the only approach that makes the second lab worth building. B imitates OSS on an Azure bill and leaves every distinctive Fabric capability unused; C is too small and fails the inherited freshness requirement. A keeps the three reusable assets (the dbt project, the mutator, the contract-test discipline), adopts the Fabric-native answer in every slot, and turns the dual CDC path into the lab's best teaching artifact. KB-grounded at 0.90 via `medallion-fabric.md` Pattern 2 and `workload-selection.md`, with the newer platform surface verified against Learn |

---

## Key Decisions Made

| # | Decision | Rationale | Alternative rejected |
|---|----------|-----------|----------------------|
| 1 | **Source systems move to Azure PaaS**, provisioned by Terraform and owned by `fabric-lab` | Eventstream CDC needs public reachability or vNet injection; Mirroring targets Azure PaaS. The on-premises gateway serves neither. Mirrors OSS decision 13 — the lab owns its sources so CDC prerequisites can actually be met | Local containers + on-premises data gateway; Fabric SQL Database / Cosmos DB in Fabric as sources |
| 2 | **Two CDC paradigms, split by source**: Mirroring for Azure SQL DB, Eventstream CDC for Postgres and Mongo | Uniform Debezium taught one mechanism. Two mechanisms side by side teach the actual Fabric decision — declarative zero-ETL vs streaming event-level — at almost no extra cost | Mirroring everywhere (loses streaming semantics); Eventstream everywhere (ignores Fabric's most distinctive feature) |
| 3 | **Delta Lake, not Iceberg** | OneLake-native. Iceberg readability is free via metadata virtualization, so cross-lab comparability survives — but virtualization emits Iceberg **V2**, so the OSS lab's v3 choice could not round-trip anyway | Iceberg-first on ADLS with Fabric as a reader only (Approach B) |
| 4 | **Lakehouse for Bronze+Silver, Warehouse for Gold** | Directly KB `medallion-fabric.md` Pattern 2, and honours the KB pitfall against mixing layers in one lakehouse. Puts CDC `MERGE` where Spark is strong and star-schema/RLS/Direct Lake where T-SQL is strong | All-Lakehouse (Pattern 1); all-Warehouse |
| 5 | **Spark notebooks for Bronze→Silver, dbt-fabric for Silver→Gold** | One dbt run binds one adapter, so a split is forced. Change-type parsing, Delta `MERGE` and SCD2 want real code; Gold marts want SQL and dbt tests. Keeps the OSS `warehouse/` project as the biggest reuse asset and the cross-lab comparable layer | All-Spark (discards the dbt project); all-dbt via `dbt-fabricspark` (weak for CDC merge); all-MLV (Approach C) |
| 6 | **Materialized Lake Views adopted as a measured M5 comparison, not as the architecture** | MLV is Fabric's most distinctive transformation answer and ignoring it would be a gap — but it is Fabric-only, so betting the medallion on it would destroy cross-lab comparability and transferable skill. One Gold mart built twice is a cheap, high-value ADR | MLV as the primary engine; omitting MLV entirely |
| 7 | **Trino federation is restated, not ported** | Fabric has no query-out federation; its model is mirror/shortcut-in. The criterion becomes: *one T-SQL query joins Gold with a mirrored database seconds behind its Azure SQL source, with no copy pipeline.* Arguably a stronger demo, and honest about the difference | Keeping Trino on AKS (Approach B); quietly dropping the criterion |
| 8 | **Nessie write-audit-publish does not port; deployment pipelines substitute partially** | No Fabric equivalent to git-like data branching. Partial substitutes: dev/test/prod workspaces + deployment pipelines, Warehouse zero-copy clone for WAP-style validation, Git branching per workspace. Recorded as an honest loss in `OSS_VS_FABRIC.md` | Pretending deployment pipelines are equivalent; keeping Nessie on AKS |
| 9 | **Control plane ≠ data plane survives, and strengthens** | Mirroring and Eventstream are managed always-on data planes; nothing orchestrates them. OSS decision 15 holds for the same reason, so the contract test is restated rather than dropped: no Data Factory pipeline may orchestrate a `mirror_*`, `cdc_*` or `otel_*` path | A pipeline polling Mirroring/Eventstream health — the same conceptual error the OSS lab diagnosed |
| 10 | **Data Factory pipelines as control plane; Activator for event triggers** | Native, cheapest, first-class item activities (notebook, dbt job, Copy, semantic model refresh). Activator on OneLake events gives the Bronze→Silver trigger natively — **closing OSS open question #5** without a watcher | Airflow Job as primary (bills on environment uptime — a standing CU drain); cron-only |
| 11 | **Apache Airflow Job kept as a deliberate M5 alternative** | GA, can trigger Fabric items, and reuses the OSS DAG knowledge — so a direct orchestration comparison is cheap and instructive. Its uptime-based billing is itself a finding worth documenting | Dropping Airflow entirely; using it from M1 |
| 12 | **Mutator service ports verbatim** | Sources are still insert-only, so without it SCD2, `MERGE`, deletes and tombstones are dead code exactly as before. Only the connection strings change | Assuming a managed CDC path somehow creates changes; writing updates into `rcd-corp` upstream |
| 13 | **`rcd-corp` stays unmodified, verified not assumed** | All five writable sinks read env-var connection URLs; both SQL sinks are plain SQLAlchemy. Repointing to Azure is configuration | Forking the generator; adding Azure-specific sinks upstream |
| 14 | **Thin spec + fat `libs/fablab` package, ported from OSS decision 12** | Same three problems (duplication, discovery, import resolution) exist here. Per-source difference lives in `pipeline.yml`; one parameterised Silver notebook serves many tables rather than ~50 near-identical notebooks | A notebook per table; logic inside pipeline activities |
| 15 | **Terraform for the Azure estate** | Sources are cloud resources, so IaC moves from "absent, optional" to load-bearing. Also the only way the lab stays reproducible now that it is not free | Portal clicks; Bicep (viable — Terraform chosen for the existing `terraform` KB domain and cross-cloud consistency with sibling labs) |
| 16 | **Governance and CI/CD are MVP-adjacent scope, not stretch goals** | They are the clearest answer to "why redo this on Fabric" and they activate two unused KB sections. Git integration + one deployment pipeline land in M1; RLS/CLS/masking/labels in M5 | Treating both as optional extras, as the OSS lab effectively did |
| 17 | **`docs/OSS_VS_FABRIC.md` is a first-class deliverable** | Three sibling labs share this brainstorm. The comparison — what ported, what improved, what was genuinely lost — is the portfolio artifact none of the individual labs can produce alone | Leaving the comparison implicit |
| 18 | **`docs/COST.md` and capacity pause/resume are deliverables** | The binding constraint is now a flow, not a ceiling. A lab that silently bills is a bad teaching artifact | Ignoring cost; assuming a trial capacity |

---

## Features Removed (YAGNI)

| Feature | Reason removed | Can add later? |
|---|---|---|
| Self-hosted Debezium + Kafka Connect | Eventstream CDC *is* Debezium underneath, managed. Running it manually adds operational burden and teaches nothing the managed path hides badly | Documented as an alternative in `OSS_VS_FABRIC.md` |
| Apache Kafka as infrastructure | Eventstream covers the lab's needs; Event Hubs' Kafka endpoint covers the one place a real Kafka protocol is wanted (OTel) | Yes |
| Apache Flink | Eventstream processor + Eventhouse update policies cover the transforms; Spark Structured Streaming is the escape hatch. Honest caveat: real loss of stateful-streaming depth | Yes, on AKS — but it would be a different lab |
| MinIO | OneLake. Slot does not exist | No |
| Nessie | OneLake + Lakehouse schemas. Branching has no equivalent | No |
| Apicurio / any schema registry | DeltaFlow handles schema evolution; Eventstream carries schema | Yes (Azure Schema Registry) |
| Trino | No query-out federation in Fabric; Warehouse cross-database T-SQL covers the in-platform case | No |
| ClickHouse | Eventhouse occupies the identical role for the identical reason | No |
| Superset | Power BI Direct Lake is strictly better here | No |
| Grafana + Prometheus + Alertmanager | Real-Time Dashboard + Activator + workspace monitoring | No |
| DuckDB | Spark for Silver; Dataflow Gen2 (Power Query) is the better XLSX reader | No |
| Iceberg v3 | Delta is OneLake-native; virtualization emits Iceberg V2, so V3 features would not survive the round trip anyway | No |
| Iceberg maintenance DAG | Becomes Delta `OPTIMIZE`/`VACUUM`; Fabric also does some automatically. Still worth one maintenance pipeline, scoped smaller | Scoped down, not removed |
| `loadtest` profile (200M+ rows) | Unchanged reasoning, plus it would now cost real money | Yes |
| Materialized Lake Views as the architecture | Fabric-only, destroys cross-lab comparability, weaker SCD2 story | **Yes — adopted as an M5 head-to-head** |
| Fabric SQL Database / Cosmos DB in Fabric as *sources* | Tempting and nearly free, but the lab's premise is a heterogeneous landscape *outside* the platform. Sources inside Fabric make the ingestion problem disappear, which is the problem being taught | Yes, as a separate OLTP-in-Fabric demo |
| Copilot / AI Skills / ML models | No stated consumer; whole KB section 08 stays unused for now | Yes |
| Full Purview deployment | Sensitivity labels alone cover the governance teaching need at M5 | Yes |
| On-premises data gateway | Serves neither Mirroring nor Eventstream CDC; sources moved to Azure instead | Only if sources must stay local |
| Reverse ETL / API serving from Gold | Unchanged from OSS Q2 — no consumer needs it | Yes |
| Profile-gated compose for the cloud layers | Cloud resources are not compose profiles. Retained only for the local parts (generator, mutator, collector) | n/a |

**20 removals** (OSS edition: 18). Nine OSS tool slots disappear outright; four new disciplines replace them.

---

## Incremental Validations

The user directed a replan with decisions delegated, so the checkpoint cadence the skill normally requires was not run interactively. What was validated, and against what:

| Section | Validated against | Outcome | Adjusted? |
|---------|-------------------|---------|-----------|
| `rcd-corp` reuse claim | Read `postgres_sink.py`, `sqlserver_sink.py`, grepped `mongodb_sink.py` / `otel_sink.py` | All connection config is env-var driven; zero-code repointing **confirmed in source**, not assumed | No — claim held |
| Insert-only finding still applies | Re-checked `if_exists="append"` and `StateMachine.run()` semantics | Holds unchanged; mutator remains mandatory | No — carried forward |
| Eventstream CDC coverage for all three DBs | Microsoft Learn Eventstream source list | Postgres, Azure SQL DB, Azure SQL MI, SQL Server-on-VM, MongoDB (GA), Cosmos DB all present. **Public reachability or vNet injection required** | **Yes — forced decision 1** (sources move to Azure) |
| Mirroring as a Debezium replacement | Learn Mirroring overview + Open Mirroring partners | Azure SQL, Azure Postgres, Cosmos NoSQL supported; Mongo via Open Mirroring | **Yes — enabled decision 2** (dual CDC path) |
| Iceberg v3 survivability | Learn OneLake Iceberg page | Virtualization is read-only and emits **V2**; V3-only features do not convert | **Yes — decision 3** switched the format to Delta on evidence, not preference |
| Lakehouse/Warehouse split | KB `medallion-fabric.md` Pattern 2, `workload-selection.md` (both 0.90) | Design matches a documented KB pattern directly | No — raised confidence to 0.90 |
| OSS open question #5 (asset bridge) | Learn Activator + OneLake events | Natively solved | **Yes — removed an open question** rather than porting it |
| KB currency | `_index.yaml` `mcp_validated: 2026-03-26` vs GA dates found | KB is stale on 7 capabilities; quick-reference has no Mirroring row | **Yes — Critical Finding 3** added, `/create-kb` escalated to prerequisite |
| Airflow Job viability and cost | Learn + roadmap + pricing reporting | GA, can trigger Fabric items, **bills on environment uptime** | **Yes — decisions 10/11**: DF pipelines primary, Airflow as M5 comparison |

**Minimum Validations:** 2 — **9 completed** (evidence-based; 6 changed the design)

---

## Proposed Repository Structure

```text
fabric-lab/
├── README.md                             # portfolio front door
├── Makefile                              # make infra|sources|mutate|deploy|test
├── compose.yaml                          # local only: generator, mutator, otel-collector
├── .env.example  .gitignore  LICENSE
├── pyproject.toml  uv.lock               # ruff, pytest, mypy
├── .github/workflows/{ci.yml,fabric-deploy.yml,terraform-plan.yml}
│
├── infra/                                # ── NEW: Azure IaC (oss-lab had none)
│   ├── terraform/{main,providers,sources,network,identity,fabric}.tf
│   ├── terraform/envs/{dev,test,prod}.tfvars
│   └── modules/{postgres-flex,azure-sql,cosmos-mongo,eventhubs,adls,fabric-workspace}/
│
├── platform/                             # ── BY RUNTIME LAYER (axis ported from OSS)
│   ├── 0-sources/
│   │   ├── postgres/{wal_level.md,01_publication.sql,02_replica_identity.sql}
│   │   ├── azuresql/{01_enable_cdc.sql,02_enable_cdc_tables.sql}
│   │   ├── cosmos-mongo/01_change_streams.md
│   │   ├── otel-collector/config.yaml    # rcd-corp config + Event Hubs kafka exporter
│   │   └── generator/{Dockerfile,entrypoint.sh}
│   ├── 1-onelake/
│   │   ├── lakehouse/{bronze,silver}/definition/   # Fabric item definitions
│   │   ├── warehouse/gold/definition/
│   │   ├── shortcuts/{adls_landing,mirrored_azuresql}.json
│   │   └── bootstrap/{schemas.sql,maintenance.sql}
│   ├── 2-orchestration/
│   │   ├── pipelines/definition/         # Data Factory pipeline items
│   │   ├── activator/{bronze_landed.json,pipeline_failed.json}
│   │   └── airflow/                     # M5 alternative
│   ├── 3-streaming/                      # always-on data plane. nothing orchestrates it.
│   │   ├── eventstream/{cdc_postgres,cdc_mongodb,otel_signals}/definition/
│   │   ├── eventhouse/{definition,update_policies/,retention.kql}
│   │   └── mirroring/azuresql/definition/
│   ├── 4-serving/
│   │   ├── powerbi/{semantic_model/,reports/}
│   │   └── realtime_dashboard/{realtime-ops,pipeline-health}.json
│   └── 5-governance/{rls,cls,masking,labels}/        # M5
│
├── workspaces/                           # ── fabric-cicd promotion
│   ├── parameter.yml                     # per-environment substitutions
│   └── {dev,test,prod}/workspace.yml
│
├── pipelines/                            # ── BY SOURCE (axis ported from OSS)
│   ├── README.md                         #    which paths are orchestrated, and which are not
│   ├── mirror_azuresql/                  # declarative zero-ETL. NO orchestration.
│   │   ├── README.md  pipeline.yml  schema.yml  mirroring.json
│   ├── cdc_postgres/                     # Eventstream CDC. NO orchestration.
│   │   ├── README.md  pipeline.yml  schema.yml  eventstream.json
│   ├── cdc_mongodb/                      # identical shape, 13 collections
│   ├── otel_signals/                     # identical shape + eventhouse policies
│   ├── files_parquet/                    # scheduled → HAS a DF pipeline
│   │   └── README.md  pipeline.yml  schema.yml  pipeline.json
│   ├── files_csv/  files_xlsx/           # xlsx: discovery full_refresh, Dataflow Gen2
│   └── _platform/
│       ├── maintenance.json              # OPTIMIZE / VACUUM across Delta tables
│       └── warehouse.json                # dbt job, Activator-triggered
│
├── notebooks/                            # ── Spark: Bronze → Silver
│   ├── silver_merge.py                   # ONE parameterised notebook, spec-driven
│   ├── silver_scd2.py
│   └── bronze_files.py
│
├── libs/fablab/                          # ── ALL real Python lives here
│   └── src/fablab/
│       ├── config.py  contracts.py  observability.py
│       ├── ingest/{discover,files,delta}.py
│       ├── silver/{merge,scd2,changetype}.py
│       ├── mutate/{lifecycles,runner}.py        # ported near-verbatim from osslab
│       ├── fabric_api/{client,items,deploy}.py  # REST + fabric-cicd helpers
│       └── lakehouse/{maintenance,schemas}.py
│
├── services/mutator/{Dockerfile,entrypoint.sh,README.md}
│
├── warehouse/                            # ── dbt-fabric (ported, adapter swapped)
│   ├── dbt_project.yml  profiles.yml  packages.yml
│   ├── models/sources/bronze_{azuresql,postgres,mongodb,files}.yml
│   ├── models/gold/{sales,finance,manufacturing,support,social,cross_system}/
│   ├── snapshots/scd_{customers,orders,tickets}.sql
│   ├── macros/{cdc_latest,fabric_table,generate_schema_name}.sql
│   └── tests/{assert_no_orphan_order_items,assert_scd2_no_overlap}.sql
│
├── tests/
│   ├── unit/{test_discover,test_changetype,test_pipeline_spec,test_lifecycles}.py
│   ├── contracts/{test_schema_matches_rcd_docs,test_every_source_has_a_pipeline,
│   │               test_no_orchestration_for_streaming_paths}.py
│   ├── integration/{test_mirroring,test_cdc_postgres,test_files_parquet,
│   │                test_crossdb_join}.py
│   └── e2e/test_spine.py                 # mutate → CDC → bronze → SCD2 → gold → report
│
└── docs/
    ├── ARCHITECTURE.md  RUNBOOK.md  TEACHING.md  TOOL_EVALUATION.md
    ├── COST.md                           # NEW — CU model, pause/resume, per-milestone bill
    ├── OSS_VS_FABRIC.md                  # NEW — ported / improved / genuinely lost
    ├── decisions/001..018-*.md           # ADRs incl. 002-dual-cdc-path,
    │                                     #   007-no-federation, 008-no-data-branching
    └── diagrams/
```

**Scale estimate:** ~230 planned files — ~50 Python, ~35 SQL/KQL, ~45 JSON item definitions, ~25 Terraform, ~30 YAML, ~30 Markdown, remainder Dockerfiles/shell. ~95 land in M1.

### What survives from the OSS structure, and what is new

| OSS element | Fate |
|---|---|
| Hybrid layer+source axis | **Ported intact** — `platform/N-*/` by layer, `pipelines/` by source |
| Thin spec + fat package | **Ported** — `libs/fablab`, one parameterised Silver notebook, per-source difference in `pipeline.yml` |
| "No orchestration for streaming paths", enforced by contract test | **Ported and widened** to cover `mirror_*` as well as `cdc_*`/`otel_*` |
| `warehouse/` dbt project | **Ported**, adapter swapped to `dbt-fabric`; `silver/stg/` moves to parameterised Spark |
| `services/mutator` | **Ported near-verbatim** |
| `tests/contracts/` discipline | **Ported**, incl. schema-drift-vs-`rcd-corp` test |
| `compose.yaml` profiles | **Reduced** to the local-only services |
| `infra/`, `workspaces/`, `docs/COST.md`, `docs/OSS_VS_FABRIC.md`, `platform/5-governance/` | **New** |

---

## Proposed Milestones

| Milestone | Contents | New capability proven |
|---|---|---|
| **M1 (MVP)** | Terraform for Azure SQL DB + ADLS + identity; generator + mutator running; **Mirroring** → Bronze; Parquet → shortcut + Copy → Bronze; Silver Spark notebook (`MERGE` + SCD2); Gold Warehouse via dbt-fabric; Power BI Direct Lake report; DF pipeline + Activator trigger; Git integration + one deployment pipeline | The full spine, zero-ETL CDC, and CI/CD from day one |
| **M2** | Azure Postgres Flex + Cosmos-for-Mongo in Terraform; **Eventstream CDC** for both; their Silver specs | Second CDC paradigm live → the in-lab comparison becomes real |
| **M3** | OTel → Event Hubs → Eventstream → **Eventhouse**; Real-Time Dashboard; Activator alerting | The seconds-fresh serving engine and the two-engine split |
| **M4** | CSV + XLSX via Dataflow Gen2 / Copy job; full 7-pipeline inventory | Low-code ingestion; the XLSX case Power Query handles best |
| **M5** | Governance (RLS/CLS/masking/labels); **MLV head-to-head** on one Gold mart; **Airflow Job** orchestration alternative; 3-environment `fabric-cicd` promotion; `OSS_VS_FABRIC.md` | The four disciplines the OSS lab could not teach |

Same vertical-slice philosophy as the OSS edition: M1 proves the whole spine with the fewest parts, and later milestones repeat proven patterns rather than adding new risk. The one change is that **CI/CD moves into M1** — on a platform where items are deployable artifacts, retrofitting promotion later is harder than starting with it.

---

## Suggested Requirements for /define

### Problem Statement (Draft)

Rebuild the RCD Corp data lab on Microsoft Fabric and Azure PaaS: ingest seven heterogeneous source systems through one pipeline each — two different CDC paradigms for the three databases, streaming for the OTel signals, batch for the three file feeds — into a medallion-architecture Delta lakehouse on OneLake, serving Power BI marts over Direct Lake, cross-database T-SQL over mirrored sources, and a seconds-fresh Real-Time Dashboard over an Eventhouse; provisioned by Terraform and promoted dev→test→prod by `fabric-cicd`, with the whole thing diffable against the OSS edition of the same lab.

### Target Users (Draft)

| User | Pain point |
|------|------------|
| Lorenzo (portfolio) | Owns an OSS lakehouse artifact but nothing demonstrating managed-platform delivery — Fabric competence, zero-ETL, governance, CI/CD, capacity engineering |
| Lorenzo (practitioner) | No reusable Fabric reference architecture to lift into client or employer work |
| Lorenzo (learner) | Mirroring vs Eventstream CDC, Direct Lake, Eventhouse update policies, CU/throttling behaviour and `fabric-cicd` need hands-on operation, not reading |
| Students / team (teaching) | Fabric is usually taught feature-by-feature; no runnable stack shows one source landscape through every ingestion option with the trade-offs stated |
| Reviewer / recruiter | Cannot evaluate platform judgement from a single-platform portfolio — the OSS↔Fabric comparison is the evidence of judgement |

### Success Criteria (Draft)

Ported from the OSS edition where the requirement is platform-independent; **restated** where Fabric differs; **new** where Fabric adds scope.

- [ ] All seven pipelines land data in Bronze, one pipeline directory per source system *(ported)*
- [ ] **Two CDC paradigms are both live and documented** — Mirroring for Azure SQL DB, Eventstream CDC for Postgres and Mongo *(new)*
- [ ] CDC emits update and delete rows, not just inserts, driven by the mutator service *(ported)*
- [ ] Silver implements SCD Type 2 over CDC updates, verified by `assert_scd2_no_overlap` *(ported verbatim)*
- [ ] A Gold mart joins Azure-SQL-sourced and Postgres-sourced entities that share no upstream table *(ported)*
- [ ] **A single T-SQL query joins Gold with a mirrored database seconds behind its Azure SQL source, with no copy pipeline** *(restated — replaces the Trino federation criterion)*
- [ ] Real-Time Dashboard shows Eventhouse data under 10 seconds behind source *(ported, engine swapped)*
- [ ] Power BI serves at least one Direct Lake dashboard from Gold *(ported, tool swapped)*
- [ ] The streaming and Mirroring paths run end to end with every Data Factory pipeline disabled, proving data plane and control plane are separate *(ported)*
- [ ] No Data Factory pipeline orchestrates any `mirror_*`, `cdc_*` or `otel_*` path, asserted by a contract test *(ported, widened)*
- [ ] `pipelines/` contains no business logic — only specs and item definitions *(ported)*
- [ ] Streaming liveness and freshness alert from Activator, not from a scheduled pipeline *(ported, tool swapped)*
- [ ] Contract tests fail loudly when `pipelines/*/schema.yml` drifts from `rcd-corp/docs/sources/` *(ported verbatim)*
- [ ] **The entire Azure estate is provisioned from Terraform with no portal steps** *(new)*
- [ ] **Workspace items deploy dev→test→prod via `fabric-cicd` with environment-parameterised connections** *(new)*
- [ ] **RLS, CLS and dynamic data masking are enforced on at least one Gold table and proven by a test** *(new)*
- [ ] **`docs/COST.md` states the measured CU cost per milestone, and the capacity can be paused and resumed without data loss** *(new — replaces the OSS 15 GB RAM budget criterion)*
- [ ] **`docs/OSS_VS_FABRIC.md` records, per slot, what ported, what improved and what was genuinely lost** *(new)*
- [ ] `rcd-corp` remains unmodified; repointing is configuration only *(ported)*

### Constraints Identified

- Microsoft Fabric capacity required; **cost is a continuous flow, not a fixed ceiling** — the inverse of the OSS lab's RAM budget
- Source databases must be reachable by Eventstream CDC: public endpoint with firewall rules, or connector vNet injection
- One dbt run binds one adapter — Lakehouse and Warehouse models cannot share a run
- DeltaFlow and some Mirroring extended capabilities are **preview**; a GA fallback is required wherever preview is unacceptable
- OneLake Iceberg virtualization is read-only and emits V2 metadata — no Iceberg V3 features
- Delta→Iceberg conversion needs Parquet data files and fewer than 5,000 commits, so streaming writes require compaction
- Cosmos DB Mirroring is NoSQL-API-only; MongoDB needs Eventstream CDC or Open Mirroring
- Spark on F2 is a documented KB pitfall — the Silver notebooks set the capacity floor
- Airflow Job bills on environment uptime, not per DAG run
- The `rcd-corp` **repository** must remain unmodified; `fabric-lab` owns the Azure source infrastructure
- Sources are insert-only; mutation must still be introduced by the lab itself
- `rcd-data generate` does `DROP` + recreate, which conflicts with active CDC capture
- Must satisfy four purposes simultaneously: portfolio, reference architecture, learning, teaching
- **KB `microsoft-fabric` is stale on 7 capabilities central to this design**

### Out of Scope (Confirmed)

- Self-hosted Debezium, Kafka, Flink, Trino, ClickHouse, MinIO, Nessie, Apicurio, Superset, Grafana, DuckDB
- Apache Iceberg as the write format
- True query-out federation to live external systems
- Git-like data branching / Nessie-style write-audit-publish
- The `loadtest` profile and its chunked tables
- Fabric SQL Database and Cosmos DB in Fabric **as sources** for this lab
- Copilot, AI Skills, ML models and the whole KB section 08
- Full Microsoft Purview deployment beyond sensitivity labels
- On-premises data gateway
- Reverse ETL and API serving from Gold
- Materialized Lake Views as the primary transformation engine *(adopted only as an M5 comparison)*

### Open Questions for /design

1. **Capacity SKU and lifecycle.** F2 is too small for the Silver Spark notebooks per the KB pitfall; F16+ is comfortable but costs more. Trial-vs-paid also decides whether the lab has an expiry date. Affects whether Spark-for-Silver survives decision 5.
2. **DeltaFlow preview exposure.** If preview is unacceptable for the Postgres path, the fallback is Mirroring for Postgres too — which weakens the dual-paradigm comparison. Decide before M2.
3. **Silver spec granularity.** One parameterised notebook driven by metadata, versus a notebook per source system. Decision 14 says parameterised; confirm before M2 multiplies it across 38 tables.
4. **Where `cross_system` Gold lives.** The flagship mart proves the Azure-SQL/Postgres split was worth simulating. As a dbt model in Gold, or as the cross-database-join demo against the mirrored source — possibly both, which may make it two artifacts.
5. **Seven KB gaps.** Mirroring, Eventstream/DeltaFlow, MLV, Activator, `fabric-cicd` pattern, dbt-on-Fabric, Fabric Terraform provider. Run `/create-kb` before Phase 3 — more urgent than the OSS edition's gaps because the KB is *stale*, not merely silent, so agents will otherwise ground on outdated guidance.
6. **Fabric Terraform provider maturity.** Workspace and capacity coverage versus falling back to `fabric-cicd` plus REST for item-level provisioning. Affects how much of `infra/` is Terraform and how much is Python.
7. **Mongo mirroring path.** Eventstream MongoDB CDC (GA, chosen) versus Open Mirroring (richer Delta landing, more to build). Current choice is Eventstream for consistency with the Postgres path.
8. **Cross-lab parity.** How strictly should Gold marts and dbt model names match `oss-lab` and `databricks-lab`? Strict parity makes `OSS_VS_FABRIC.md` sharp but constrains each platform's idioms.

---

## Confirmation Required

The skill's quality gate has three items that only the user can close, and the instruction to replan with decisions delegated means they are legitimately open rather than overlooked:

| Gate item | State |
|---|---|
| Minimum 3 discovery questions asked and answered | ⚠️ **Resolved from evidence, not asked.** 11 questions answered from the predecessor document, Microsoft Learn and the KB |
| Sample data question asked | ✅ Inventory built from verified sources and read source code |
| At least 2 approaches explored with trade-offs | ✅ 3 approaches, plus a 23-slot tool evaluation |
| **User explicitly confirmed the selected approach** | ✅ **Delegated approval** — user directed continuation 2026-12-03 without per-decision review |
| YAGNI applied | ✅ 20 removals documented |
| Minimum 2 incremental validations | ⚠️ **9 completed against evidence**, none interactively |
| KB domains identified | ✅ 16 domains, 7 gaps |
| Draft requirements ready | ✅ 19 success criteria, constraints, out-of-scope, 8 open questions |

**Resolved by directed continuation (2026-12-03).** The user declined per-decision review twice and then directed continuation, so the three items below were taken as delegated rather than asked:

1. **Approach A** is the shape (vs B's faithful transplant or C's minimal build). — *taken as approved*
2. **Fabric-centric reading** of "using Azure services" (vs Synapse/ADF-centric with Fabric only for BI). — *assumption stands; this is the one reversal that would change the approach*
3. **The two restatements** — Trino federation becomes the mirrored cross-database join (decision 7), and Nessie's data branching has no equivalent (decision 8). — *taken as accepted*

Status advanced to `Ready for Define`. All three remain reversible: raising any of them triggers `/iterate` on this document rather than a restart, since none changes the problem, the users or the source landscape.

---

## Session Summary

| Metric | Value |
|--------|-------|
| Questions Resolved | 11 (evidence-based) |
| Approaches Explored | 3 architectural + 23-slot tool evaluation |
| Features Removed (YAGNI) | 20 |
| Validations Completed | 9 — **6 changed the design** |
| KB Domains Identified | 16 (+7 gaps, all from KB staleness) |
| Platform Facts Verified Against Learn | 8 |
| Pipelines Scoped | 7 (2 in MVP) |
| Planned Files | ~230 (~95 in M1) |
| Critical Findings | 3 (insert-only sources persist; binding constraint inverts from ceiling to flow; KB stale where design is newest) |
| OSS Decisions That Survived | 6 of 16 (two serving engines; control≠data plane; mutator; thin-spec/fat-package; hybrid layout; rcd-corp unmodified) |
| OSS Decisions That Broke | 4 (Iceberg format; Trino federation; Nessie branching; lab-owned containers) |
| OSS Open Questions Closed By The Platform | 1 (#5, the Bronze asset-trigger bridge → Activator) |
| New Disciplines Added | 4 (IaC, CI/CD, governance, capacity/cost engineering) |

---

## Next Step

**Ready for:** `/design .claude/sdd/features/DEFINE_FABRIC_LAKEHOUSE_LAB.md`

> Define complete: [DEFINE_FABRIC_LAKEHOUSE_LAB.md](./DEFINE_FABRIC_LAKEHOUSE_LAB.md) — clarity 14/15.
> Phase 1 grounding changed two things in this document's assumptions: M1's SCD2 rests on a single lifecycle-backed table (`production_runs`), and `production_runs` carries two documented cross-engine FKs that make an earlier flagship mart possible. Both are recorded as DEFINE open questions 2 and 5.
