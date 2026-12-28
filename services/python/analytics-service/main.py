"""analytics-service : construit ses statistiques à partir des évènements Kafka."""
import os
from datetime import datetime, timezone

from fastapi import Query
from prometheus_client import Counter

from common import create_app, first_time, pool
from scoring import score, temperature

SCORING_MODEL = os.getenv("SCORING_MODEL", "v1")
app = create_app("analytics-service")
EVENTS = Counter("crm_events_consumed", "Évènements métier consommés", ["type"])
SCORES = Counter("crm_scoring_requests", "Demandes de score par version du modèle", ["model"])


@app.get("/api/analytics/leads")
def hot_leads(limit: int = Query(20, ge=1, le=200)):
    """Leads ouverts, les plus prometteurs d'abord. Le score est calculé par la version qui répond."""
    with pool.connection() as db:
        leads = db.execute(
            """SELECT l.*,
                      (SELECT count(*) FROM appointment_fact a WHERE a.customer_id = l.customer_id
                         AND a.type = 'TEST_DRIVE' AND a.status = 'DONE') AS test_drives_done,
                      (SELECT count(*) FROM appointment_fact a WHERE a.customer_id = l.customer_id
                         AND a.type = 'MAINTENANCE' AND a.status = 'DONE') AS maintenance_visits
               FROM lead_fact l WHERE l.status NOT IN ('WON', 'LOST')
               ORDER BY l.updated_at DESC LIMIT 2000"""
        ).fetchall()
    now = datetime.now(timezone.utc)
    items = []
    for lead in leads:
        points = score(lead, now, SCORING_MODEL)
        items.append({
            "leadId": lead["lead_id"], "customerId": lead["customer_id"], "customerName": lead["customer_name"],
            "model": lead["model"], "showroom": lead["showroom"], "status": lead["status"],
            "score": points, "temperature": temperature(points),
        })
    items.sort(key=lambda item: item["score"], reverse=True)
    SCORES.labels(SCORING_MODEL).inc()
    return {"scoringModel": SCORING_MODEL, "items": items[:limit]}


@app.get("/api/analytics/kpis")
def kpis():
    with pool.connection() as db:
        leads = db.execute(
            """SELECT count(*) FILTER (WHERE status NOT IN ('WON', 'LOST')) AS "openLeads",
                      count(*) FILTER (WHERE status = 'WON') AS "sales",
                      coalesce(sum(amount) FILTER (WHERE status = 'WON'), 0)::float AS "revenue",
                      (count(*) FILTER (WHERE status = 'WON'))::float
                        / nullif(count(*) FILTER (WHERE status IN ('WON', 'LOST')), 0) AS "winRate"
               FROM lead_fact"""
        ).fetchone()
        customers = db.execute("SELECT count(*) AS customers FROM customer_fact").fetchone()
        drives = db.execute(
            """SELECT count(*) AS "testDrives" FROM appointment_fact
               WHERE type = 'TEST_DRIVE' AND status <> 'CANCELLED'"""
        ).fetchone()
    return leads | customers | drives


@app.get("/api/analytics/showrooms")
def showrooms():
    with pool.connection() as db:
        return db.execute(
            """SELECT showroom, count(*) FILTER (WHERE status = 'WON') AS sales,
                      coalesce(sum(amount) FILTER (WHERE status = 'WON'), 0)::float AS revenue,
                      count(*) FILTER (WHERE status NOT IN ('WON', 'LOST')) AS "openLeads"
               FROM lead_fact GROUP BY showroom ORDER BY revenue DESC, showroom"""
        ).fetchall()


@app.get("/dapr/subscribe", include_in_schema=False)
def subscribe():
    return [{"pubsubname": "events", "topic": t, "route": "/events"} for t in ("customers", "leads", "appointments")]


@app.post("/events", include_in_schema=False)
def receive(message: dict):
    event = message["data"]
    family = event["type"].split(".")[0]
    with pool.connection() as db:
        if first_time(db, event["eventId"]):
            HANDLERS[family](db, event["payload"], event["occurredAt"])
            EVENTS.labels(event["type"]).inc()
    return {"status": "SUCCESS"}


def on_customer(db, p: dict, _at: str) -> None:
    db.execute(
        """INSERT INTO customer_fact VALUES (%s, %s)
           ON CONFLICT (customer_id) DO UPDATE SET city = excluded.city""",
        (p["id"], p["city"]),
    )


def on_lead(db, p: dict, at: str) -> None:
    db.execute(
        """INSERT INTO lead_fact VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
           ON CONFLICT (lead_id) DO UPDATE SET status = excluded.status, amount = excluded.amount,
               updated_at = excluded.updated_at
           WHERE lead_fact.updated_at <= excluded.updated_at""",
        (p["id"], p["customerId"], p["customerName"], p["model"], p["modelPrice"], p["showroom"],
         p["source"], p["budget"], p["status"], p["amount"], at),
    )


def on_appointment(db, p: dict, at: str) -> None:
    db.execute(
        """INSERT INTO appointment_fact VALUES (%s, %s, %s, %s, %s, %s)
           ON CONFLICT (appointment_id) DO UPDATE SET status = excluded.status, updated_at = excluded.updated_at
           WHERE appointment_fact.updated_at <= excluded.updated_at""",
        (p["id"], p["customerId"], p["type"], p["showroom"], p["status"], at),
    )


HANDLERS = {"customer": on_customer, "lead": on_lead, "appointment": on_appointment}
