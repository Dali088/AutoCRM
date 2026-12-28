"""notification-service : consomme la file RabbitMQ et simule l'envoi d'e-mails."""
import logging

from fastapi import Query
from prometheus_client import Counter

from common import create_app, pool

log = logging.getLogger("uvicorn.error")
app = create_app("notification-service")
SENT = Counter("crm_notifications", "Notifications traitées", ["status"])

# Adresse de démonstration : l'envoi échoue toujours, ce qui montre les reprises puis la file des échecs.
FAILING_DOMAIN = "@echec.test"


class SendError(Exception):
    pass


def send_email(recipient: str, subject: str) -> None:
    """Envoi simulé. Remplacer par un vrai client SMTP ou SMS en production."""
    if recipient.endswith(FAILING_DOMAIN):
        raise SendError(f"le serveur de {recipient} refuse le message")
    log.info("E-mail envoyé à %s : %s", recipient, subject)


def store(event: dict, status: str) -> None:
    p = event["payload"]
    with pool.connection() as db:
        inserted = db.execute(
            """INSERT INTO notification (event_id, customer_id, recipient, subject, body, status)
               VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT DO NOTHING""",
            (event["eventId"], p["customerId"], p["recipient"], p["subject"], p["body"], status),
        ).rowcount
    if inserted:
        SENT.labels(status).inc()


@app.get("/api/notifications")
def list_notifications(limit: int = Query(50, ge=1, le=200)):
    with pool.connection() as db:
        return db.execute(
            """SELECT event_id AS id, customer_id AS "customerId", recipient, subject, body, status,
                      created_at AS "createdAt"
               FROM notification ORDER BY created_at DESC LIMIT %s""",
            (limit,),
        ).fetchall()


@app.get("/dapr/subscribe", include_in_schema=False)
def subscribe():
    return [
        {"pubsubname": "tasks", "topic": "notifications", "route": "/tasks/send", "deadLetterTopic": "notifications-failed"},
        {"pubsubname": "tasks", "topic": "notifications-failed", "route": "/tasks/failed"},
    ]


@app.post("/tasks/send", include_in_schema=False)
def send(message: dict):
    event = message["data"]
    try:
        send_email(event["payload"]["recipient"], event["payload"]["subject"])
    except SendError as error:
        # RETRY : Dapr relivre selon dapr/components/resiliency.yaml, puis utilise la file des échecs.
        log.warning("Envoi impossible : %s", error)
        return {"status": "RETRY"}
    store(event, "SENT")
    return {"status": "SUCCESS"}


@app.post("/tasks/failed", include_in_schema=False)
def failed(message: dict):
    store(message["data"], "FAILED")
    return {"status": "SUCCESS"}
