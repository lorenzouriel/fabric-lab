---
id: S09
feature: FABRIC_LAKEHOUSE_LAB
title: "Promote dev to test with fabric-cicd, find_replace plus a Variable Library"
status: backlog
depends_on: [S04, S07, S08]
agent: fabric-cicd-specialist
files: [workspaces/parameter.yml, workspaces/variables/variable_library.json, .github/workflows/]
updated: 2026-12-04
---

## Description

Closes the promotion loop: every Fabric item deploys dev→test→prod from Git with no hardcoded
connection string. Delivers AT-017, narrowed at v1.1 to **promotable** items because `find_replace`
cannot reach three of this design's most environment-specific item types (ADR-18). Depends on the
items existing, so it lands after S04, S07 and S08.

## Actual Plan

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

## Architecture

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

## Acceptance Criteria

- [ ] `parameter.yml` uses only the five legal top-level keys
- [ ] Every `key_value_replace` JSONPath uses a **filter expression**, never an array index
- [ ] `variable_library.json` covers `Warehouse`, `Eventhouse` and `Reflex`; `find_replace` is not relied on for any of them
- [ ] **100% of promotable items** land in test bound to test connections, with the exceptions enumerated in the workflow output (AT-017)
- [ ] `fabric-deploy.yml` **fails** when a dev connection string is present in a deployed definition
- [ ] Deployment uses `token_credential`; no `DefaultAzureCredential` anywhere
- [ ] CI performs **0** portal steps and does not attempt a workspace Git link (AT-016)
- [ ] No notebook depends on a `resources/` folder for runtime files
