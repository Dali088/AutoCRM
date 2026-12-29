# AutoCRM

**Déploiement d'un CRM cloud native basé sur une architecture microservices pour un réseau de concessionnaires automobiles.**

AutoCRM suit un client depuis sa première demande jusqu'à l'achat, puis à l'entretien de sa voiture :
prospect → essai → devis → vente → entretien. Le réseau compte cinq concessions (Tunis, Sousse, Sfax, Bizerte,
Gabès). La marque « Atlas » et ses modèles sont fictifs.

**Scénario principal :** la marque lance un nouveau modèle et les demandes d'essai affluent. Le CRM ajoute des pods
automatiquement, met les confirmations en file d'attente et indique aux vendeurs les clients à rappeler en premier.

## Architecture

```mermaid
flowchart LR
  U[Navigateur] --> G[Passerelle Istio]
  G --> W[web]
  G --> C[customer-service<br>Spring Boot]
  G --> S[sales-service<br>Spring Boot]
  G --> A[appointment-service<br>Spring Boot, autoscaling]
  G --> N[notification-service<br>Python]
  G --> L[analytics-service<br>Python]
  S -- REST --> C
  A -- REST --> C
  C --- DC[(PostgreSQL)]
  S --- DS[(PostgreSQL)]
  A --- DA[(PostgreSQL)]
  N --- DN[(PostgreSQL)]
  L --- DL[(PostgreSQL)]
  C -- Dapr state --> R[(Redis)]
  C & S & A -- Dapr pub/sub --> K{{Kafka}}
  K --> C & S & L
  S & A -- Dapr pub/sub --> Q{{RabbitMQ}}
  Q --> N
```

| Service | Rôle | Publie | Écoute |
|---|---|---|---|
| `customer-service` | Clients, véhicules, historique | `customers` | `leads`, `appointments` |
| `sales-service` | Leads, devis, pipeline de vente | `leads`, notifications | `appointments` |
| `appointment-service` | Essais et entretiens, 3 places par créneau | `appointments`, notifications | – |
| `notification-service` | Envoi simulé des e-mails | – | file `notifications` |
| `analytics-service` | Score des leads, indicateurs | – | les trois topics Kafka |

## Démarrer

Prérequis : Docker, `kubectl`, `curl`, Python 3, Linux ou WSL2 (x86-64). `k3d` et `helm` sont installés
automatiquement dans `.tools/`, sans `sudo`.

### Kubernetes (version complète)

```bash
./scripts/k8s-up.sh                                    # cluster + Istio + Dapr + application
export CRM_URL=http://localhost:8600
./scripts/crm.py seed                                  # données d'exemple
./scripts/crm.py test                                  # tests de bout en bout
```

- Application : <http://localhost:8600>
- Grafana : <http://localhost:8600/grafana/d/autocrm>
- Arrêter : `./scripts/k8s-down.sh` (données conservées), ou `--delete` pour tout supprimer

### Docker Compose (développement)

```bash
docker compose up -d --build                           # http://localhost:8500
docker compose --profile monitoring up -d              # avec Grafana sur http://localhost:3001
docker compose down                                    # ajouter -v pour effacer les données
```

RabbitMQ : <http://localhost:15673> (`autocrm` / `autocrm`). Cette version n'a ni Istio ni autoscaling.
Pour relancer un service arrêté : `docker compose restart sales-service` (et non `start`), qui relance aussi son sidecar. S'il a
redémarré seul après un crash : `docker compose restart sales-dapr`.

**Mémoire :** la version Kubernetes demande environ 5 Go libres ; `k8s-up.sh` le vérifie avant de commencer. Ne pas
lancer les deux versions en même temps, et arrêter les autres conteneurs lourds (Hadoop, Spark…).

**Avant une présentation :** lancer `k8s-up.sh` une première fois la veille. Les images et les charts sont ensuite sur
le disque, et `.tools/bin/k3d cluster start autocrm` redémarre tout en une à deux minutes.

## Démonstration

