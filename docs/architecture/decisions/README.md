# Architecture Decision Records

One decision per file. The specification is [PRD.md](../../../PRD.md); where a record
departs from it or narrows it, the record says so.

## Status

- **Accepted**: stated as the architecture in the PRD or built into the repository scaffold.
- **Proposed**: not yet approved. These are the open decisions in PRD §20 and the serving and
  agentic layer. Code must not depend on them without stating the assumption.

To change an accepted record, add a new one and mark the old one `Superseded by NNNN`.

Where the PRD gives a direction without reasons, the reasoning and alternatives were written
when the record was drafted (2026-12-13) and are open to review.

## Accepted

| ADR | Decision |
|---|---|
| [0001](0001-medallion-on-onelake.md) | Medallion architecture on OneLake |
| [0002](0002-separate-batch-and-streaming-paths.md) | Independent batch and streaming paths |
| [0003](0003-metadata-driven-ingestion.md) | Metadata-driven batch ingestion |
| [0004](0004-bronze-preserves-source.md) | Bronze preserves source values |
| [0005](0005-canonical-entities-and-matching.md) | Canonical entities with explicit matching rules |
| [0006](0006-gold-dimensional-standard.md) | Gold dimensional modelling standard |
| [0007](0007-semantic-layer-and-ontology.md) | TMDL semantic models governed by a separate ontology |
| [0008](0008-single-folder-repository.md) | One folder, deployed by CI/CD |
| [0009](0009-environments-and-promotion.md) | Workspaces, branches and promotion with fabric-cicd |
| [0010](0010-security-model.md) | Layered security, tested with consumer identities |
| [0011](0011-collector-dual-export.md) | OpenTelemetry Collector exports to Fabric and the existing stack |
| [0012](0012-database-connectivity.md) | On-premises data gateway |
| [0013](0013-database-extraction-strategy.md) | Pipelines with full and incremental database loads |
| [0014](0014-warehouse-topology.md) | One Warehouse with domain schemas |
| [0015](0015-cicd-platform.md) | GitHub Actions |
| [0016](0016-delivery-strategy.md) | Vertical slices, Sales first |
| [0017](0017-streaming-transport.md) | Collector to Eventstream over Kafka, no Event Hubs |
| [0018](0018-telemetry-retention.md) | Telemetry kept 30 days in Eventhouse; 90 days or 1 year in Lakehouse |
| [0019](0019-realtime-consumption.md) | One Real-Time Dashboard first; alerts and Power BI later |
| [0021](0021-retention-and-slas.md) | Retention from the source policy; lab freshness and recovery targets |
| [0022](0022-serving-layer.md) | Semantic models are the one door to business data; agents later |
| [0023](0023-semantic-model-storage-and-security.md) | Direct Lake on OneLake, RLS in the model, fixed identity |
| [0024](0024-semantic-model-design.md) | Sales model first; descriptions on every visible object |
| [0025](0025-power-bi-reports.md) | Reports without data on shared models; one Sales report first |
| [0031](0031-data-contracts.md) | ODCS data contracts, checked at pull request, Silver and Gold |

## Proposed: open decisions from PRD §20

| ADR | PRD §20 | Question | Recommendation |
|---|---|---|---|
| [0020](0020-fabric-capacity.md) | 9 | Capacity SKU | Build on a trial; choose the paid SKU after measuring |

## Proposed: serving and agentic layer

| ADR | Topic | Proposal |
|---|---|---|
| [0026](0026-fabric-iq-adoption.md) | Fabric IQ | No production dependency on preview features |
| [0027](0027-ontology-in-fabric-iq.md) | Ontology | Repository is authoritative; Fabric item is a projection |
| [0028](0028-data-agents.md) | Data agents | One per domain, over semantic models |
| [0029](0029-operations-agents.md) | Operations agents | Later, with human approval |
| [0030](0030-agent-security-and-evaluation.md) | Agent governance | User identity, evaluation before release |
