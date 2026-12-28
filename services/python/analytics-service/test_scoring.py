from datetime import datetime, timedelta, timezone
from decimal import Decimal

from scoring import score, temperature

NOW = datetime(2027, 1, 10, tzinfo=timezone.utc)


def lead(**changes):
    return {
        "status": "NEW", "source": "WEB", "budget": None, "model_price": Decimal(100),
        "test_drives_done": 0, "maintenance_visits": 0, "updated_at": NOW, **changes,
    }


def test_new_web_lead_is_cold():
    assert score(lead(), NOW) == 25
    assert temperature(25) == "COLD"


def test_serious_buyer_is_hot():
    buyer = lead(status="NEGOTIATION", source="SHOWROOM", budget=Decimal(120), test_drives_done=1)
    assert score(buyer, NOW) == 100
    assert temperature(100) == "HOT"


def test_forgotten_lead_cools_down():
    assert score(lead(updated_at=NOW - timedelta(days=30)), NOW) == 0


def test_budget_thresholds():
    assert score(lead(budget=Decimal(100)), NOW) == 45
    assert score(lead(budget=Decimal(85)), NOW) == 35
    assert score(lead(budget=Decimal(84)), NOW) == 25


def test_v2_rewards_workshop_loyalty():
    loyal = lead(maintenance_visits=2)
    assert score(loyal, NOW, "v2") == score(loyal, NOW, "v1") + 10