**Présentation visuelle (en anglais).** La page *Architecture* du CRM (<http://localhost:8600/architecture.html>) montre
le trajet des messages, étape par étape (boutons ou flèches du clavier) : parcours d'un client et panne d'un service.
*Live* envoie de vraies requêtes et observe chaque service ; *Replay* rejoue les durées d'une vraie exécution et
marche sans cluster, en ouvrant directement `services/web/architecture.html`.

Raccourci : `alias k='kubectl -n autocrm'`

**1. Le parcours d'un client.** Dans l'interface, créer un client puis réserver un essai. Sans autre action :
un lead apparaît dans *Ventes*, une confirmation dans *Notifications*, et l'historique du client se remplit.

**2. L'autoscaling.** Ouvrir Grafana, puis :

```bash
CRM_URL=http://localhost:8600 ./scripts/crm.py load 120
k get hpa,pods -l app=appointment-service -w           # dans un autre terminal
```

Le nombre de pods passe de 1 à 3, puis redescend environ une minute après la fin de la charge.

**3. La panne d'un service.** Les messages attendent dans RabbitMQ et rien n'est perdu.

```bash
k scale deploy notification-service --replicas=0
# réserver un rendez-vous dans l'interface : la réservation fonctionne
k exec rabbitmq-0 -- rabbitmqctl list_queues name messages
k scale deploy notification-service --replicas=1       # les e-mails en attente partent
```

**4. Les reprises.** Créer un client dont l'e-mail finit par `@echec.test` et lui envoyer un devis. Après trois
nouvelles tentatives, le message passe dans la file des échecs et s'affiche « Échec ».

**5. Le déploiement canary.** Une nouvelle version du score reçoit 20 % des requêtes :

```bash
./scripts/canary.sh 20
for i in $(seq 50); do curl -s localhost:8600/api/analytics/leads | grep -o '"scoringModel":"v."'; done | sort | uniq -c
./scripts/canary.sh 0                                  # retour à v1
```

**6. La sécurité.** Un pod sans certificat Istio ne peut pas appeler un service (connexion refusée) :

```bash
k run intrus --rm -i --restart=Never --labels sidecar.istio.io/inject=false --image=redis:7-alpine \
  -- wget -qO- -T 5 http://customer-service:8080/api/customers
```

## Pourquoi chaque technologie ?

| Technologie | Rôle dans le projet | Où regarder |
|---|---|---|
| Microservices, API REST | Un service par métier, déployable seul | `services/` |
| Spring Boot | Les trois services métier transactionnels | `services/java/` |
| Python (FastAPI) | Notifications et analyse | `services/python/` |
| PostgreSQL | Une base **par** microservice, isolée par une NetworkPolicy | `k8s/services/*.yaml` |
| Docker | Une image par service, exécutée sans root | `services/*/Dockerfile` |
| Kubernetes, pods | Orchestration, redémarrage, sondes de santé | `k8s/` |
| Autoscaling | HorizontalPodAutoscaler sur `appointment-service` | `k8s/services/hpa.yaml` |
| Kafka | Évènements métier **conservés**, lus par plusieurs services | `dapr/components/events-kafka.yaml` |
| RabbitMQ | **Tâches** faites une fois, avec reprises et file des échecs | `dapr/components/tasks-rabbitmq.yaml` |
| Redis | Cache des fiches client, 60 secondes | `CustomerCache.java` |
| Dapr | Une même API HTTP pour Kafka, RabbitMQ et Redis | `OutboxRelay.java` |
| Istio | Passerelle, chiffrement mTLS, autorisations, canary | `k8s/istio/` |
| Prometheus, Grafana | Métriques techniques et métier | `k8s/monitoring/` |

### Questions probables à la soutenance

- **Pourquoi Kafka et RabbitMQ ?** Kafka garde un historique que plusieurs services relisent chacun à leur rythme.
  RabbitMQ distribue un travail à faire une seule fois, avec reprises. Un évènement dit « ceci s'est passé », une
  tâche dit « fais ceci ».
- **Dapr et Istio font-ils double emploi ?** Non : Istio gère les appels **synchrones** entre services (REST), Dapr
  gère l'**asynchrone** et le cache. Le code ne contient aucune bibliothèque Kafka, RabbitMQ ou Redis.
- **Et si Kafka tombe juste après une vente ?** L'évènement est écrit dans PostgreSQL avec la vente, dans la même
  transaction (modèle *outbox*). `OutboxRelay` le publie dès que Kafka revient.
- **Et si un message arrive deux fois ?** Chaque évènement a un identifiant, enregistré dans `processed_event`.
  Le doublon est ignoré.
- **Deux clients réservent la dernière place au même instant ?** Un verrou PostgreSQL par créneau les fait passer
  l'un après l'autre, même s'ils sont traités par deux pods différents.
- **Les données sont-elles cohérentes entre services ?** Elles le deviennent en général en une seconde ou
  deux, un peu plus pendant une forte charge (cohérence à terme). C'est le prix de l'indépendance des bases.
- **Pourquoi du SQL et pas JPA ?** Les requêtes restent visibles, et les pods sont plus légers et démarrent plus
  vite, ce qui compte pour l'autoscaling.

## Limites connues

- Pas de connexion utilisateur : l'application n'écoute que sur `localhost`. Suite logique : Keycloak et la
  validation des jetons JWT par Istio.
- L'envoi des e-mails est simulé. Le score des leads suit des règles fixes, ce n'est pas du *machine learning*.
- Kafka, RabbitMQ et les bases n'ont qu'une instance : pas de haute disponibilité.
- Les mots de passe des fichiers YAML sont des valeurs de démonstration.
- mTLS protège le trafic entre services, pas les connexions vers Kafka, RabbitMQ, Redis et PostgreSQL.
- La file RabbitMQ est créée au premier démarrage de `notification-service`. Un message publié avant n'est pas reçu.

## Tests

```bash
cd services/java && mvn test                           # règles métier Java
cd services/python/analytics-service && pytest         # règles de score (pip install pytest)
./scripts/crm.py test                                  # parcours complet, 15 vérifications
```
