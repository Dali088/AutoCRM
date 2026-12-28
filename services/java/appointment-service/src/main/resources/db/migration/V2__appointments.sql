CREATE TABLE appointment (
    id             UUID PRIMARY KEY,
    customer_id    UUID NOT NULL,
    customer_name  TEXT NOT NULL,
    customer_email TEXT NOT NULL,
    type           TEXT NOT NULL,
    model_code     TEXT NOT NULL,
    model          TEXT NOT NULL,
    showroom       TEXT NOT NULL,
    start_at       TIMESTAMP NOT NULL,     -- heure locale de la concession
    status         TEXT NOT NULL,
    reminded       BOOLEAN NOT NULL DEFAULT false,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX appointment_slot_idx ON appointment (showroom, start_at) WHERE status <> 'CANCELLED';
CREATE INDEX appointment_start_idx ON appointment (start_at);
CREATE INDEX appointment_reminder_idx ON appointment (start_at) WHERE status = 'BOOKED' AND NOT reminded;
