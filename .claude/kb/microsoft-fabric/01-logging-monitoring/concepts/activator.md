> **MCP Validated:** 2026-12-03

# Activator

> **Purpose**: What Fabric Activator is, which sources can trigger it, and what OneLake events can and cannot do
> **Confidence**: 0.75 overall (Activator facts 0.90; shortcut exclusion 0.40, thin evidence)

## Overview

Activator is a no-code event detection engine: it watches data sources and runs an action when a condition or pattern is met. Microsoft states it became Generally Available in November 2024. Legacy names persist: "Data Activator" (docs still live under `/data-activator/` paths) and **"Reflex"**, which still appears in tooling, source-control item names and APIs. Alerting-rule basics are in [Alerting Rules](alerting-rules.md); this file covers trigger-path decisions.

## Trigger Sources

| Source | Notes |
|--------|-------|
| Eventstream | Fan-in from many upstream sources, including CDC (see [Eventstream CDC](../../02-data-engineering/concepts/eventstream-cdc.md)) |
| Fabric events | Workspace item events, Job events (for example `Microsoft.Fabric.JobEvents.ItemJobFailed`), OneLake events |
| Azure events | For example Blob Storage events |
| Power BI report, Real-Time dashboard | Poll-based; Power BI default once per hour |
| KQL queryset | Poll-based; default 5 minutes |
| Warehouse SQL query results | Preview |
| Business events, ontology | Business events publisher and ontology entities are Preview |

Creating alerts from a SQL analytics endpoint is not currently supported.

## OneLake Events

Six event types, spanning **file and folder** granularity:

- `Microsoft.Fabric.OneLake.FileCreated`
- `Microsoft.Fabric.OneLake.FileDeleted`
- `Microsoft.Fabric.OneLake.FileRenamed`
- `Microsoft.Fabric.OneLake.FolderCreated`
- `Microsoft.Fabric.OneLake.FolderDeleted`
- `Microsoft.Fabric.OneLake.FolderRenamed`

(Published tables show a stray space after "Microsoft."; the real ids have none.) The payload is blob-shaped: `subject`, `eTag`, `contentLength`, `blobUrl`, `api`, `sequencer`. **No commit-grained, table-grained or transaction-grained OneLake event type exists** in any published list. How many events one Delta commit produces is not documented in Microsoft Learn as of 2026-12-03; do not assume one commit equals one event. Documented: "File uploads through the Fabric portal might generate storage events with `contentLength = 0`. Don't filter events by using `contentLength > 0`, as this condition might exclude valid events." OneLake-event-to-action latency has no published figure.

Constraints: source and consumer in the **same region**; `SubscribeOneLakeEvent` permission (the real-time-hub page spells it correctly; an Eventstream include publishes the typo `SusbcribeOneLakeEvent`); sources can be Lakehouse, Warehouse, KQL Database, SQL Database or Mirrored Database.

## Shortcut Exclusion (low confidence)

Verbatim: "events for data in OneLake via shortcuts aren't yet available." Evidence is thin:

- It appears on **1 of 4** OneLake-events pages: the set-alerts page (`ms.date` 2025-12-14), one of the two oldest. The explore-events page is marginally older (2025-12-11) and omits the sentence.
- It sits inside a wizard step, not a limitations section.
- It is worded "aren't *yet*", a forward-looking gap.
- The two most recently **authored** pages (`ms.date` 2026-04-02: create-streams and the Eventstream OneLake source) omit it, as does the shortcuts page's own limitations list.

Treat it as a real but possibly stale caveat; validate empirically before designing around it.

**Do NOT conclude that shortcut-backed data cannot drive Activator.** The **Mirrored Database Change Feed connector (Preview)** streams change data feed output from a mirrored database into Eventstream, then "to destinations such as Eventhouse or set up Activator alerts" -- documented only on the mirroring CDF page (`ai-usage: ai-assisted`), not on the connector page -- with no shortcut and no OneLake event. See [Shortcuts](../../02-data-engineering/concepts/shortcuts.md). The change data feed capability is paid and its GA status is not stated in Microsoft Learn as of 2026-12-03.

## Actions and Limits

> **Unaudited block.** The figures and status claims in this section were not reached by the independent fact-check pass of 2026-12-04 (it ran out of budget here). Nothing in them looked anomalous, but treat every number below as unverified until re-checked against Learn.

- Actions: Dataflow, Pipeline, Spark job, Notebook, Function, Copy job, Publish business event (Preview), email, Teams, Power Automate custom action. No native webhook; route through Eventstream. Fabric-item actions are GA (September 2026 listing).
- Parameter passing to Fabric items is Preview; Copy job accepts no parameters.
- Actions are fire-and-forget: Activator does not wait for completion.
- Limits: 500 rules per Activator item; 10,000 events/sec/rule (above that "Activator stops your rule"); 50 Fabric-item activations per user per minute.
- Latency: "can be up to 10 minutes" in some cases; default late-arrival tolerance 2 minutes.
- Source control: items break Git and deployment pipelines when they use a Blob Storage source, a Power BI source or a UDF action. A Lakehouse OneLake-events source is not on that list.
- Doc defect: the limitations page says Teams channels are unsupported while the actions page documents Channel post. Treat channel posting as unreliable.

## Decision Table

| Writer / need | Trigger path |
|---------------|--------------|
| File lands in a OneLake folder | OneLake `FileCreated` events, filter on `subject` |
| Writer is a Fabric notebook or pipeline | Job events (coarser, avoids file-cardinality issue) |
| Mirrored-database row changes | Mirrored Database Change Feed via Eventstream (Preview) |
| Database CDC | Eventstream CDC, then derived stream to Activator |
| Delta table commit as the unit | No native event; use a schedule |
| Event-driven refresh of materialized lake views | Preview feature built on OneLake or Job events |

## Common Mistakes

### Wrong

```text
Subscribe to a table-updated event for a Delta table (no such type exists)
```

### Correct

```text
Use file/folder events with narrow subject filters and an idempotent action,
or Job events, or a schedule.
```

### Wrong

```text
"Shortcut data cannot ever trigger Activator."
```

### Correct

```text
OneLake events on shortcuts: "aren't yet available" (thin, low-confidence note).
Other paths (Mirrored Database Change Feed via Eventstream, Preview) do not use them.
```

## Related

- [Alerting Rules](alerting-rules.md)
- [Eventhouse Basics](eventhouse-basics.md)
- [Eventstream CDC](../../02-data-engineering/concepts/eventstream-cdc.md)
- [Shortcuts](../../02-data-engineering/concepts/shortcuts.md)
