CREATE TABLE IF NOT EXISTS processed_event (
    event_id     UUID PRIMARY KEY,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Copie locale des leads, construite uniquement à partir des évènements Kafka.
CREATE TABLE IF NOT EXISTS lead_fact (
    lead_id       UUID PRIMARY KEY,
    customer_id   UUID NOT NULL,
    customer_name TEXT NOT NULL,
    model         TEXT NOT NULL,
    model_price   NUMERIC(12, 2) NOT NULL,
    showroom      TEXT NOT NULL,
    source        TEXT NOT NULL,
    budget        NUMERIC(12, 2),
    status        TEXT NOT NULL,
    amount        NUMERIC(12, 2),
    updated_at    TIMESTAMPTZ NOT NULL
);

CREATE TABLE IF NOT EXISTS appointment_fact (
    appointment_id UUID PRIMARY KEY,
    customer_id    UUID NOT NULL,
    type           TEXT NOT NULL,
    showroom       TEXT NOT NULL,
    status         TEXT NOT NULL,
    updated_at     TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS appointment_fact_customer_idx ON appointment_fact (customer_id);

CREATE TABLE IF NOT EXISTS customer_fact (
    customer_id UUID PRIMARY KEY,
    city        TEXT NOT NULL
);
