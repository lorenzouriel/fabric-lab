# 0015. CI/CD platform

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §14, §20.4

## Context

fabric-cicd is a Python library, so any CI platform can run it
([0009](0009-environments-and-promotion.md)). The repository is hosted on GitHub.

## Decision

GitHub Actions.

- Pull requests run checks that need no Fabric capacity or credentials, starting with the
  ingestion registry validator (`.github/workflows/validate.yml`).
- Data quality, reconciliation and RLS tests run after QA deployment.

## Alternatives considered

- **Azure DevOps:** preferable only if an organisation already standardises on it.

## Consequences

- Production is started manually, so it does not depend on GitHub environment protection
  rules.
