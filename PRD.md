# RCD Unified Data Platform
## Product Requirements Document (PRD)

**Platform:** Microsoft Fabric  
**Architecture:** Medallion Architecture (Bronze → Silver → Gold)  
**Storage:** OneLake, Fabric Lakehouse, Fabric Eventhouse  
**Analytical Engine:** Fabric Warehouse  
**Transformation:** PySpark, Spark SQL, T-SQL, KQL  
**Semantic Layer:** Power BI Semantic Models + TMDL  
**Business Layer:** Enterprise Business Ontology  
**Orchestration:** Fabric Data Factory  
**Real-time Processing:** Fabric Real-Time Intelligence  
**DevOps:** GitHub Actions  
**Status:** Architecture and requirements definition

---

# 1. Executive Summary

## 1.1 Product Vision

The RCD Unified Data Platform aims to consolidate all operational, financial, commercial, social, workforce, and infrastructure data into a centralized enterprise analytical platform using Microsoft Fabric.

The objective is to establish a unified data ecosystem that extracts information from heterogeneous source systems, preserves the original data, standardizes and reconciles business entities, and transforms the information into reliable analytical datasets.

The platform will implement a Medallion Architecture:

- **Bronze:** Raw data ingestion and preservation.
- **Silver:** Data standardization, cleansing, enrichment, and reconciliation.
- **Gold:** Enterprise dimensional modeling and business-ready analytical datasets.

The Gold layer will use Microsoft Fabric Warehouse and a dimensional modeling approach based on star schemas.

Above the Warehouse, the platform will provide governed Power BI Semantic Models, a centralized business ontology, and reusable business metrics.

The platform will also incorporate real-time ingestion capabilities for application logs, distributed traces, and infrastructure telemetry through OpenTelemetry and Microsoft Fabric Real-Time Intelligence.

## 1.2 Primary Objectives

1. Centralize all RCD data sources in Microsoft Fabric.
2. Implement scalable batch, micro-batch, and real-time ingestion.
3. Preserve raw source data in Bronze.
4. Standardize and reconcile heterogeneous data in Silver.
5. Create enterprise dimensional models in Gold.
6. Establish reusable Power BI Semantic Models.
7. Develop a centralized business ontology.
8. Implement Row-Level Security and Object-Level Security.
9. Establish automated CI/CD and Git-based development.
10. Implement data quality, lineage, observability, and monitoring.
11. Support historical analytics and real-time operational intelligence.

## 1.3 Architectural Principles

- Separation of ingestion, transformation, and consumption.
- Source-independent transformation logic.
- Metadata-driven ingestion.
- Reusable and modular pipelines.
- Immutable or recoverable raw data.
- Consistent business definitions.
- Centralized governance.
- Automated deployments.
- Security by design.
- Independent batch and streaming ingestion paths.

---

# 2. Existing Data Sources

The current RCD environment contains seven source categories.

## 2.1 Source Inventory

| Source | Objects | Description | Environment |
|---|---:|---|---|
| PostgreSQL | 16 | Commerce platform and OLTP | Docker container |
| SQL Server | 9 | ERP, finance, MES, HCM | Docker container |
| MongoDB | 13 | Social, content, conversations | Docker container |
| Parquet | 6 | High-volume event datasets | File storage |
| CSV | 3 | External vendor/SaaS exports | File storage |
| XLSX | 2 | Finance and agency workbooks | File storage |
| OpenTelemetry | 6 | Logs, traces, metrics | OTel Collector |

**Total: 55 datasets.**

Of these, 52 are available through the standard profiles and three additional datasets are loaded only through the `loadtest` profile's chunked path.

## 2.2 PostgreSQL — RCD Commerce Platform

**Database:** `rcd_corp`  
**Container:** `rcd_postgres`  
**Image:** `postgres:16-alpine`  
**Port:** 5432

Tables:

1. customers
2. products
3. employees
4. suppliers
5. stores
6. warehouses
7. orders
8. order_items
9. payments
10. invoices
11. campaigns
12. leads
13. tickets
14. shipments
15. purchase_orders
16. returns

PostgreSQL is the primary OLTP system of record for the RCD commerce platform.

Its existing API and GraphQL models must remain unaffected by the analytical platform.

## 2.3 SQL Server — RCD ERP

**Container:** `rcd_sqlserver`  
**Image:** `mssql/server:2025-latest`  
**Port:** 1433

Tables:

1. transactions
2. expenses
3. rcd_card_transactions
4. stock_movements
5. production_runs
6. quality_checks
7. maintenance_events
8. attendance
9. performance_reviews

SQL Server represents the legacy ERP and operational systems, including finance, manufacturing, maintenance, and human resources.

## 2.4 MongoDB — RCD Social and Engagement

**Container:** `rcd_mongodb`  
**Image:** `mongo:7`  
**Port:** 27017

Collections:

1. social_accounts
2. social_posts
3. social_metrics
4. social_comments
5. social_mentions
6. social_dms
7. influencer_partnerships
8. influencer_posts
9. community_forum_posts
10. reviews
11. ticket_messages
12. call_center_calls
13. engagement_surveys

MongoDB contains semi-structured and nested business information.

The ingestion and transformation processes must preserve the original document structure in Bronze.

## 2.5 Parquet Datasets

