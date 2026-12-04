---
id: S10
feature: FABRIC_LAKEHOUSE_LAB
title: "Direct Lake serving, the reader docs, and the end-to-end spine test"
status: backlog
depends_on: [S08, S09]
agent: fabric-architect
files: [platform/4-serving/powerbi/, docs/, tests/e2e/test_spine.py]
updated: 2026-12-04
---

## Description

Makes the lab legible and provable: a Direct Lake semantic model and report over Gold, the
reader-facing documentation including the cost model, and the single e2e test that walks the whole
spine. Lands last because the spine test depends on every path being live.

## Actual Plan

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

## Architecture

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

## Acceptance Criteria

- [ ] Direct Lake report renders from `wh_gold` with no import refresh
- [ ] Semantic model uses an identity mode that preserves shortcut passthrough
- [ ] `docs/COST.md` states the CDF charge, that pausing shifts cost into storage, and that stop/start reseeds
- [ ] `docs/RUNBOOK.md` boot order puts `enable_cdf.py` **before** the mutator
- [ ] `docs/ARCHITECTURE.md` states merge-in-place, CDC/Mirroring exclusivity, and the scheduled Silver trigger
- [ ] `test_spine.py` asserts a non-empty CDF read **before** asserting on versions
- [ ] AT-014 case **pauses** the capacity (not stop/start) and asserts 0 lost, 0 duplicate PKs, **and no reseed**
- [ ] All five spine steps pass against a live F4 capacity
- [ ] `docs/OSS_VS_FABRIC.md` exists as a stub with the per-slot table skeleton
