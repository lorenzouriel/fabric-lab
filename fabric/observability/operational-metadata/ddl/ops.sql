-- RCD_OPERATIONS: run history, errors and quality results (PRD §15.2).
-- Safe to rerun: each object is created only if it does not exist.
-- Not yet created: reconciliation_results, schema_change_history, data_freshness.
-- They are added when the first job writes to them.

IF SCHEMA_ID('ops') IS NULL
    EXEC('CREATE SCHEMA ops');
GO

-- One row per pipeline run.
IF OBJECT_ID('ops.pipeline_execution') IS NULL
CREATE TABLE ops.pipeline_execution (
    run_id          varchar(64)   NOT NULL,
    pipeline_name   varchar(256)  NOT NULL,
    execution_group varchar(100)  NULL,
    status          varchar(20)   NOT NULL,
    started_at      datetime2(6)  NOT NULL,
    ended_at        datetime2(6)  NULL,
    CONSTRAINT pk_pipeline_execution PRIMARY KEY (run_id),
    CONSTRAINT ck_pipeline_execution_status
        CHECK (status IN ('running', 'succeeded', 'failed', 'cancelled'))
);
GO

-- One row per table loaded in a run. batch_id is written to Bronze as _batch_id.
IF OBJECT_ID('ops.ingestion_execution') IS NULL
CREATE TABLE ops.ingestion_execution (
    batch_id        varchar(64)   NOT NULL,
    run_id          varchar(64)   NOT NULL,
    target_path     varchar(400)  NOT NULL,
    load_strategy   varchar(20)   NOT NULL,
    status          varchar(20)   NOT NULL,
    watermark_from  datetime2(6)  NULL,
    watermark_to    datetime2(6)  NULL,
    rows_read       bigint        NULL,
    rows_written    bigint        NULL,
    started_at      datetime2(6)  NOT NULL,
    ended_at        datetime2(6)  NULL,
    CONSTRAINT pk_ingestion_execution PRIMARY KEY (batch_id),
    CONSTRAINT fk_ingestion_execution_run
        FOREIGN KEY (run_id) REFERENCES ops.pipeline_execution (run_id),
    CONSTRAINT ck_ingestion_execution_status
        CHECK (status IN ('running', 'succeeded', 'failed', 'cancelled'))
);
GO

-- One row per failure. batch_id is null when the run failed before any table started.
IF OBJECT_ID('ops.pipeline_errors') IS NULL
CREATE TABLE ops.pipeline_errors (
    error_id        bigint IDENTITY(1, 1) NOT NULL,
    run_id          varchar(64)   NOT NULL,
    batch_id        varchar(64)   NULL,
    activity_name   varchar(256)  NULL,
    error_code      varchar(100)  NULL,
    error_message   varchar(max)  NOT NULL,
    occurred_at     datetime2(6)  NOT NULL,
    CONSTRAINT pk_pipeline_errors PRIMARY KEY (error_id),
    CONSTRAINT fk_pipeline_errors_run
        FOREIGN KEY (run_id) REFERENCES ops.pipeline_execution (run_id)
);
GO

-- One row per quality check evaluated.
IF OBJECT_ID('ops.data_quality_results') IS NULL
CREATE TABLE ops.data_quality_results (
    result_id       bigint IDENTITY(1, 1) NOT NULL,
    run_id          varchar(64)   NOT NULL,
    target_path     varchar(400)  NOT NULL,
    check_name      varchar(256)  NOT NULL,
    check_type      varchar(30)   NOT NULL,
    status          varchar(10)   NOT NULL,
    rows_checked    bigint        NULL,
    rows_failed     bigint        NULL,
    checked_at      datetime2(6)  NOT NULL,
    CONSTRAINT pk_data_quality_results PRIMARY KEY (result_id),
    CONSTRAINT ck_data_quality_results_check_type
        CHECK (check_type IN ('completeness', 'uniqueness', 'validity',
                              'referential_integrity', 'consistency', 'freshness')),
    CONSTRAINT ck_data_quality_results_status
        CHECK (status IN ('passed', 'warning', 'failed'))
);
GO