Location:

`output/parquet/<table>/data.parquet`

Datasets:

1. web_sessions
2. shopping_cart_events
3. campaign_events
4. email_events
5. ab_test_exposures
6. inventory_snapshots

These datasets are currently stored as flat Parquet files and are not date-partitioned.

## 2.6 CSV Datasets

Location:

`output/csv/<table>.csv`

Datasets:

1. fx_rates
2. training_records
3. recruitment_pipeline

## 2.7 XLSX Datasets

Location:

`output/xlsx/<table>.xlsx`

Datasets:

1. budgets
2. social_ad_spend

## 2.8 OpenTelemetry Datasets

Existing infrastructure:

- OpenTelemetry Collector.
- Loki for logs.
- Tempo for traces.
- Prometheus for metrics.
- Grafana for visualization.

Datasets:

**Logs**
- errors
- security_events
- app_logs

**Traces**
- deployments
- api_requests

**Metrics**
- machine_telemetry

The three datasets `machine_telemetry`, `app_logs`, and `api_requests` are also part of the load-test-only ingestion path.

The actual OTel payloads, signal assignments, and collector configuration must be validated during implementation.

---

# 3. Target Architecture

## 3.1 Architectural Overview

The platform will implement two independent ingestion patterns.

**Batch and Micro-batch ingestion**

For relational databases, document databases, and external files.

**Real-time streaming ingestion**

For logs, traces, and metrics.

Both ingestion patterns will feed the centralized Fabric analytical ecosystem.

### High-level architecture

```text
                 RCD SOURCE SYSTEMS
                         |
          +--------------+--------------+
          |                             |
          v                             v
    BATCH INGESTION              STREAMING INGESTION
          |                             |
    Fabric Data Factory          OpenTelemetry Collector
          |                             |
    Gateway / Connectors         Event Hubs (where needed)
          |                             |
    PostgreSQL                   Fabric Eventstream
    SQL Server                          |
    MongoDB                              |
    CSV / XLSX                           |
    Parquet / S3                         |
          |                             |
          v                             v
    BRONZE LAKEHOUSE             FABRIC EVENTHOUSE
          |                             |
          +--------------+--------------+
                         |
                         v
                  SILVER LAKEHOUSE
                         |
                         v
                  GOLD WAREHOUSE
                         |
                         v
              POWER BI SEMANTIC MODELS
                         |
                  BUSINESS ONTOLOGY
                         |
                         v
                  POWER BI REPORTS
```

The Eventhouse will additionally support direct real-time operational queries and dashboards.

Historical telemetry will also be retained in the Lakehouse: 30 days in the Eventhouse, then 90 days or 1 year in the Lakehouse depending on the dataset (ADR 0018).

## 3.2 Microsoft Fabric Components

| Component | Responsibility |
|---|---|
| OneLake | Centralized storage |
| Fabric Lakehouse | Bronze and Silver |
| Fabric Warehouse | Gold analytical layer |
| Fabric SQL database | Ingestion registry, watermarks, operational metadata |
| Fabric Data Factory | Batch ingestion and orchestration |
| Fabric Notebooks | Spark transformations |
| Fabric Eventstream | Real-time ingestion and routing |
| Fabric Eventhouse | Real-time telemetry storage and querying |
| KQL Database | Telemetry querying and analysis |
| Power BI | Reports and dashboards |
| Semantic Models | Governed business consumption |
| TMDL | Semantic model source definitions |
| Activator | Event-driven alerts and actions |
| Git | Source control |
| fabric-cicd | Deployment to every environment |

---

# 4. Infrastructure and Connectivity

## 4.1 Database Hosting

The operational databases are hosted inside an Azure VM environment using Docker containers.

The initial connectivity architecture will evaluate two alternatives:

**Option A — On-premises Data Gateway**

Install the On-premises Data Gateway in Standard mode on a dedicated Windows VM with network access to the database containers.

**Option B — VNet Data Gateway**

Evaluate Microsoft's managed VNet Data Gateway for supported Fabric connectors and private network configurations.

The final option must be selected after validating connector compatibility, network topology, security, and cost.

## 4.2 Proposed Gateway Architecture

```text
Azure Virtual Network
|
+-- Database VM
|   |
|   +-- PostgreSQL :5432
|   +-- SQL Server :1433
|   +-- MongoDB    :27017
|
+-- Gateway VM (if selected)
    |
    +-- On-premises Data Gateway
    |
    +-- Secure outbound connectivity
              |
              v
         Microsoft Fabric
```

The gateway will provide connectivity between Fabric and private database environments.

Database ports must not be exposed publicly simply to enable Fabric connectivity.

Authentication, firewall rules, encryption, network access, and credential management must follow organizational security requirements.

## 4.3 External File Connectivity

Amazon S3 and other external cloud storage systems should use native Fabric connectors or OneLake shortcuts where appropriate.

The architecture should avoid unnecessary data duplication.

Physical ingestion will be used where independent retention, snapshot preservation, or transformation requirements justify copying the files.

---

# 5. Workspace Architecture

The platform separates environments by workspace. Data layers are separated by Fabric item
and workspace folder.

## 5.1 Proposed Workspaces

One workspace per environment:

