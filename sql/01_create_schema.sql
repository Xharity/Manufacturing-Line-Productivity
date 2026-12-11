-- =====================================================================
-- 01  Star schema: Manufacturing Line Productivity
-- =====================================================================
CREATE OR REPLACE TABLE dim_product (
    product_code      VARCHAR PRIMARY KEY,
    flavour           VARCHAR NOT NULL,
    size              VARCHAR NOT NULL,
    min_batch_minutes INTEGER NOT NULL
);
CREATE OR REPLACE TABLE dim_operator (
    operator VARCHAR PRIMARY KEY
);
CREATE OR REPLACE TABLE dim_factor (
    factor_id      INTEGER PRIMARY KEY,
    factor         VARCHAR NOT NULL,
    operator_error BOOLEAN NOT NULL,
    cause_group    VARCHAR NOT NULL
);
CREATE OR REPLACE TABLE dim_date (
    date_key  DATE PRIMARY KEY,
    day_name  VARCHAR,
    day_label VARCHAR
);
CREATE OR REPLACE TABLE fact_batch (
    batch_id          INTEGER PRIMARY KEY,
    date_key          DATE NOT NULL,
    product_code      VARCHAR NOT NULL,
    operator          VARCHAR NOT NULL,
    start_time        TIME NOT NULL,
    end_time          TIME NOT NULL,
    crosses_midnight  BOOLEAN NOT NULL,
    batch_minutes     INTEGER NOT NULL,
    min_batch_minutes INTEGER NOT NULL,
    downtime_minutes  INTEGER NOT NULL
);
CREATE OR REPLACE TABLE fact_downtime (
    batch_id  INTEGER NOT NULL,
    factor_id INTEGER NOT NULL,
    minutes   INTEGER NOT NULL
);
