# 0008. One folder, deployed by CI/CD

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** replaces the layout in PRD §14.2

## Context

The repository needs a place for Fabric items and for the SQL, modules and configuration they
use. Fabric's Git integration writes items in its own layout, which forces a separate folder
for hand-written files.

## Decision

Everything that is deployed lives in `fabric/`, is written in the editor and reaches every
environment, DEV included, through CI/CD. No workspace is connected to Git.

```
fabric/
  bronze/ silver/ gold/ bi/ realtime/     items and their code, by layer
  ingestion/ ontology/ observability/     shared files
```

- Items are `<Name>.<Type>/` folders with a `.platform` file. fabric-cicd deploys those and
  ignores other files (checked in version 1.5.0).
- A folder that contains items becomes a workspace folder.
- A deployment script copies shared Python modules and configuration into the Bronze
  Lakehouse `Files` area and runs the SQL files.

## Alternatives considered

- **Git sync with `fabric/` and `platform/` folders:** items can be built in the portal, but
  the repository has two zones with different owners.

## Consequences

- Portal edits are lost at the next deployment.
- A change can be tried in DEV only after a deployment.
- Item definition files are written by hand. Creating an item once in the portal and
  exporting its definition is the easy way to start one.
- The fabric-cicd documentation says its folder should hold only items. The
  first deployment must confirm the mixed layout, and so must a fabric-cicd upgrade.
- Fabric limits paths to 250 characters and depth to 10 levels.
- The deployment script and pipeline are still to be written.