| Environment | Workspace |
|---|---|
| Development | `RCD_DEV` |
| Quality Assurance | `RCD_QA` |
| Production | `RCD_PRD` |

Bronze, Silver, Gold, BI and real-time items live in the same workspace.

Additional operational resources may be organized into dedicated workspaces when needed.

## 5.2 Layer Responsibilities

| Workspace folder | Main items | Responsibilities |
|---|---|---|
| `bronze` | `RCD_BRONZE` Lakehouse, `RCD_OPERATIONS` SQL database | Raw ingestion and preservation |
| `silver` | `RCD_SILVER` Lakehouse | Standardization and reconciliation |
| `gold` | `RCD_GOLD` Warehouse | Enterprise analytical Warehouse |
| `bi` | Semantic models, reports | Business consumption |
| `realtime` | Eventstream, Eventhouse, dashboards | Telemetry ingestion and live monitoring |

Access permissions must follow the principle of least privilege. A workspace role applies to
every layer in the environment, so consumers receive item or app permissions, not workspace
roles.

---

# 6. Ingestion Architecture

## 6.1 Metadata-Driven Ingestion Framework

The platform must implement a reusable metadata-driven ingestion framework.

Instead of creating an independent pipeline for every source table, the framework will use centralized configuration to control extraction, loading, and execution.

### Proposed ingestion metadata

`metadata.ingestion_config`, in the `RCD_OPERATIONS` Fabric SQL database (§15.2). The source
of truth is `fabric/ingestion/metadata/ingestion_config.csv`.

| Column | Description |
|---|---|
| source_system | Source identifier |
| source_type | PostgreSQL, SQL Server, MongoDB, etc. |
| source_database | Database name |
| source_schema | Original schema |
| source_object | Table or collection |
| target_layer | Destination layer |
| target_path | Destination path |
| load_strategy | Full, incremental, CDC, snapshot |
| primary_key | Source identifier |
| watermark_column | Incremental extraction column |
| is_active | Execution status |
| frequency | Expected frequency |
| execution_group | Pipeline grouping |

The last successful position of each table is kept separately in `table_watermarks`, so that
deploying configuration cannot reset it.

### Pipeline architecture

```text
Parent Pipeline
      |
      v
Read Ingestion Metadata
      |
      v
Filter Active Sources
      |
      v
For Each Source Object
      |
      v
Execute Reusable Child Pipeline
      |
      v
Extract Data
      |
      v
Write Bronze
      |
      v
Update Execution Metadata
```

The framework must support:

- Dynamic source selection.
- Dynamic table selection.
- Full extraction.
- Incremental extraction.
- CDC where supported.
- Snapshot ingestion.
- Retry mechanisms.
- Watermark management.
- Error handling.
- Execution logging.
- Schema drift detection.

## 6.2 Ingestion Strategies

| Strategy | Application |
|---|---|
| Full | Dimension tables and files |
| Incremental | Database fact tables, by date with a 60-day lookback |
| Snapshot | Periodic state-based datasets |
| Streaming | Continuous logs, traces, and metrics |

Database loads append to Bronze only the rows that are new or changed by key. CDC and
Mirroring are not used for the current sources.

The first load of each table is a full read.

## 6.3 Ingestion Frequency

The current proposed batch ingestion interval is:

**15 minutes — Micro-batch.**

The framework must support configurable execution frequencies by source and table.

Real-time telemetry ingestion will operate independently of this schedule.

---

# 7. Bronze Layer — Raw Data

## 7.1 Objective

Preserve source data with minimal transformation.

Bronze must represent the original source information and provide the ability to reprocess historical data.

## 7.2 Storage

Technology: Microsoft Fabric Lakehouse / OneLake.

Recommended logical structure:

```text
RCD_BRONZE
|
+-- postgresql/
|   +-- rcd_corp/
|       +-- customers/
|       +-- products/
|       +-- orders/
|
+-- sqlserver/
|   +-- rcd_corp/
|       +-- transactions/
|       +-- expenses/
|
+-- mongodb/
|   +-- social_posts/
|   +-- reviews/
|
+-- external_files/
|   +-- s3/
|   +-- csv/
|   +-- xlsx/
|   +-- parquet/
|
+-- telemetry/
    +-- logs/
    +-- traces/
    +-- metrics/
```

The logical layout must be adapted to the actual ingestion connector and Fabric storage capabilities.

## 7.3 Bronze Metadata

Each batch ingestion process should capture:

- `_source_system`
- `_source_schema`
- `_source_table`
- `_ingestion_timestamp`
- `_batch_id`
- `_source_file`
- `_record_hash`
- `_operation_type`

These fields will provide lineage, auditability, and traceability.

Telemetry arrives as a stream and requires only `_source_system`, `_ingestion_timestamp` and
the original payload.

`_record_hash` covers source values only, never the metadata columns.

## 7.4 Bronze Requirements

- Preserve original source values.
- Preserve source identifiers.
- Capture ingestion timestamps.
- Append only: loads add rows and do not update or delete earlier ones. A rerun replaces only
  its own batch.
- Support historical reprocessing.
- Support idempotent ingestion.
- Support failed-load recovery.
- Track schema evolution.
- Maintain ingestion execution history.
- Avoid applying business transformations.
- Allow erasure or anonymisation of personal data on a valid privacy request, as the exception
  to append only.

