#!/usr/bin/env python3
"""Outils de démonstration (bibliothèque standard uniquement).

  crm.py seed            crée des clients et des ventes d'exemple
  crm.py test            vérifie tout le parcours, de l'API jusqu'aux évènements
  crm.py load [secondes] simule le lancement d'un modèle : afflux de demandes d'essai

L'adresse vient de CRM_URL (http://localhost:8500 = Docker Compose, http://localhost:8600 = Kubernetes).
"""
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

BASE = os.getenv("CRM_URL", "http://localhost:8500")
SHOWROOMS = ["TUNIS", "SOUSSE", "SFAX", "BIZERTE", "GABES"]
MODELS = ["CITY", "CROSS", "EONE"]


def call(method, path, body=None):
    """Retourne (code HTTP, réponse JSON)."""
    request = urllib.request.Request(
        f"{BASE}/api{path}", method=method, data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            text = response.read()
            return response.status, json.loads(text) if text else None
    except urllib.error.HTTPError as error:
        return error.code, None
    except OSError:
        return 0, None


def ok(method, path, body=None):
    status, data = call(method, path, body)
    if not 200 <= status < 300:
        sys.exit(f"ÉCHEC : {method} {path} a répondu {status}")
    return data


def slot(days, hour):
    """Créneau valide dans `days` jours (le dimanche est décalé au lundi)."""
    day = datetime.now().replace(minute=0, second=0, microsecond=0) + timedelta(days=days)
    if day.weekday() == 6:
        day += timedelta(days=1)
    return day.replace(hour=hour).isoformat()


def new_customer(first, last, email=None, city="Tunis"):
    return ok("POST", "/customers", {
        "firstName": first, "lastName": last, "city": city, "phone": f"2{random.randint(0, 9999999):07d}",
        "email": email or f"{first}.{last}.{uuid.uuid4().hex[:6]}@exemple.test".lower().replace(" ", "")})


def seed():
    names = [("Amine", "Trabelsi", "Tunis"), ("Sarra", "Ben Salah", "Sousse"), ("Youssef", "Gharbi", "Sfax"),
             ("Ines", "Mejri", "Bizerte"), ("Karim", "Jaziri", "Gabès"), ("Nour", "Hammami", "Tunis"),
             ("Mehdi", "Chebbi", "Sousse"), ("Rim", "Ayari", "Sfax"), ("Walid", "Zouari", "Tunis"),
             ("Leila", "Mansour", "Bizerte")]
    for i, (first, last, city) in enumerate(names):
        customer = new_customer(first, last, city=city)
        lead = ok("POST", "/leads", {
            "customerId": customer["id"], "modelCode": MODELS[i % 3], "showroom": SHOWROOMS[i % 5],
            "source": ["WEB", "PHONE", "SHOWROOM"][i % 3], "budget": [50000, 80000, 130000][i % 3]})
        if i % 3 != 0:
            ok("POST", f"/leads/{lead['id']}/quotes", {"discount": i % 5})
        if i in (2, 4, 7, 8):
            ok("PATCH", f"/leads/{lead['id']}/status", {"status": "WON"})
        if i == 5:
            ok("PATCH", f"/leads/{lead['id']}/status", {"status": "LOST"})
        if i in (0, 3, 9):
            ok("POST", "/appointments", {"customerId": customer["id"], "type": "MAINTENANCE" if i == 9 else "TEST_DRIVE",
                                         "modelCode": MODELS[i % 3], "showroom": SHOWROOMS[i % 5],
                                         "startAt": slot(random.randint(2, 40), 8 + i)})
    print(f"{len(names)} clients créés avec leurs leads et leurs rendez-vous.")


def check(label, condition):
    print(("  OK     " if condition else "  ÉCHEC  ") + label)
    if not condition:
        sys.exit(1)


def eventually(label, probe, timeout=45):
    """Attend un effet asynchrone (évènement Kafka ou tâche RabbitMQ)."""
    end = time.time() + timeout
    while time.time() < end:
        if probe():
            return check(label, True)
        time.sleep(0.5)
    check(label, False)


def test():
    print(f"Tests sur {BASE}")
    c = new_customer("Test", "Parcours")
    cid = c["id"]
    body = {k: c[k] for k in ("firstName", "lastName", "email", "phone", "city")}
    check("e-mail en double refusé (409)", call("POST", "/customers", body)[0] == 409)
    check("client invalide refusé (400)", call("POST", "/customers", {**body, "email": "x"})[0] == 400)
    ok("GET", f"/customers/{cid}")
    ok("PUT", f"/customers/{cid}", {**body, "city": "Sfax"})
    check("le cache Redis est invalidé après modification", ok("GET", f"/customers/{cid}")["city"] == "Sfax")

    start = None
    booking = {"customerId": cid, "type": "TEST_DRIVE", "modelCode": "CROSS", "showroom": "SFAX"}
    for _ in range(50):  # créneau encore libre
        start = slot(random.randint(100, 900), random.randint(8, 17))
        status, appointment = call("POST", "/appointments", {**booking, "startAt": start})
        if status == 201:
            break
    check("essai réservé", status == 201)
    past = (datetime.now() - timedelta(days=1)).replace(hour=10, minute=0, second=0, microsecond=0).isoformat()
    check("créneau passé refusé (422)", call("POST", "/appointments", {**booking, "startAt": past})[0] == 422)
    check("client inconnu refusé (422)",
          call("POST", "/appointments", {**booking, "customerId": str(uuid.uuid4()), "startAt": start})[0] == 422)
    with ThreadPoolExecutor(10) as threads:
        codes = Counter(threads.map(lambda _: call("POST", "/appointments", {**booking, "startAt": start})[0], range(10)))
    check(f"pas de surréservation avec 10 demandes simultanées {dict(codes)}", codes[201] <= 2 and codes[409] >= 8
          and codes[201] + codes[409] == 10)

    def lead():
        return next((l for l in ok("GET", "/leads?status=TEST_DRIVE&limit=200") if l["customerId"] == cid), None)
    eventually("Kafka : l'essai a créé un lead dans sales-service", lead)
    lid = lead()["id"]
    check("vente sans devis refusée (409)", call("PATCH", f"/leads/{lid}/status", {"status": "WON"})[0] == 409)
    quoted = ok("POST", f"/leads/{lid}/quotes", {"discount": 10})
    check("devis calculé (89 500 - 10 %)", quoted["amount"] == 80550)
    ok("PATCH", f"/appointments/{appointment['id']}/status", {"status": "DONE"})
    eventually("Kafka : analytics-service classe le lead", lambda: any(
        l["leadId"] == lid and l["status"] == "NEGOTIATION" for l in ok("GET", "/analytics/leads?limit=200")["items"]))
    ok("PATCH", f"/leads/{lid}/status", {"status": "WON"})
    check("un lead gagné est définitif (409)", call("PATCH", f"/leads/{lid}/status", {"status": "LOST"})[0] == 409)
    eventually("Kafka : la voiture vendue est dans la fiche client",
               lambda: len(ok("GET", f"/customers/{cid}/vehicles")) == 1)
    eventually("RabbitMQ : confirmation, devis et félicitations envoyés", lambda: {
        "Rendez-vous confirmé", "Votre devis Atlas Cross", "Félicitations !"} <= {
        n["subject"] for n in ok("GET", "/notifications?limit=200") if n["customerId"] == cid})

    bad = new_customer("Adresse", "Refusee", f"{uuid.uuid4().hex[:8]}@echec.test")
    lead2 = ok("POST", "/leads", {"customerId": bad["id"], "modelCode": "CITY", "showroom": "TUNIS", "source": "WEB"})
    ok("POST", f"/leads/{lead2['id']}/quotes", {"discount": 0})
    eventually("RabbitMQ : après les reprises, l'envoi refusé va dans la file des échecs", lambda: any(
        n["customerId"] == bad["id"] and n["status"] == "FAILED" for n in ok("GET", "/notifications?limit=200")))
    print("Tous les tests sont passés.")


def load(seconds):
    customers = [new_customer("Prospect", f"N{i}")["id"] for i in range(40)]
    end = time.time() + seconds
    results, times = Counter(), []

    def visitor(_):
        while time.time() < end:
            t = time.time()
            status, _data = call("POST", "/appointments", {
                "customerId": random.choice(customers), "type": "TEST_DRIVE", "modelCode": "EONE",
                "showroom": random.choice(SHOWROOMS), "startAt": slot(random.randint(1, 700), random.randint(8, 17))})
            results[status] += 1
            times.append(time.time() - t)
    print(f"Lancement de l'Atlas E-One : demandes d'essai pendant {seconds} s sur {BASE}…")
    with ThreadPoolExecutor(int(os.getenv("CRM_USERS", "20"))) as threads:
        list(threads.map(visitor, range(int(os.getenv("CRM_USERS", "20")))))
    times.sort()
    print(f"{sum(results.values())} demandes, soit {sum(results.values()) / seconds:.0f} par seconde.")
    print(f"Réservées : {results[201]}   créneau complet : {results[409]}   "
          f"erreurs : {sum(n for s, n in results.items() if s not in (201, 409))}")
    print(f"Temps de réponse : médiane {times[len(times) // 2] * 1000:.0f} ms, "
          f"95 % sous {times[int(len(times) * .95)] * 1000:.0f} ms")


command = sys.argv[1] if len(sys.argv) > 1 else ""
if command == "seed":
    seed()
elif command == "test":
    test()
elif command == "load":
    load(int(sys.argv[2]) if len(sys.argv) > 2 else 120)
else:
    sys.exit(__doc__)
