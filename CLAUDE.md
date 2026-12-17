# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository state

This repository is mostly a **directory skeleton**. Besides the documents, it holds the
ingestion registry and its validator
(`python3 tests/ingestion/validate_registry.py`), which `.github/workflows/validate.yml` runs
on pull requests. There is no build system, linter or deployment workflow — if you are asked to run a build, there is nothing to run, and the honest answer is
to say so and offer to create it.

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

## Repository layout

```
fabric/          everything that is deployed; hand-written
  bronze/ silver/ gold/ bi/ realtime/     items and their code, by layer
  ingestion/ contracts/ ontology/ observability/     shared files
deploy/          deployment script and pipeline support
infrastructure/  environments/, connections/ — gateway, capacity, networking
tests/ docs/ .github/workflows/
```

No workspace is connected to Git. All environments, DEV included, are deployed by CI/CD, so
portal edits are lost at the next deployment (ADR 0008).

A Fabric item is a `<ItemName>.<ItemType>/` directory containing a `.platform` file. Other
files may sit beside items: fabric-cicd ignores them. Keep notebooks to a few cells of
orchestration calling shared modules, not hundreds of lines of inlined logic.

Fabric limits paths to 250 characters and folder depth to 10 levels — keep folder names short.

## Branch and deployment model

| Environment | Deploys when | From |
|---|---|---|
| `RCD_DEV` | a merge into `dev`, or a developer runs the script | `dev`, or a working copy |
| `RCD_QA` | a merge into `main` | `main` |
| `RCD_PRD` | started manually | the same commit QA received |

No workspace has a Git connection. All are deployed to by
[`fabric-cicd`](https://github.com/microsoft/fabric-cicd) over the Fabric REST API, with
environment values substituted from `fabric/parameter.yml`. Promotion is artifact-only:
connections, credentials and schedules are rebound per environment at deploy time.

## Layer responsibilities

| Layer | Technology | Rule that is easy to violate |
|---|---|---|
| Bronze | Lakehouse | Preserve source values; **no business transformation**. Append only; a rerun replaces only its own batch. Batch tables carry eight ingestion-metadata columns prefixed `_` (`_source_system`, `_ingestion_timestamp`, `_batch_id`, `_record_hash`, …); telemetry needs only `_source_system`, `_ingestion_timestamp` and the payload. The `_` prefix is reserved for platform metadata. Database tables keep source types; MongoDB documents are kept whole as JSON strings. |
| Silver | Lakehouse | Standardization and cross-source reconciliation. Matched entities have an `<entity>` table and an `<entity>_xref` table holding *every* original source id, `<entity>_sk`, `matching_rule` and `matching_confidence`. Fixed matching rules only; surrogate keys must survive a rebuild. **Email matching alone is never sufficient proof of identity.** |
| Gold | Warehouse (T-SQL) | **Every fact table declares its grain in a header comment before any column.** Fabric Warehouse does not enforce primary or foreign keys — declared keys are documentation, so they must be asserted in `tests/`. Dimension member `0` is unknown; an inferred (late-arriving) member gets its own row with `is_inferred`. |
| Semantic | Power BI + TMDL | Explicit measures only; no implicit aggregation. TMDL lives in `fabric/bi/`. A measure's name and description must match its `fabric/ontology/metrics/` entry character for character. |

Ingestion is **metadata-driven**: one reusable child pipeline per source *type*, never one
per table. A new table is onboarded by adding a row to the ingestion registry
(`fabric/ingestion/metadata/ingestion_config.csv`), not by copying a pipeline. The
registry covers all 55 datasets; watermarks are owned by pipelines at runtime, in
`table_watermarks` in the `RCD_OPERATIONS` Fabric SQL database, and are never in the CSV.

Telemetry (6 OTel datasets) is an **independent** path: it does not use the ingestion
control table and does not run on the 15-minute batch schedule. The collector exports to
Fabric *and* to the existing Loki/Tempo/Prometheus stack in parallel; never extract
telemetry from those stores when the collector can export it directly.

The business ontology is the authority on what a term means; code implements it. A DAX
measure that disagrees with its ontology definition is a bug in the measure.

## Open decisions

PRD §20 lists ten architectural decisions. Settled:

| §20 | ADR | Decision |
|---|---|---|
| 1 | 0012 | On-premises data gateway |
| 2 | 0013 | Pipelines; full loads for dimensions, date-based incremental loads for facts |
| 3 | 0014 | One Warehouse with domain schemas |
| 4 | 0015 | GitHub Actions |
| 5 | 0016 | Vertical slices, Sales first |
| 6 | 0017 | Collector to Eventstream over Kafka |
| 7 | 0018 | Telemetry kept 30 days in Eventhouse; 90 days or 1 year in Lakehouse |
| 8 | 0019 | One Real-Time Dashboard first; alerts and Power BI later |
| 10 | 0021 | Retention from `rcd-corp`'s policy; lab freshness and recovery targets |

Still open: the paid capacity SKU (§20.9; building on a Fabric trial for now, ADR 0020).

Do not silently resolve one of these by writing code that assumes an answer. State the
assumption, or ask.

Values that are deliberately empty — workspace ids, `capacity.sku` — are blocked on those
decisions. A guessed SLA produces alerts
people learn to ignore.

## Structural validation

- **Registry validator** (`tests/ingestion/validate_registry.py`) — asserts the 55-dataset
  inventory per source type, column contract, enumerations, uniqueness of `(source_system,
  source_database, source_schema, source_object)` and `target_path`, that active `incremental`
  rows have a watermark column, that `streaming` implies `target_layer = eventhouse`, and that
  no row contains a credential or endpoint.
- **Link checker** (removed, not yet rebuilt) — resolves every relative markdown link; a
  restructure breaks dozens silently.

Both run as `python3 <script>` with no dependencies, so they can gate every
pull request without Fabric capacity or credentials. Keep that property: structural checks
must never require production credentials or a Fabric connection. Data tests (quality,
reconciliation, RLS) belong after QA deployment, not in CI.

RLS must be tested with **actual consumer identities** — workspace admins, members and
contributors are not filtered by semantic model RLS, so a test run under an elevated
account proves nothing.