## 7.5 Fidelity by Source

| Source | What Bronze keeps |
|---|---|
| Relational databases | Typed Delta tables with the source types; text only where Delta cannot hold the value exactly |
| MongoDB | Each whole document as a JSON string |
| CSV, XLSX | The original file and a table loaded from it with text columns |
| Parquet | The original file and the table loaded from it |
| Telemetry | The original payload |

File sources load only when the file changes.

---

# 8. Silver Layer — Standardization and Reconciliation

## 8.1 Objective

Create a standardized, trusted representation of the RCD business.

Silver is responsible for reconciling entities across different operational systems.

## 8.2 Business Domains

| Domain | Main datasets |
|---|---|
| Customer | customers, leads, reviews |
| Product | products, order_items, shopping_cart_events |
| Sales | orders, payments, invoices, returns |
| Finance | transactions, expenses, budgets, fx_rates |
| Inventory | stock_movements, inventory_snapshots, warehouses |
| Operations | production_runs, quality_checks, maintenance_events |
| Workforce | employees, attendance, performance_reviews |
| Marketing | campaigns, campaign_events, social_accounts, social_posts, social_ad_spend |
| Customer Service | tickets, ticket_messages, call_center_calls |
| Logistics | shipments, suppliers, purchase_orders |
| Digital | web_sessions, app_logs, api_requests |

These domain assignments are initial groupings and must be validated against actual source relationships.

## 8.3 Silver Transformations

The Silver layer must support:

1. Schema normalization.
2. Data type standardization.
3. Timestamp and timezone normalization.
4. Currency normalization.
5. Deduplication.
6. Data quality validation.
7. Referential integrity validation.
8. Entity resolution.
9. Historical tracking.
10. Business rule application.
11. Data enrichment.
12. Source reconciliation.

## 8.4 Canonical Entity Model

The platform must establish canonical entities for important business concepts.

Examples:

- Customer.
- Product.
- Employee.
- Supplier.
- Store.
- Warehouse.
- Campaign.
- Order.
- Invoice.

### Example: Customer reconciliation

A customer may exist in PostgreSQL and MongoDB with different identifiers.

Silver must establish a unified customer identity while retaining original source identifiers.

Each matched entity has two tables:

| Table | Proposed fields |
|---|---|
| `customer` | customer_sk, customer_business_id, canonical attributes, valid_from, valid_to, is_current |
| `customer_xref` | source_system, source_object, source_customer_id, customer_sk, matching_rule, matching_confidence |

Matching uses fixed rules, from strongest to weakest: an identifier the sources already share,
a verified identifier such as a tax ID, then email together with a second attribute. Anything
weaker stays unmatched.

The xref table is persisted, so that reprocessing does not change surrogate keys and a wrong
merge can be reversed.

Matching rules must be formally defined per entity.

Email matching alone must not be treated as sufficient proof of identity.

## 8.5 Historical Tracking

Silver must support historical tracking where business requirements justify it.

SCD Type 1 and Type 2 policies will be defined by entity and attribute.

---

# 9. Gold Layer — Enterprise Data Warehouse

## 9.1 Objective

Create business-oriented analytical models optimized for reporting, aggregation, and enterprise analytics.

Technology: Microsoft Fabric Warehouse.

## 9.2 Proposed Warehouse

`RCD_GOLD`

One enterprise Warehouse with domain-specific schemas is the initial recommendation.

```text
RCD_GOLD
|
+-- dw/
|   +-- DimDate
|   +-- DimCustomer
|   +-- DimProduct
|   +-- DimEmployee
|   +-- DimStore
|   +-- DimSupplier
|   +-- DimWarehouse
|
+-- sales/
|   +-- FactSales
|   +-- FactOrders
|   +-- FactPayments
|   +-- FactReturns
|
+-- finance/
|   +-- FactTransactions
|   +-- FactExpenses
|   +-- FactBudget
|
+-- inventory/
|   +-- FactInventorySnapshot
|   +-- FactStockMovements
|
+-- operations/
|   +-- FactProduction
|   +-- FactQuality
|   +-- FactMaintenance
|
+-- marketing/
|   +-- FactCampaignPerformance
|   +-- FactSocialEngagement
|
+-- workforce/
    +-- FactAttendance
    +-- FactEmployeePerformance
```

This is an initial conceptual model, not a commitment to implement every proposed fact table.

## 9.3 Dimensional Modeling Requirements

Every fact table must have a formally defined grain.

The dimensional modeling standard must include:

- Fact table grain.
- Surrogate keys.
- Business keys.
- Conformed dimensions.
- SCD Type 1.
- SCD Type 2.
- Additive and non-additive measures.
- Late-arriving dimensions.
- Currency conversion rules.
- Referential integrity.
- Snapshot and transaction fact patterns.

## 9.4 Example: Sales Star Schema

Grain: one row per order line, from `order_items` joined to `orders`. All amounts are BRL.

FactSales:

- DateKey
- CustomerKey
- ProductKey
- StoreKey
- ChannelKey
- OrderKey
- OrderStatus
- Quantity
- SalesAmount
- DiscountAmount
- CostAmount

Related dimensions:

- DimDate
- DimCustomer
- DimProduct
- DimStore
- DimChannel

