"""Score d'un lead, de 0 à 100. Ce sont des règles lisibles, pas un modèle d'apprentissage.

v1 : version stable.
v2 : version candidate (déploiement canary Istio), qui valorise aussi la fidélité à l'atelier.
"""
from datetime import datetime

STATUS_POINTS = {"NEW": 10, "TEST_DRIVE": 30, "NEGOTIATION": 45}
SOURCE_POINTS = {"SHOWROOM": 15, "TEST_DRIVE": 15, "PHONE": 10, "WEB": 5}


def score(lead: dict, now: datetime, model: str = "v1") -> int:
    points = STATUS_POINTS.get(lead["status"], 0) + SOURCE_POINTS.get(lead["source"], 0)

    if lead["budget"] is not None:
        ratio = lead["budget"] / lead["model_price"]
        points += 20 if ratio >= 1 else 10 if ratio >= 0.85 else 0

    if lead["test_drives_done"] > 0:
        points += 10

    age_days = (now - lead["updated_at"]).days
    points += 10 if age_days <= 3 else 0 if age_days <= 14 else -15

    if model == "v2" and lead["maintenance_visits"] > 0:
        points += 10

    return max(0, min(100, points))


def temperature(points: int) -> str:
    return "HOT" if points >= 65 else "WARM" if points >= 40 else "COLD"
