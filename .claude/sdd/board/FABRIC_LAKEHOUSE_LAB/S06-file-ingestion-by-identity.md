---
id: S06
feature: FABRIC_LAKEHOUSE_LAB
title: "Ingest ADLS files keyed on file identity, not a timestamp watermark"
status: backlog
depends_on: [S01, S02]
agent: spark-engineer
files: [libs/fablab/src/fablab/ingest/, platform/1-onelake/bootstrap/ingest_control.sql, notebooks/bronze_files.py]
updated: 2026-12-04
---

## Description

The batch branch, independent of Mirroring and landable in parallel with S04/S05. Tracks which
files have been ingested rather than a high-water timestamp, because `web_sessions` has no
timestamp column and a watermark cannot detect `rcd-corp` rewriting `data.parquet` in place
(ADR-6). Delivers AT-009, AT-010, AT-015. Prerequisite for S08.

## Actual Plan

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

## Architecture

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

## Acceptance Criteria

- [ ] Re-running ingestion with no new files ingests **0** rows and appends **0** control entries
- [ ] A `data.parquet` rewritten in place (same path, new size/mtime) **is** re-ingested — the case a watermark misses (AT-010)
- [ ] `web_sessions` uses `session_id` as its PK via the spec override, not an inferred key
- [ ] Every Bronze file table carries `_ingested_at`, `_run_id`, `_source_path`
- [ ] `test_schema_matches_rcd_docs.py` fails if `rcd-corp/docs/sources/parquet.md` drifts from `schema.yml` (AT-011)
- [ ] `test_every_source_has_a_pipeline.py` fails if a source in `routing.py` has no `pipeline.yml`
- [ ] No timestamp watermark appears anywhere in `fablab.ingest`
- [ ] Ingestion is re-runnable after a mid-run failure without duplicating rows
