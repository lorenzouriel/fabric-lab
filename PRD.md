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
**DevOps:** GitHub Actions or Azure DevOps  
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

Historical telemetry will also be retained in the Lakehouse according to the retention and storage strategy.

## 3.2 Microsoft Fabric Components

| Component | Responsibility |
|---|---|
| OneLake | Centralized storage |
| Fabric Lakehouse | Bronze and Silver |
| Fabric Warehouse | Gold analytical layer |
| Fabric Data Factory | Batch ingestion and orchestration |
| Fabric Notebooks | Spark transformations |
| Fabric Eventstream | Real-time ingestion and routing |
| Fabric Eventhouse | Real-time telemetry storage and querying |
| KQL Database | Telemetry querying and analysis |
| Power BI | Reports and dashboards |
| Semantic Models | Governed business consumption |
| TMDL | Semantic model source definitions |
| Activator | Event-driven alerts and actions |
| Git integration | Source control |
| Deployment Pipelines | Environment promotion |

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

The platform will separate environments and data layers.

## 5.1 Proposed Workspaces

### Development

- RCD_BRONZE_DEV
- RCD_SILVER_DEV
- RCD_GOLD_DEV
- RCD_BI_DEV

### Quality Assurance

- RCD_BRONZE_QA
- RCD_SILVER_QA
- RCD_GOLD_QA
- RCD_BI_QA

### Production

- RCD_BRONZE_PRD
- RCD_SILVER_PRD
- RCD_GOLD_PRD
- RCD_BI_PRD

Additional operational resources may be organized into dedicated workspaces when needed.

## 5.2 Workspace Responsibilities

| Workspace | Responsibilities |
|---|---|
| Bronze | Raw ingestion and preservation |
| Silver | Standardization and reconciliation |
| Gold | Enterprise analytical Warehouse |
| BI | Semantic models and reports |

The architecture should avoid unnecessary workspace proliferation.

Access permissions must follow the principle of least privilege.

---

# 6. Ingestion Architecture

## 6.1 Metadata-Driven Ingestion Framework

The platform must implement a reusable metadata-driven ingestion framework.

Instead of creating an independent pipeline for every source table, the framework will use centralized configuration to control extraction, loading, and execution.

### Proposed ingestion metadata

`bronze.metadata.ingestion_config`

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
| last_watermark | Last successful position |
| is_active | Execution status |
| frequency | Expected frequency |
| execution_group | Pipeline grouping |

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
| Full load | Initial ingestion and small reference datasets |
| Incremental | Tables with reliable update timestamps |
| CDC | Databases and connectors supporting change capture |
| Snapshot | Periodic state-based datasets |
| Streaming | Continuous logs, traces, and metrics |

PostgreSQL and SQL Server should use CDC where supported and appropriate.

Watermark-based extraction will be the fallback for sources and tables where CDC is unavailable or unsuitable.

MongoDB will use a compatible change-stream or incremental extraction strategy after validation.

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
|   +-- rcd_erp/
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

Each ingestion process should capture:

- `_source_system`
- `_source_schema`
- `_source_table`
- `_ingestion_timestamp`
- `_batch_id`
- `_source_file`
- `_record_hash`
- `_operation_type`

These fields will provide lineage, auditability, and traceability.

Raw source payloads must be preserved separately from ingestion metadata whenever exact source fidelity is required.

## 7.4 Bronze Requirements

- Preserve original source values.
- Preserve source identifiers.
- Capture ingestion timestamps.
- Support historical reprocessing.
- Support idempotent ingestion.
- Support failed-load recovery.
- Track schema evolution.
- Maintain ingestion execution history.
- Avoid applying business transformations.

---

# 8. Silver Layer — Standardization and Reconciliation

## 8.1 Objective

Create a standardized, trusted representation of the RCD business.

Silver is responsible for reconciling entities across different operational systems.

## 8.2 Business Domains

| Domain | Main datasets |
|---|---|
| Customer | customers, leads, social_accounts, reviews |
| Product | products, order_items, shopping_cart_events |
| Sales | orders, payments, invoices, returns |
| Finance | transactions, expenses, budgets, fx_rates |
| Inventory | stock_movements, inventory_snapshots, warehouses |
| Operations | production_runs, quality_checks, maintenance_events |
| Workforce | employees, attendance, performance_reviews |
| Marketing | campaigns, campaign_events, social_posts, social_ad_spend |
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

Proposed fields:

- customer_sk
- customer_business_id
- source_system
- source_customer_id
- matching_rule
- matching_confidence
- valid_from
- valid_to
- is_current

Matching rules must be formally defined.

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

FactSales:

- DateKey
- CustomerKey
- ProductKey
- StoreKey
- EmployeeKey
- ChannelKey
- OrderKey
- Quantity
- SalesAmount
- DiscountAmount
- CostAmount

Related dimensions:

- DimDate
- DimCustomer
- DimProduct
- DimStore
- DimEmployee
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
- Owns Social Accounts.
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

## 13.2 Row-Level Security

The platform must support dynamic RLS using Microsoft Entra identities.

Example security table:

`DimUserAccess`