The platform must promote consistent dimensions across different fact tables.

---

# 10. Real-Time Intelligence — Logs, Traces and Metrics

## 10.1 Objective

Implement continuous ingestion, storage, processing, and analysis of operational telemetry.

This is a separate architectural capability from traditional batch and micro-batch ingestion.

The real-time architecture must support operational monitoring and historical telemetry analytics.

## 10.2 Real-Time Sources

| Signal | Dataset |
|---|---|
| Logs | errors |
| Logs | security_events |
| Logs | app_logs |
| Traces | deployments |
| Traces | api_requests |
| Metrics | machine_telemetry |

Signal classification must be validated against the actual OpenTelemetry payloads.

## 10.3 Technology Stack

| Component | Responsibility |
|---|---|
| OpenTelemetry Collector | Collects and exports telemetry |
| Azure Event Hubs | Optional durable transport and buffering |
| Fabric Eventstream | Continuous ingestion and routing |
| Fabric Eventhouse | Real-time telemetry storage |
| KQL | Telemetry querying |
| Fabric Lakehouse | Historical telemetry storage |
| Real-Time Dashboards | Live operational visualization |
| Activator | Event-driven alerts and actions |

## 10.4 Proposed Streaming Architecture

```text
Applications and Infrastructure
              |
              v
    OpenTelemetry Collector
              |
       +------+------+
       |             |
       v             v
   Existing       Fabric ingestion
   Observability       |
       |               v
       |          Event Hubs
       |         (where needed)
       |               |
       |               v
       |          Eventstream
       |               |
       |         +-----+-----+
       |         |           |
       v         v           v
     Loki     Eventhouse   Lakehouse
    Tempo       KQL        Historical
 Prometheus   Queries      Retention
       |         |
       v         v
    Grafana   Real-Time
              Dashboards
```

The collector should support multiple exporters so that existing Grafana observability remains available while Fabric receives the telemetry directly.

The platform keeps its own copy of the collector configuration, mounted by a Docker Compose override, so the source project is not changed. The Fabric exporter has its own persistent queue.

The architecture must not depend on periodically extracting data from Loki, Tempo, or Prometheus when the original telemetry can be exported directly from the collector.

Event Hubs should be evaluated as a decoupling and buffering layer, rather than assumed to be mandatory for every ingestion path.

## 10.5 Eventhouse Requirements

Eventhouse must support:

- Continuous telemetry ingestion.
- KQL querying.
- Time-series analysis.
- Logs and traces exploration.
- Correlation between signals.
- Aggregations.
- Anomaly detection.
- Retention policies.
- Operational monitoring.

## 10.6 Bronze and Silver for Telemetry

Bronze must preserve the original event payload and ingestion metadata.

Silver must support:

- Severity normalization.
- Timestamp normalization.
- Service identification.
- Error classification.
- Trace correlation.
- Span duration calculation.
- Metric unit normalization.
- Deployment enrichment.
- Endpoint normalization.
- Security event classification.

Important trace attributes include:

- trace_id
- span_id
- parent_span_id
- service_name
- deployment_environment
- timestamp

## 10.7 Gold Operational Analytics

Potential analytical outputs:

- API availability.
- Error rates.
- P50 latency.
- P95 latency.
- P99 latency.
- Infrastructure utilization.
- Deployment failure rates.
- Security event trends.
- Service-Level Objectives.
- Mean Time to Recovery.

Raw telemetry should generally remain in Eventhouse and Lakehouse rather than being indiscriminately copied into the Warehouse.

Gold should contain aggregated operational metrics and dimensional models where business analytics justify them.

## 10.8 Real-Time Consumption

Two consumption experiences will be supported.

**Operational monitoring**

- Real-Time Dashboards.
- KQL queries.
- Alerting.
- Activator.
- Operational investigation.

**Historical analytics**

- Power BI.
- Warehouse aggregates.
- Historical reliability analysis.
- Performance trends.
- Operational cost analysis.

## 10.9 Real-Time Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| RT-001 | Continuous OpenTelemetry ingestion | P0 |
| RT-002 | Separate logs, traces, and metrics processing | P0 |
| RT-003 | Support OTLP ingestion | P0 |
| RT-004 | Implement Eventstream | P0 |
| RT-005 | Implement Eventhouse | P0 |
| RT-006 | Preserve raw telemetry | P0 |
| RT-007 | Route historical telemetry to Lakehouse | P0 |
| RT-008 | Support KQL queries | P0 |
| RT-009 | Correlate logs, traces, and metrics | P0 |
| RT-010 | Implement real-time dashboards | P0 |
| RT-011 | Implement event-driven alerts | P1 |
| RT-012 | Implement telemetry quality validation | P0 |
| RT-013 | Support buffering and recovery | P0 |
| RT-014 | Implement configurable retention | P0 |
| RT-015 | Integrate historical telemetry with Gold | P1 |

## 10.10 Proposed Real-Time Performance Targets

| Metric | Proposed target |
|---|---|
| Ingestion mode | Continuous |
| End-to-end latency | P95 below 30 seconds |
| Event loss | No acknowledged events lost during recoverable failures |
| Buffering | Persistent buffering |
| Timestamp standard | UTC |
| Schema evolution | Versioned schemas |
| Recovery | Automatic retry and replay |
| Monitoring | Continuous pipeline monitoring |

