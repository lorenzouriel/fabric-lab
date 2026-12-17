# 0009. Workspaces, branches and promotion with fabric-cicd

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §5, §14; [CLAUDE.md](../../../CLAUDE.md)

## Context

Environments must be isolated and reproducible, and a workspace must not be written to by two
sources.

## Decision

- One workspace per environment: `RCD_DEV`, `RCD_QA`, `RCD_PRD`. Bronze, Silver, Gold, BI
  and real-time items share it, separated by workspace folders.
- Two long-lived branches, `dev` and `main`.
- No workspace is connected to Git.
- All three environments are deployed with
  [fabric-cicd](https://github.com/microsoft/fabric-cicd), with values from
  `fabric/parameter.yml`. Connections, credentials and schedules are bound per environment.

| Environment | Deploys when | From |
|---|---|---|
| `RCD_DEV` | a merge into `dev`, or a developer runs the script | `dev`, or a working copy |
| `RCD_QA` | a merge into `main` | `main` |
| `RCD_PRD` | started manually, after QA is checked | the same commit QA received |

- The pipeline signs in with a service principal whose secret is stored in GitHub. Developers
  use their own login.
- Rollback is a deployment of the previous commit. It restores items, not data.

## Alternatives considered

- **One workspace per layer and environment** (the earlier PRD §5): separate access and
  release per layer, but twelve workspaces, and Gold could not query Silver directly.
- **`qa` and `prd` branches:** show what each environment runs, but add two merges to every
  release.
- **Fabric Deployment Pipelines** (listed in PRD §3.2): promotes workspace to workspace, so
  the repository would not be what gets deployed.
- **Git-connect DEV:** needs a separate folder for hand-written files
  ([0008](0008-single-folder-repository.md)).

## Consequences

- A workspace role reaches every layer, including raw sensitive data in Bronze
  ([0010](0010-security-model.md)).
- The layers of an environment share one capacity assignment and are deployed to one target.
- fabric-cicd does not deploy everything by default
  ([item types](https://github.com/microsoft/fabric-cicd/blob/main/docs/reference/item_types.md)):
  - Lakehouses are created as empty shells. Table definitions and data are never deployed.
  - Warehouses are shells unless `enable_warehouse_definition_publish` is set and the item was
    exported as a SQL project.
  - `find_replace` is not applied to Warehouse or Eventhouse items.
- Table DDL and environment values for those items need their own deployment step. Design it
  before the first QA release.
- Data rollback procedures (PRD §14.4) are still to be written.
- The deployment script and deployment workflows are still to be written.
