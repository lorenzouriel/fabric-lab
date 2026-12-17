# 0021. Retention, freshness and recovery objectives

- **Status:** Accepted, as lab defaults
- **Date:** 2026-12-13
- **Source:** PRD §20.10

## Context

Alerting, retention settings and capacity sizing need targets. There is no business owner to
set them, but the source project, `rcd-corp`, has a retention policy for all 55 tables in
`foundation/data-classification-retention.md`, based on Brazilian fiscal and labour law.

## Decision

**Retention:** that policy is the authority, per table. Examples: orders and payments 5
years, tickets 3 years, marketing events 2 years, social comments and web sessions 1 year.

- A period counts from the record's business date, not its ingestion date, and applies to
  Bronze, Silver and Gold alike.
- Periods tied to a relationship, such as "employment + 5 years", need the end date from the
  source before they can be applied.
- Until the retention jobs exist, nothing is deleted.

**Freshness** (lab defaults)

| Data | Target | Alert when no successful load for |
|---|---|---|
| Database fact tables, through to Gold | 1 hour | 2 hours |
| Dimension tables and files | 1 day | 2 days |

**Recovery** (lab defaults)

- Recovery time: 1 business day.
- Recovery point: 24 hours for state that cannot be reloaded from the sources:
  `RCD_OPERATIONS` and the Silver xref tables ([0005](0005-canonical-entities-and-matching.md)).

## Alternatives considered

- **Leave every value empty until a real owner sets it:** nothing could be alerted on or
  tested.
- **One retention period for everything:** simpler, but ignores fiscal periods and keeps
  personal data longer than the policy allows.

## Consequences

- Retention, like erasure ([0004](0004-bronze-preserves-source.md)), is an exception to
  append-only Bronze.
- A deletion in Bronze must not remove the latest version of a record whose business date is
  still within its period.
- The policy lives in another repository. A change there must be copied here by hand.
- Retention jobs, freshness alerts and backups for `RCD_OPERATIONS` and xref tables are still
  to be built.