These are proposed engineering targets and must be validated through load testing.

The design must also address duplicate events, out-of-order arrival, late events, high-cardinality metric labels, backpressure, and ingestion costs.

---

# 11. Semantic Layer — Power BI and TMDL

## 11.1 Objective

Create centralized semantic models that expose consistent business concepts and reusable metrics to analytical consumers.

## 11.2 Proposed Semantic Models

| Semantic Model | Coverage |
|---|---|
| RCD Enterprise | Executive metrics and shared dimensions |
| RCD Sales | Orders, revenue, customers and products |
| RCD Finance | Transactions, expenses, budgets and FX |
| RCD Operations | Production, quality and maintenance |
| RCD Marketing | Campaigns, social and engagement |
| RCD Workforce | Employees, attendance and performance |
| RCD Customer Experience | Tickets, reviews and satisfaction |

The final model boundaries must consider reuse, access restrictions, model size, and business ownership.

## 11.3 Semantic Model Standards

Every model should implement:

- Explicit measures.
- Standardized naming conventions.
- Defined relationships.
- Hierarchies.
- Perspectives where appropriate.
- Business descriptions.
- Display folders.
- Hidden technical columns.
- Format strings.
- RLS roles.
- OLS where required.

## 11.4 Example Measures

```dax
Total Revenue =
SUM(FactSales[SalesAmount])

Total Orders =
DISTINCTCOUNT(FactSales[OrderKey])

Average Order Value =
DIVIDE(
    [Total Revenue],
    [Total Orders]
)

Total Expenses =
SUM(FactExpenses[ExpenseAmount])

Profit =
[Total Revenue] - [Total Expenses]

Profit Margin =
DIVIDE(
    [Profit],
    [Total Revenue]
)
```

**Total Revenue** is the value of order lines on paid orders that weren't cancelled, returned
or refunded. The sum above must apply that filter.

All official KPI definitions must be validated with business stakeholders.

## 11.5 TMDL and PBIP

Power BI Project and TMDL will be used to maintain semantic model definitions as code.

The repository should contain:

- Model definitions.
- Table definitions.
- Relationships.
- Measures.
- Roles.
- Expressions.
- Model metadata.
- Report definitions.

Example logical structure:

```text
semantic-models/
|
+-- rcd-enterprise/
|   +-- definition/
|       +-- model.tmdl
|       +-- relationships.tmdl
|       +-- tables/
|       +-- roles/
|       +-- expressions.tmdl
|
+-- rcd-sales/
+-- rcd-finance/
+-- rcd-operations/
```

The actual folder structure must follow the generated PBIP project conventions.

---

# 12. Business Ontology

## 12.1 Objective

Establish a centralized business knowledge layer describing RCD entities, relationships, terminology, and metrics.

The ontology will be independent of the physical Warehouse structure.

It will map business concepts to the corresponding Silver entities, Gold dimensions, facts, and semantic model objects.

## 12.2 Ontology Responsibilities

The ontology must define:

1. Business entities.
2. Entity relationships.
3. Business terminology.
4. Attribute definitions.
5. Business rules.
6. Metric definitions.
7. Data ownership.
8. Stewardship.
9. Mapping to physical data assets.
10. Mapping to semantic model objects.

## 12.3 Example

Customer:

- Places Orders.
- Receives Invoices.
- Creates Reviews.
- Interacts with Customer Service.

Potential business metrics:

- Customer Lifetime Value.
- Customer Retention.
- Average Order Value.
- Customer Satisfaction.

## 12.4 Implementation Principle

TMDL defines the Power BI tabular semantic model. It is not a general-purpose ontology engine.

The ontology must therefore be maintained as a separate version-controlled business metadata artifact.

The implementation technology can be selected later, depending on whether a metadata repository, knowledge graph, or other ontology platform is justified.

---

# 13. Security and Governance

## 13.1 Security Architecture

The platform must implement security at multiple levels.

| Layer | Responsibility |
|---|---|
| Microsoft Entra ID | Identity and authentication |
| Workspace permissions | Fabric resource access |
| OneLake security | Data access |
| Warehouse permissions | SQL data access |
| Semantic Model RLS | Row-level restrictions |
| Semantic Model OLS | Object-level restrictions |

| Entra ID group | Workspace role | Access |
|---|---|---|
| Builders | Development and QA only | Everything in those environments |
| Production admins and the deployment service principal | Production | Everything |
| Report users | None | Reports through an app, filtered by RLS |

Tax IDs, email addresses, phone numbers and salaries are not loaded into Gold until a report
needs them.

## 13.2 Row-Level Security

The platform must support dynamic RLS using Microsoft Entra identities.

Example security table:

`DimUserAccess`

| UserEmail | StoreKey | Role |
|---|---:|---|
| manager1@rcd.com | 101 | Store |
| manager1@rcd.com | 102 | Store |
| manager2@rcd.com | 201 | Store |

Finance and executives belong to a separate `All stores` role and need no rows in this table.
`StoreKey = 0` means unknown, never "all".

Example DAX:

```dax
DimUserAccess[UserEmail] =
    USERPRINCIPALNAME()
```

Security filters must propagate through correctly configured relationships.

