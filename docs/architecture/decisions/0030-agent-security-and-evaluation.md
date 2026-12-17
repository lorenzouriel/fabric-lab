# 0030. Agent security, governance and evaluation

- **Status:** Proposed
- **Date:** 2026-12-13
- **Extends:** [0010](0010-security-model.md)

## Context

An agent makes data easier to reach and can give a fluent wrong answer.

## Decision

- Data agents query as the asking user. No agent gets wider data access than that user.
- Test with consumer identities, including questions that should return nothing.
- Each agent has a named owner and a fixed set of questions with expected answers, computed
  from the model's measures.
- An agent is released when it passes its security questions without exception and meets an
  accuracy threshold agreed with the owner. The set is rerun after any change to the model,
  ontology or instructions.
- Cross-region AI processing and storage settings are approved by whoever owns data
  protection before they are enabled.

## Alternatives considered

- **Manual spot checks:** regressions go unnoticed.
- **Rely on the platform alone:** it enforces permissions, not correctness.

## To decide

The accuracy threshold, where conversation data may be processed, and how Purview policies
apply.

## Consequences

- Building the question sets is real work for domain owners.
- The evaluation needs Fabric capacity, so it runs after QA deployment, not in pull request
  checks.
