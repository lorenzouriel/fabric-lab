# 0023. Semantic model storage mode and row security

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §11, §13

## Context

Direct Lake has two variants that treat security differently
([security integration](https://learn.microsoft.com/en-us/fabric/fundamentals/direct-lake-security-integration)).
Direct Lake on SQL can fall back to DirectQuery. Direct Lake on OneLake never does: a query
that hits SQL endpoint RLS or exceeds capacity guardrails returns an error.

## Options

| Option | For | Against |
|---|---|---|
| Direct Lake on OneLake | No data copy or scheduled import, recommended by Microsoft for new models | No fallback |
| Direct Lake on SQL | Falls back instead of failing | Fallback is slower and depends on SQL endpoint permissions |
| Import | Predictable speed, full modelling features | Copies data and lags by the refresh interval |

## Decision

- Direct Lake on OneLake over Gold.
- Dynamic RLS defined **in the semantic model**, using `DimUserAccess` and the Store and All
  stores roles ([0010](0010-security-model.md)).
- No OLS for now: sensitive columns are not loaded into Gold.
- The model's cloud connection uses a fixed identity. Consumers get Read on the model and no
  permission on the Warehouse.
- No SQL RLS on the tables the models read.
- Import only where a test shows Direct Lake cannot meet a need.

## Consequences

- The fixed identity can read everything the model loads. Guard and audit it.
- Security rules for separately granted SQL users are a second definition to keep in step.
- Capacity guardrails become a failure mode. The trial is too large to reveal them, so check
  the Sales model against the paid SKU's limits before choosing it
  ([0020](0020-fabric-capacity.md)).
- The model stores the workspace and Warehouse IDs, which differ per environment. fabric-cicd
  replaces them with `find_replace` in `fabric/parameter.yml`, and binds the fixed-identity
  connection with `semantic_model_binding`
  ([item types](https://github.com/microsoft/fabric-cicd/blob/main/docs/reference/item_types.md)).
  Confirm both on the first QA deployment.
