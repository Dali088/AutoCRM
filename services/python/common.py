"""Outils partagés par les services Python : base PostgreSQL, santé et métriques."""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

pool = ConnectionPool(
    "host={DB_HOST} port={DB_PORT} dbname={DB_NAME} user={DB_USER} password={DB_PASSWORD}".format(
        **{"DB_HOST": "localhost", "DB_PORT": "5432", "DB_NAME": "crm", "DB_USER": "crm", "DB_PASSWORD": "crm", **os.environ}
    ),
    min_size=1,
    max_size=5,
    kwargs={"row_factory": dict_row},
    open=False,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    pool.open()
    pool.wait(timeout=60)
    with pool.connection() as db:
        # Un seul pod à la fois crée le schéma.
        db.execute("SELECT pg_advisory_xact_lock(1)")
        db.execute(Path(__file__).with_name("schema.sql").read_text())
    yield
    pool.close()


def create_app(title: str) -> FastAPI:
    app = FastAPI(title=title, lifespan=lifespan)

    @app.get("/health/live", include_in_schema=False)
    def live():
        return {"status": "UP"}

    @app.get("/health/ready", include_in_schema=False)
    def ready():
        with pool.connection(timeout=2) as db:
            db.execute("SELECT 1")
        return {"status": "UP"}

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app


def first_time(db, event_id: str) -> bool:
    """Faux si l'évènement a déjà été traité (Dapr peut livrer deux fois le même message)."""
    return db.execute(
        "INSERT INTO processed_event (event_id) VALUES (%s) ON CONFLICT DO NOTHING", (event_id,)
    ).rowcount == 1
