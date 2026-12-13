# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository state

This repository is a **directory skeleton with no code in it yet**. `git ls-files` returns
`PRD.md`, `.gitignore`, and 34 `.gitkeep` markers. There is no build system, no test
runner, no linter, and no CI workflow — if you are asked to run tests or a build, there is
nothing to run, and the honest answer is to say so and offer to create it.

[PRD.md](PRD.md) (1594 lines) is the authoritative specification: the RCD Unified Data
Platform on Microsoft Fabric, Medallion architecture over OneLake, 55 source datasets, and
a separate real-time path for OpenTelemetry telemetry. Read the section you are working in
before writing anything — the PRD is specific about grain, strategies and constraints, and
guessing contradicts it.

## Never commit

**Do not run `git commit` or `git push` in this repository.** Finish the work, leave it in
the working tree, report what changed, and stop. The user commits their own work. This
holds even when a task is clearly complete and even when an attribution reminder describes
commit-message format. Only commit if the user asks in that same message; approval does
not carry across turns.

## The two-zone layout, and why it exists

This is the one piece of architecture that is not discoverable from the files, because the
files that explained it were deliberately stripped. Do not reorganize the repository
without understanding it.

```
fabric/      MACHINE-OWNED. Fabric's Git integration writes here. Never hand-edit.
  bronze/    <- sync target of RCD_BRONZE_DEV
  silver/    <- RCD_SILVER_DEV
  gold/      <- RCD_GOLD_DEV
  bi/        <- RCD_BI_DEV

platform/    HUMAN-OWNED source. Fabric never writes here.
  ingestion/ bronze/ silver/ gold/ realtime/
  semantic-models/ reports/ ontology/ observability/

deploy/           fabric-cicd parameterization and promotion
infrastructure/   environments/, connections/ — gateway, capacity, networking
tests/ docs/ .github/workflows/
```

Fabric's Git integration binds **one workspace to one branch and one folder**, and writes
each item as a `<ItemName>.<ItemType>/` directory containing a `.platform` file. It cannot
be told to put a notebook in `platform/bronze/`. Mixing hand-authored files into the
synced tree is what makes Fabric repositories rot: a sync overwrites the edit, or the edit
blocks the sync.

Hence the split. Several workspaces *can* share one branch at different folders, which is
what makes the monorepo work.

**The rule:** a Fabric item (notebook, pipeline, semantic model, report, Eventstream)
belongs in `fabric/`. The modules it imports, the SQL it executes and the config it reads
belong in `platform/`. When a rule appears in both, `platform/` is authoritative and the
item is the defect. A notebook should be a few cells of orchestration calling a
`platform/` module, not hundreds of lines of inlined logic.

Fabric limits paths to 250 characters and folder depth to 10 levels, and appends its own
nesting below `fabric/<ws>/` — keep workspace folder names to one short word.

## Branch and deployment model

| Branch | Git-connected | Role |
|---|---|---|
| `dev` | the four `RCD_*_DEV` workspaces | Source of truth; items are committed *from* the workspace |
| `qa` | none | Record of what is deployed to QA |
| `prd` | none | Record of what is in production |

QA and production workspaces have no Git connection. They are deployed to by
[`fabric-cicd`](https://github.com/microsoft/fabric-cicd) over the Fabric REST API, with
environment values substituted from `deploy/parameter.yml`. A workspace is never written
to by two masters. Promotion is artifact-only: connections, credentials and schedules are
rebound per environment at deploy time.

## Layer responsibilities

| Layer | Technology | Rule that is easy to violate |
|---|---|---|
| Bronze | Lakehouse | Preserve source values; **no business transformation**. Every table carries eight ingestion-metadata columns prefixed `_` (`_source_system`, `_ingestion_timestamp`, `_batch_id`, `_record_hash`, …). The `_` prefix is reserved for platform metadata. MongoDB documents keep their nested structure. |
| Silver | Lakehouse | Standardization and cross-source reconciliation. Canonical entities carry `<entity>_sk` plus *every* original source id, with `matching_rule` and `matching_confidence`. **Email matching alone is never sufficient proof of identity.** |
| Gold | Warehouse (T-SQL) | **Every fact table declares its grain in a header comment before any column.** Fabric Warehouse does not enforce primary or foreign keys — declared keys are documentation, so they must be asserted in `tests/`. Reserved dimension members: `0` unknown, `-1` inferred. |
| Semantic | Power BI + TMDL | Explicit measures only; no implicit aggregation. A measure's name and definition must match its `platform/ontology/metrics/` entry character for character. |

Ingestion is **metadata-driven**: one reusable child pipeline per source *type*, never one
per table. A new table is onboarded by adding a row to the ingestion registry
(`platform/ingestion/metadata/ingestion_config.csv`), not by copying a pipeline. The
registry covers all 55 datasets; watermarks are owned by pipelines at runtime and are
never seeded from the CSV.

Telemetry (6 OTel datasets) is an **independent** path: it does not use the ingestion
control table and does not run on the 15-minute batch schedule. The collector exports to
Fabric *and* to the existing Loki/Tempo/Prometheus stack in parallel; never extract
telemetry from those stores when the collector can export it directly.

The business ontology is the authority on what a term means; code implements it. A DAX
measure that disagrees with its ontology definition is a bug in the measure.

## Ten decisions are still open

PRD §20 lists ten unresolved architectural decisions. Three were pre-committed by the
scaffold and are reversible: one enterprise Warehouse with domain schemas (§20.3), GitHub
Actions (§20.4), and watermark-based incremental loading for all relational sources
(§20.2, the CDC fallback). Also unresolved: gateway choice, capacity SKU, streaming
transport, telemetry retention, and all freshness/retention SLAs.

Do not silently resolve one of these by writing code that assumes an answer. State the
assumption, or ask.

Values that are deliberately empty — workspace ids, `capacity.sku`, retention days,
freshness SLA thresholds — are blocked on those decisions. A guessed SLA produces alerts
people learn to ignore.

## Validation that existed and was removed

Two dependency-free Python checks were written and then stripped with everything else. If
reinstating validation, they are worth rebuilding:

- **Registry validator** — asserts the 55-dataset inventory per source type, column
  contract, enumerations, uniqueness of `(source_system, source_database, source_schema,
  source_object)` and `target_path`, that `incremental` implies a watermark column, that
  `streaming` implies `target_layer = eventhouse`, that `last_watermark` is empty in source
  control, and that no row contains a credential or endpoint.
- **Link checker** — resolves every relative markdown link; a restructure breaks dozens
  silently.

Both ran as `python3 <script>` with no dependencies, which is why they could gate every
pull request without Fabric capacity or credentials. Keep that property: structural checks
must never require production credentials or a Fabric connection. Data tests (quality,
reconciliation, RLS) belong after QA deployment, not in CI.

RLS must be tested with **actual consumer identities** — workspace admins, members and
contributors are not filtered by semantic model RLS, so a test run under an elevated
account proves nothing.
