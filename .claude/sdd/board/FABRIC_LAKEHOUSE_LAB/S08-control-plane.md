---
id: S08
feature: FABRIC_LAKEHOUSE_LAB
title: "Control plane: three pipelines, two Activator rules, and a scheduled Silver"
status: backlog
depends_on: [S06, S07]
agent: fabric-pipeline-developer
files: [platform/2-orchestration/pipelines/, platform/2-orchestration/activator/, libs/fablab/src/fablab/lakehouse/maintenance.py]
updated: 2026-12-04
---

## Description

Builds the orchestration layer and — just as importantly — proves what it does **not** own.
Data Factory gets exactly three pipelines; neither CDC path appears in any of them. Delivers AT-006
and AT-012. Carries v1.1's most behavioural correction: Silver on the Mirroring path runs on a
**schedule**, because shortcut-backed data emits no OneLake events (ADR-3).

## Actual Plan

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

## Architecture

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

## Acceptance Criteria

- [ ] Exactly **three** pipeline definitions exist; no fourth appears
- [ ] **0** pipeline activities reference `mirror_*`, `cdc_*` or `otel_*`, asserted by `test_no_orchestration_for_streaming_paths.py` (AT-012)
- [ ] With **every** Data Factory pipeline disabled, rows still arrive in Bronze from the Mirroring path (AT-006)
- [ ] Silver on the Mirroring path is triggered by a 15-minute schedule, not an Activator rule
- [ ] `files_landed.json` subscribes only to file-path events; it does not attempt to watch mirrored tables
- [ ] `maintenance.py` never emits `CLUSTER BY`: `grep -r 'CLUSTER BY' libs/` returns nothing
- [ ] `optimize(..., streaming=True)` suppresses V-ORDER; `streaming=False` applies it (ADR-8)
- [ ] `platform/2-orchestration/README.md` states what the control plane excludes and why
