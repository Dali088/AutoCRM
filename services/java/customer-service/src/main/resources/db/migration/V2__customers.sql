CREATE TABLE customer (
    id         UUID PRIMARY KEY,
    first_name TEXT NOT NULL,
    last_name  TEXT NOT NULL,
    email      TEXT NOT NULL,
    phone      TEXT NOT NULL,
    city       TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX customer_email_uq ON customer (lower(email));
CREATE INDEX customer_created_idx ON customer (created_at DESC);

CREATE TABLE vehicle (
    id           UUID PRIMARY KEY,
    customer_id  UUID NOT NULL REFERENCES customer (id),
    model        TEXT NOT NULL,
    plate        TEXT,
    purchased_on DATE NOT NULL
);
CREATE INDEX vehicle_customer_idx ON vehicle (customer_id);

-- Historique 360° : alimenté à la main (appel, visite) et par les évènements Kafka.
CREATE TABLE interaction (
    id          UUID PRIMARY KEY,
    customer_id UUID NOT NULL REFERENCES customer (id),
    type        TEXT NOT NULL,
    summary     TEXT NOT NULL,
    occurred_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX interaction_customer_idx ON interaction (customer_id, occurred_at DESC);
