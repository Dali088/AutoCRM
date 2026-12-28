-- Outbox : l'évènement est écrit dans la même transaction que la donnée métier,
-- puis publié vers Dapr par OutboxRelay. Rien n'est perdu si le broker est arrêté.
CREATE TABLE outbox_event (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pubsub     TEXT NOT NULL,
    topic      TEXT NOT NULL,
    event_key  TEXT NOT NULL,
    payload    TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Idempotence : un évènement livré deux fois n'est traité qu'une seule fois.
CREATE TABLE processed_event (
    event_id     UUID PRIMARY KEY,
    processed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