| UserEmail | StoreKey | Role |
|---|---:|---|
| manager1@rcd.com | 101 | StoreManager |
| manager1@rcd.com | 102 | StoreManager |
| manager2@rcd.com | 201 | StoreManager |
| finance@rcd.com | 0 | Finance |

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
+-- infrastructure/
|   +-- environments/
|   +-- connections/
|   +-- deployment/
|
+-- ingestion/
|   +-- pipelines/
|   +-- metadata/
|   +-- connectors/
|
+-- bronze/
|   +-- notebooks/
|
+-- silver/
|   +-- notebooks/
|   +-- transformations/
|   +-- quality/
|
+-- gold/
|   +-- ddl/
|   +-- procedures/
|   +-- dimensions/
|   +-- facts/
|
+-- semantic-models/
|   +-- enterprise/
|   +-- sales/
|   +-- finance/
|   +-- operations/
|
+-- ontology/
|   +-- entities/
|   +-- relationships/
|   +-- metrics/
|   +-- definitions/
|
+-- reports/
|
+-- tests/
|   +-- ingestion/
|   +-- data-quality/
|   +-- reconciliation/
|   +-- semantic-model/
|   +-- security/
|
+-- docs/
    +-- architecture/
    +-- data-dictionary/
    +-- runbooks/
```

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

- Git integration.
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

GitHub Actions and Azure DevOps are candidate implementations.

The final platform must distinguish artifact deployment from environment-specific connection, credential, and schedule configuration.

---

# 15. Observability and Data Quality

## 15.1 Objective

Provide visibility into ingestion, transformations, data freshness, quality, and operational performance.

The existing Loki, Tempo, Prometheus, and Grafana ecosystem should be reused where appropriate.

## 15.2 Operational Metadata

Proposed operational database or Fabric operational layer:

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

## Phase 1 — Architecture and Foundation

- Finalize technical architecture.
- Define Fabric workspaces.
- Configure environments.
- Establish Git integration.
- Configure connectivity.
- Create Bronze, Silver, and Gold resources.
- Define security foundations.

**Deliverable:** Operational Fabric foundation.

## Phase 2 — Source Ingestion

- Connect PostgreSQL.
- Connect SQL Server.
- Connect MongoDB.
- Connect S3 and external files.
- Implement metadata-driven ingestion.
- Establish watermark management.
- Validate all 55 datasets.

**Deliverable:** Automated ingestion framework.

## Phase 3 — Real-Time Intelligence

- Configure OpenTelemetry exporters.
- Evaluate Event Hubs.
- Implement Eventstream.
- Implement Eventhouse.
- Route historical telemetry to Lakehouse.
- Implement KQL queries.
- Create operational dashboards.
- Validate latency and recovery.

**Deliverable:** Real-time observability platform.

## Phase 4 — Silver Engineering

- Standardize schemas.
- Establish canonical entities.
- Implement deduplication.
- Define reconciliation rules.
- Implement data quality.
- Establish historical tracking.

**Deliverable:** Trusted Silver data layer.

## Phase 5 — Enterprise Warehouse

- Define fact table grains.
- Design dimensions.
- Implement conformed dimensions.
- Implement fact tables.
- Establish surrogate keys.
- Implement SCD Type 2.
- Validate business metrics.

**Deliverable:** Enterprise Gold Warehouse.

## Phase 6 — Semantic and Governance

- Create semantic models.
- Implement TMDL.
- Define business ontology.
- Implement RLS and OLS.
- Develop Power BI reports.
- Validate business definitions.
- Validate security.

**Deliverable:** Governed analytical consumption layer.

## Phase 7 — Production and CI/CD

- Automate deployments.
- Implement integration tests.
- Validate performance.
- Implement monitoring.
- Configure production schedules.
- Establish operational runbooks.

**Deliverable:** Production-ready enterprise data platform.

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
| PostgreSQL | CDC where supported, watermark fallback |
| SQL Server | CDC where supported, watermark fallback |
| MongoDB | Compatible incremental/change-stream extraction |
| External files | Native connectors and OneLake shortcuts where appropriate |
| Real-time ingestion | OpenTelemetry + Eventstream |
| Streaming transport | Event Hubs where justified |
| Real-time storage | Fabric Eventhouse |
| Historical telemetry | Bronze Lakehouse |
| Transformation | PySpark / Spark SQL |
| Warehouse development | T-SQL |
| Semantic layer | Power BI + TMDL |
| Business ontology | Independent metadata artifact |
| Security | Entra ID + OneLake/Warehouse security + RLS/OLS |
| CI/CD | GitHub Actions or Azure DevOps |
| Monitoring | Fabric monitoring + existing Grafana ecosystem |

---

# 20. Open Architectural Decisions

These questions must be resolved before the final technical implementation specification.

1. **Database connectivity:** Dedicated On-premises Data Gateway VM or VNet Data Gateway?
2. **Ingestion strategy:** Hybrid Mirroring + Pipelines + custom connectors, or Pipelines for all database sources?
3. **Gold architecture:** One enterprise Warehouse with domain schemas, or multiple domain Warehouses?
4. **CI/CD:** GitHub Actions or Azure DevOps?
5. **Delivery strategy:** Enterprise architecture from the beginning or incremental MVP?
6. **Streaming transport:** Event Hubs, direct Eventhouse ingestion, or a hybrid approach?
7. **Telemetry retention:** Eventhouse for real-time and Lakehouse for long-term historical data, or another arrangement?
8. **Real-time consumption:** Real-Time Dashboards and Power BI historical reporting, or a narrower initial scope?
9. **Capacity:** Which Fabric capacity SKU and workload allocation are appropriate?
10. **Retention and SLAs:** What are the required historical retention periods, freshness targets, and recovery objectives?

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