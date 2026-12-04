---
id: S01
feature: FABRIC_LAKEHOUSE_LAB
title: "Repo scaffold, fablab spec core, and the decision log of record"
status: ready
depends_on: []
agent: python-developer
files: [pyproject.toml, Makefile, libs/fablab/src/fablab/contracts.py, docs/decisions/]
updated: 2026-12-04
---

## Description

Creates the repository skeleton, the installable `fablab` package, the pydantic spec models every
later story imports, and materialises DESIGN's 18 inline ADRs into `docs/decisions/` as the
decision log of record. **This is the foundation — no other story can land before it merges**,
because S02–S10 all either import `fablab.contracts` or cite an ADR file by path.

> **Greenfield note.** The working tree contains only `.claude/`. Every file in every story is
> `Create`, so plan steps cite exact paths and exact signatures, never line ranges — there are no
> lines to cite yet. Signatures below are **normative**: later stories are written against them.

## Actual Plan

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
   `.claude/sdd/features/DESIGN_FABRIC_LAKEHOUSE_LAB.md` (`## Key Decisions`, line 130) into
   `docs/decisions/001-*.md` … `018-*.md`, one per ADR, preserving Status / Date / Confidence /
   Context / Choice / Rationale / Alternatives Rejected / Consequences verbatim. ADRs 11–18 carry
   the v1.1 corrections and must not be dropped (manifest rows 13–22 and 122–129).
10. `docs/decisions/README.md` — index table: number, title, status, the ADR it supersedes if any.

**Open question flag:** Open Question #4 (Silver spec granularity — one parameterised notebook vs
one per source) is settled as *parameterised* by ADR-5, and `PipelineSpec` encodes that choice.
DEFINE still says "confirm before M2". Proceeding with parameterised; confirm at `/define` before
M2 multiplies specs across 38 tables.

## Architecture

```text
pyproject.toml ── ruff/pytest/mypy ──┐
                                     ├─▶ libs/fablab (installable)
.env.example ──▶ fablab.config ──────┘        │
                                              ├─ contracts.py  [PipelineSpec, TableSpec]
                                              └─ observability.py [run_id]
                                                      │
DESIGN ## Key Decisions (18 ADRs) ──extract──▶ docs/decisions/001..018-*.md
```

## Acceptance Criteria

- [ ] `pip install -e libs/fablab` succeeds and `import fablab` exposes `Settings`, `PipelineSpec`, `TableSpec`
- [ ] `PipelineSpec` rejects an unknown `mechanism` value and accepts exactly `mirroring`, `eventstream`, `files`
- [ ] `docs/decisions/` contains **exactly 18** files numbered `001`–`018`, one per DESIGN ADR, none missing
- [ ] `docs/decisions/README.md` index lists all 18 with matching titles
- [ ] `tests/unit/test_pipeline_spec.py` passes under `make test` with a local Spark session, no Fabric capacity required
- [ ] `tests/conftest.py` Spark fixture is `local[2]` — zero network calls in unit tests
- [ ] No secrets in any committed file; `.env` is gitignored
- [ ] `ruff` and `mypy` clean on `libs/fablab`