Requirements:

- Dynamic user-based access.
- Regional restrictions.
- Store-level restrictions.
- Finance access.
- HR access.
- Executive access.
- OLS for sensitive objects.
- Automated security tests.
- Auditable permission assignments.

RLS must be tested using actual consumer identities.

Users with elevated workspace roles must not be assumed to be restricted by semantic model RLS.

## 13.3 Governance

Governance requirements:

- Data ownership.
- Data stewardship.
- Data catalog.
- Data lineage.
- Data classification.
- Sensitive data identification.
- Retention policies.
- Auditability.
- Business definitions.
- Quality monitoring.

Microsoft Purview integration should be evaluated as part of the governance architecture.

---

# 14. CI/CD and DevOps

## 14.1 Objective

Implement a repeatable development and deployment lifecycle for Fabric artifacts.

The platform must support Git-based version control, automated testing, code reviews, and environment promotion.

## 14.2 Repository Structure

```text
rcd-data-platform/
|
+-- fabric/                  everything that is deployed
|   +-- bronze/  silver/  gold/  bi/  realtime/
|   +-- ingestion/  ontology/  observability/
|
+-- deploy/
+-- infrastructure/
+-- tests/
+-- docs/
```

No workspace is connected to Git. CI/CD deploys every environment, Development included.

## 14.3 Deployment Workflow

1. Development.
2. Git commit.
3. Pull Request.
4. Code review.
5. Automated validation.
6. Integration tests.
7. QA deployment.
8. Data reconciliation.
9. Security validation.
10. Production approval.
11. Production deployment.

## 14.4 CI/CD Requirements

The solution must support:

- Git version control.
- TMDL version control.
- SQL version control.
- Notebook version control.
- Pipeline version control.
- Automated testing.
- Environment-specific parameters.
- Deployment automation.
- Connection configuration.
- Secret management.
- Rollback procedures.

GitHub Actions is the implementation. Development deploys from `dev`, QA from `main`, and
Production is started manually for the commit QA received.

The final platform must distinguish artifact deployment from environment-specific connection, credential, and schedule configuration.

---

# 15. Observability and Data Quality

## 15.1 Objective

Provide visibility into ingestion, transformations, data freshness, quality, and operational performance.

The existing Loki, Tempo, Prometheus, and Grafana ecosystem should be reused where appropriate.

## 15.2 Operational Metadata

Operational database, a Fabric SQL database in the environment workspace:

`RCD_OPERATIONS`

Tables:

| Table | Responsibility |
|---|---|
| pipeline_execution | Pipeline execution history |
| ingestion_execution | Source ingestion status |
| table_watermarks | Incremental checkpoints |
| data_quality_results | Quality results |
| reconciliation_results | Source-to-target comparisons |
| schema_change_history | Schema evolution |
| data_freshness | Last successful update |
| pipeline_errors | Failure details |

## 15.3 Data Quality Requirements

| Check | Example |
|---|---|
| Completeness | Required customer fields cannot be null |
| Uniqueness | Customer business key must be unique |
| Validity | FX rates must be positive |
| Referential Integrity | Orders must reference valid customers |
| Consistency | Source and target totals must reconcile |
| Freshness | Orders must meet the freshness SLA |
| Accuracy | Currency conversion follows approved rules |

## 15.4 Monitoring

The platform must monitor:

- Pipeline execution.
- Ingestion failures.
- Data freshness.
- Schema changes.
- Transformation failures.
- Data quality.
- Warehouse performance.
- Eventstream throughput.
- Eventhouse ingestion.
- Streaming latency.
- Event loss and duplication.
- Capacity consumption.

---

# 16. Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-001 | Connect to all registered RCD sources | P0 |
| FR-002 | Implement metadata-driven ingestion | P0 |
| FR-003 | Preserve raw data in Bronze | P0 |
| FR-004 | Capture ingestion metadata and lineage | P0 |
| FR-005 | Support full and incremental loads | P0 |
| FR-006 | Implement Silver standardization | P0 |
| FR-007 | Implement cross-source reconciliation | P0 |
| FR-008 | Establish enterprise dimensional models | P0 |
| FR-009 | Create Fabric Warehouse Gold layer | P0 |
| FR-010 | Develop Power BI semantic models | P0 |
| FR-011 | Implement dynamic RLS | P0 |
| FR-012 | Implement Git-based CI/CD | P0 |
| FR-013 | Implement automated data quality | P1 |
| FR-014 | Implement business ontology | P1 |
| FR-015 | Integrate telemetry monitoring | P1 |
| FR-016 | Implement schema drift handling | P1 |
| FR-017 | Support self-service analytics | P1 |
| FR-018 | Establish data catalog and stewardship | P2 |

Real-time functional requirements are defined separately in Section 10.

---

# 17. Non-Functional Requirements

The platform must define measurable requirements for:

- Data freshness.
- Ingestion latency.
- Recovery and replay.
- Data retention.
- Security.
- Compliance.
- Pipeline availability.
- Query performance.
- Concurrent users.
- Capacity consumption.
- Deployment reliability.
- Auditability.
- Scalability.

Initial performance targets must be validated through representative workloads and load testing.

---

# 18. Implementation Roadmap

The platform is built in vertical slices, from source to report (ADR 0016).

