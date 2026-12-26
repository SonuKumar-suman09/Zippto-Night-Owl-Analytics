-- Zippto Night Owl Analytics: Warehouse Schema (v1.1)

CREATE TABLE IF NOT EXISTS raw_orders (
    order_id           VARCHAR PRIMARY KEY,
    customer_id        VARCHAR NOT NULL,
    store_id           VARCHAR NOT NULL,
    rider_id           VARCHAR NOT NULL,
    city               VARCHAR NOT NULL,
    created_at         VARCHAR NOT NULL,
    source_system      VARCHAR NOT NULL,
    status             VARCHAR NOT NULL,
    gmv                DOUBLE NOT NULL,
    discount           DOUBLE NOT NULL,
    delivery_fee       DOUBLE NOT NULL,
    promo_code         VARCHAR,
    promised_minutes   INTEGER NOT NULL,
    delivered_minutes  DOUBLE,
    is_test            BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id        VARCHAR PRIMARY KEY,
    city               VARCHAR NOT NULL,
    signup_date        DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS stores (
    store_id           VARCHAR PRIMARY KEY,
    city               VARCHAR NOT NULL,
    night_enabled      BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS riders (
    rider_id           VARCHAR PRIMARY KEY,
    city               VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS experiment_assignment (
    customer_id        VARCHAR PRIMARY KEY,
    experiment_group   VARCHAR NOT NULL,
    assigned_at        DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS cost_rider_by_hour (
    hour                  INTEGER PRIMARY KEY,
    rider_cost_per_order  DOUBLE NOT NULL
);
