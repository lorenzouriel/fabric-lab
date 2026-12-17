# 0029. Operations agents and automated actions

- **Status:** Proposed
- **Date:** 2026-12-13

## Context

An [operations agent](https://learn.microsoft.com/en-us/fabric/real-time-intelligence/operations-agent) watches an eventhouse or
ontology and can act. Approved actions run with the **creator's** permissions. Its page does
not state whether it is generally available.

## Decision

- Not in the first release. Deterministic alerts use Activator (RT-011).
- When trialled: it recommends, a named person approves, and it changes no business data.
- It is created by a dedicated least-privilege identity, if the product allows one, never by
  an administrator's account.

## Alternatives considered

- **Autonomous actions from the start:** no evidence yet that recommendations are reliable.
- **Never use agents for operations:** keeps risk low, and leaves investigation fully manual.

## Consequences

- Incident response stays manual after the alert.
- Before a trial, confirm status, capacity, Teams and tenant prerequisites.