## Phase 1 — Foundation

- Define Fabric workspaces and capacity.
- Set up CI/CD deployment and the deployment script.
- Configure the gateway and connections.
- Create Bronze, Silver, Gold and `RCD_OPERATIONS` items.

## Phase 2 — Sales slice

- Ingest customers, products, stores, orders, order_items and payments from PostgreSQL.
- Build Silver, `FactSales` and its dimensions, and the Sales model with three measures.
- Test, and deploy to QA.

## Phase 3 — MongoDB slice

- Ingest reviews and comments, and join them with PostgreSQL data.

## Later phases

Remaining domains, real-time intelligence, semantic and governance work, and production
rollout. Their order is decided after the Sales slice.

---

# 19. Key Architectural Decisions

The following represent the initial recommendations.

| Decision | Proposed Direction |
|---|---|
| Unified storage | OneLake |
| Bronze | Fabric Lakehouse |
| Silver | Fabric Lakehouse |
| Gold | Fabric Warehouse |
| Batch ingestion | Fabric Data Factory |
| Batch frequency | 15-minute micro-batch target |
| PostgreSQL | Pipelines: full for dimensions, incremental for facts |
| SQL Server | Pipelines: full for dimensions, incremental for facts |
| MongoDB | Pipelines: full for dimensions, incremental for facts |
| External files | Native connectors and OneLake shortcuts where appropriate |
| Real-time ingestion | OpenTelemetry + Eventstream |
| Streaming transport | Eventstream custom endpoint (Kafka); Event Hubs only if tests show a need |
| Real-time storage | Fabric Eventhouse |
| Historical telemetry | Bronze Lakehouse |
| Transformation | PySpark / Spark SQL |
| Warehouse development | T-SQL |
| Semantic layer | Power BI + TMDL |
| Business ontology | Independent metadata artifact |
| Security | Entra ID + OneLake/Warehouse security + RLS/OLS |
| CI/CD | GitHub Actions |
| Monitoring | Fabric monitoring + existing Grafana ecosystem |

---

# 20. Open Architectural Decisions

These questions must be resolved before the final technical implementation specification.

1. **Database connectivity:** Resolved: On-premises Data Gateway (ADR 0012).
2. **Ingestion strategy:** Resolved: Pipelines for all database sources (ADR 0013).
3. **Gold architecture:** Resolved: one Warehouse with domain schemas (ADR 0014).
4. **CI/CD:** Resolved: GitHub Actions (ADR 0015).
5. **Delivery strategy:** Resolved: vertical slices, Sales first (ADR 0016).
6. **Streaming transport:** Resolved: Eventstream custom endpoint over Kafka, no Event Hubs (ADR 0017).
7. **Telemetry retention:** Resolved: Eventhouse 30 days; Lakehouse 90 days for machine_telemetry, app_logs and api_requests, 1 year for the rest; Gold aggregates indefinitely (ADR 0018).
8. **Real-time consumption:** Resolved: one Real-Time Dashboard and KQL first; Activator alerts and Power BI history later (ADR 0019).
9. **Capacity:** Building on a Fabric trial; the paid SKU is chosen after the Sales slice is measured (ADR 0020).
10. **Retention and SLAs:** Resolved as lab defaults: retention from the source retention policy, 1-hour freshness for facts, 1-day recovery time (ADR 0021).

---

# 21. Definition of Success

The RCD Unified Data Platform will be considered successfully implemented when:

1. All registered source systems can be accessed securely.
2. All 55 datasets have documented ingestion strategies.
3. Batch ingestion operates through reusable metadata-driven pipelines.
4. Real-time logs, traces, and metrics are continuously ingested.
5. Bronze preserves the original source information.
6. Silver provides standardized and reconciled business entities.
7. Gold provides enterprise star schemas.
8. Power BI semantic models expose reusable business metrics.
9. The business ontology maps core concepts to analytical assets.
10. Dynamic RLS and OLS are tested and operational.
11. CI/CD supports controlled environment promotion.
12. Data quality, freshness, lineage, and observability are operational.
13. Historical and real-time analytical workloads can be consumed securely.

---

# 22. Final Product Architecture

The RCD Data Platform will be organized around the following architecture:

**Source Systems**

PostgreSQL, SQL Server, MongoDB, Parquet, CSV, XLSX, S3, and OpenTelemetry.

**Ingestion**

Fabric Data Factory for batch and micro-batch workloads, with a separate real-time ingestion architecture using OpenTelemetry, Eventstream, and Eventhouse.

**Storage and Processing**

OneLake, Fabric Lakehouses, Fabric Eventhouse, and Fabric Warehouse.

**Medallion Architecture**

Bronze for raw preservation, Silver for standardization and reconciliation, and Gold for dimensional analytical models.

**Business Intelligence**

Power BI Semantic Models, TMDL, reusable measures, business ontology, and governed reports.

**Security and Governance**

Microsoft Entra ID, RLS, OLS, data lineage, data quality, access controls, and metadata management.

**DevOps and Operations**

Git-based CI/CD, automated testing, monitoring, operational metadata, and deployment management.

The ultimate objective is to establish a unified, scalable, secure, and extensible analytical foundation for the entire RCD business, supporting both traditional enterprise BI and real-time operational intelligence.