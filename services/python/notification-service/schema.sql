CREATE TABLE IF NOT EXISTS notification (
    event_id    UUID PRIMARY KEY,          -- clé = évènement : un message n'est envoyé qu'une fois
    customer_id UUID NOT NULL,
    recipient   TEXT NOT NULL,
    subject     TEXT NOT NULL,
    body        TEXT NOT NULL,
    status      TEXT NOT NULL,             -- SENT ou FAILED
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS notification_created_idx ON notification (created_at DESC);
