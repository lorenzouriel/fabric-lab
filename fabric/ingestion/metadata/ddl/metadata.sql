-- RCD_OPERATIONS: ingestion control tables (PRD §6, §15.2; ADR 0003, 0013).
-- Safe to rerun: each object is created only if it does not exist.
-- ingestion_config is loaded from fabric/ingestion/metadata/ingestion_config.csv at deploy time.
-- table_watermarks is owned by the pipelines at runtime and is never loaded from the CSV.

IF SCHEMA_ID('metadata') IS NULL
    EXEC('CREATE SCHEMA metadata');
GO

IF OBJECT_ID('metadata.ingestion_config') IS NULL
CREATE TABLE metadata.ingestion_config (
    source_system    varchar(100) NOT NULL,
    source_type      varchar(20)  NOT NULL,
    source_database  varchar(128) NULL,
    source_schema    varchar(128) NULL,
    source_object    varchar(256) NOT NULL,
    target_layer     varchar(20)  NOT NULL,
    target_path      varchar(400) NOT NULL,
    load_strategy    varchar(20)  NOT NULL,
    primary_key      varchar(400) NULL,
    watermark_column varchar(128) NULL,
    is_active        bit          NOT NULL,
    frequency        varchar(50)  NOT NULL,
    execution_group  varchar(100) NOT NULL,
    CONSTRAINT pk_ingestion_config PRIMARY KEY (target_path),
    CONSTRAINT ck_ingestion_config_source_type
        CHECK (source_type IN ('postgresql', 'sqlserver', 'mongodb', 'parquet', 'csv', 'xlsx', 'otel')),
    CONSTRAINT ck_ingestion_config_target_layer
        CHECK (target_layer IN ('bronze', 'eventhouse')),
    CONSTRAINT ck_ingestion_config_load_strategy
        CHECK (load_strategy IN ('full', 'incremental', 'cdc', 'snapshot', 'streaming'))
);
GO

IF OBJECT_ID('metadata.table_watermarks') IS NULL
CREATE TABLE metadata.table_watermarks (
    target_path      varchar(400) NOT NULL,
    watermark_column varchar(128) NOT NULL,
    last_watermark   datetime2(6) NULL,
    last_run_id      varchar(64)  NULL,
    updated_at       datetime2(6) NOT NULL
        CONSTRAINT df_table_watermarks_updated_at DEFAULT SYSUTCDATETIME(),
    CONSTRAINT pk_table_watermarks PRIMARY KEY (target_path)
);
GO
