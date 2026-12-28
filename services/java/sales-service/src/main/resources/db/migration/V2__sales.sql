CREATE TABLE car_model (
    code  TEXT PRIMARY KEY,
    name  TEXT NOT NULL,
    price NUMERIC(12, 2) NOT NULL
);
-- Marque et modèles fictifs, prix en dinars tunisiens.
INSERT INTO car_model VALUES
    ('CITY',  'Atlas City',  48900),
    ('CROSS', 'Atlas Cross', 89500),
    ('EONE',  'Atlas E-One', 124900);

CREATE TABLE lead (
    id            UUID PRIMARY KEY,
    customer_id   UUID NOT NULL,          -- référence vers customer-service, pas de clé étrangère
    customer_name TEXT NOT NULL,
    customer_email TEXT NOT NULL,
    model_code    TEXT NOT NULL REFERENCES car_model (code),
    showroom      TEXT NOT NULL,
    source        TEXT NOT NULL,
    budget        NUMERIC(12, 2),
    status        TEXT NOT NULL,
    amount        NUMERIC(12, 2),         -- montant du dernier devis
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX lead_status_idx ON lead (status, updated_at DESC);
-- Un seul lead ouvert par client et par modèle, même si deux évènements arrivent en même temps.
CREATE UNIQUE INDEX lead_open_uq ON lead (customer_id, model_code) WHERE status NOT IN ('WON', 'LOST');

CREATE TABLE quote (
    id         UUID PRIMARY KEY,
    lead_id    UUID NOT NULL REFERENCES lead (id),
    price      NUMERIC(12, 2) NOT NULL,
    discount   NUMERIC(5, 2) NOT NULL,
    total      NUMERIC(12, 2) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX quote_lead_idx ON quote (lead_id, created_at DESC);
