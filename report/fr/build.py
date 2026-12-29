"""Génère AutoCRM_Rapport.pdf avec Edge ou Chrome en mode headless : python build.py"""
import shutil, subprocess, pathlib, tempfile

here = pathlib.Path(__file__).parent

def box(x, y, w, h, title, *lines, fill="#fff"):
    out = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{fill}" stroke="#222"/>'
    top = y + h / 2 - 7 * len(lines)
    out += f'<text x="{x+w/2}" y="{top+4}" class="b">{title}</text>'
    for i, t in enumerate(lines):
        out += f'<text x="{x+w/2}" y="{top+19+14*i}">{t}</text>'
    return out

def line(d, both=False):
    start = ' marker-start="url(#a)"' if both else ''
    return f'<path d="{d}" fill="none" stroke="#222" stroke-width="1.3" marker-end="url(#a)"{start}/>'

def svg(h, body):
    return (f'<svg viewBox="0 0 700 {h}"><defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0 0L10 5L0 10z" fill="#222"/></marker></defs>{body}</svg>')

f1 = box(285, 2, 130, 30, "Navigateur") + line("M350 32V54")
f1 += box(210, 56, 280, 32, "Passerelle Istio", fill="#ececec") + box(572, 56, 126, 32, "Interface web") + line("M490 72H570")
f1 += '<path d="M70 108H630M350 88V108" fill="none" stroke="#222"/><text x="392" y="102">API REST</text>'
for i, (name, tech) in enumerate([("Ventes", "Spring Boot"), ("Clients", "Spring Boot"), ("Rendez-vous", "Spring Boot"), ("Notification", "Python"), ("Analyse", "Python")]):
    x = 8 + 140 * i
    f1 += line(f"M{x+62} 108V126") + box(x, 128, 124, 48, name, tech) + box(x, 176, 124, 28, "PostgreSQL", fill="#f6f6f6") + line(f"M{x+62} 206V236", True)
f1 += line("M132 152H146") + line("M288 152H274")
f1 += box(8, 238, 684, 30, "Sidecars Dapr (un à côté de chaque service)", fill="#ececec")
for x, a, b, c in [(8, "Redis", "cache des fiches client", "utilisé par Clients"), (241, "Kafka", "évènements métier", "lus par Ventes, Clients, Analyse"), (474, "RabbitMQ", "tâches de notification", "lues par Notification")]:
    f1 += line(f"M{x+109} 270V298", True) + box(x, 300, 218, 62, a, b, c)

f2 = box(0, 72, 100, 46, "Client", "demande un créneau") + line("M100 95H128")
f2 += box(130, 62, 180, 66, "Rendez-vous", "enregistre la réservation", "et les messages ensemble", fill="#ececec")
f2 += line("M310 80H335V48H360") + line("M310 112H335V166H360")
f2 += box(362, 33, 100, 32, "Kafka") + box(362, 150, 100, 32, "RabbitMQ")
f2 += line("M462 48H490V14H518") + line("M462 48H518") + line("M490 48V82H518") + line("M462 166H518")
for y, t in [(0, "Ventes : crée un lead"), (34, "Clients : note l’historique"), (68, "Analyse : met à jour"), (152, "Notification : e-mail")]:
    f2 += box(520, y, 178, 28, t)

import pathlib as _pl
ROOTP = _pl.Path(__file__).resolve().parent
import re, html as _h
def _r(f): return (ROOTP / "preuves" / f).read_text(encoding="utf-8", errors="replace").replace("\r", "")
def _lst(n, lines, caption):
    return f'<figure class="lst"><pre class="out">{_h.escape(chr(10).join(lines))}</pre><figcaption>Sortie {n}. {caption}</figcaption></figure>'
def preuves():
    pods = [" ".join([f"{c[0]:<40}{c[1]:<6}{c[2]}"]) for c in (l.split() for l in _r("pods.txt").splitlines())]
    pods[0] = f'{"NAME":<40}{"READY":<6}STATUS'
    node = [l for l in _r("node.txt").splitlines() if re.match(r"\s+(Resource|cpu |memory )", l) and "%" in l or l.strip().startswith("Resource ")]
    sc = _r("scaling.txt").split("--- apres ")
    scale = [f"{'temps':<8}{'CPU / cible':<14}pods"]
    for b in sc[1:]:
        h = re.search(r"cpu: (\S+)\s+\d+\s+\d+\s+(\d+)", b)
        ready = len(re.findall(r"^appointment-service-\S+\s+3/3", b, re.M))
        scale.append(f"{b.split()[0] + ' s':<8}{h[1]:<14}{h[2]} (prêts : {ready})")
    q = lambda f: [l.expandtabs(46) for l in _r(f).splitlines() if l.startswith(("name", "notification"))]
    groups = []
    for l in _r("kafka-groups.txt").splitlines():
        m = re.search(r"Stabilized group (\S+) generation (\d+) with (\d+) member", l)
        if m: groups.append(f"groupe {m[1]:<20} génération {m[2]} : {m[3]} membre(s)")
    split = [f"{l.split()[0]:>4} réponses calculées par {l.split(':')[1].strip().strip(chr(34))}" for l in _r("canary-split.txt").splitlines()]
    return (
      "<p>Les sorties et la capture de cette section viennent d’une exécution réelle sur le cluster k3d de la machine de démonstration. Les sorties sont abrégées pour la lisibilité.</p>"
      "<h3>8.1 Tests de bout en bout</h3>" + _lst(1, _r("test.txt").splitlines(), "Script crm.py test sur le cluster.")
      + "<h3>8.2 Nœud, pods et ressources</h3>"
      + _lst(2, [" ".join(l.split()[:3]) + "  " + l.split()[4] for l in _r("nodes.txt").splitlines()], "kubectl get nodes.")
      + _lst(3, pods, "kubectl get pods : les 16 pods au repos.")
      + _lst(4, node, "Ressources réservées sur le nœud (kubectl describe node).")
      + "<h3>8.3 Autoscaling</h3><p>Un test de charge de 120 secondes simule le lancement d’un nouveau modèle.</p>"
      + _lst(5, _r("load.txt").splitlines(), "Résultat du test de charge.")
      + _lst(6, scale, "Le service de rendez-vous passe de 1 à 3 pods.")
      + "<h3>8.4 Sécurité Istio</h3><p>Un pod sans certificat essaie de lire les clients. La connexion est coupée.</p>"
      + _lst(7, _r("intrus.txt").splitlines(), "Appel refusé au pod « intrus ».")
      + "<h3>8.5 Déploiement canary</h3>"
      + _lst(8, ["$ ./scripts/canary.sh 20", _r("canary.txt").strip().splitlines()[-1], ""] + split + [""] + [l[:56] for l in _r("canary-pods.txt").splitlines()], "Sur 200 requêtes, 40 sont traitées par la version 2.")
      + "<h3>8.6 RabbitMQ</h3><p>Le service de notification est arrêté, puis trois essais sont réservés. Les réservations réussissent et les messages attendent dans la file. Après le redémarrage, la file se vide.</p>"
      + _lst(9, q("queues-down.txt"), "Service arrêté : 3 messages en attente, aucun consommateur.")
      + _lst(10, q("queues-up.txt"), "Service redémarré : file vide, un consommateur.")
      + "<h3>8.7 Kafka</h3><p>Trois services lisent les évènements, chacun dans son propre groupe de consommateurs. Les évènements restent stockés dans les partitions après leur lecture.</p>"
      + _lst(11, groups, "Groupes de consommateurs (journal de Kafka).")
      + _lst(12, [f"{l.split()[0]:<8}{l.split('/')[-1]}" for l in _r("kafka-du.txt").splitlines()], "Taille des partitions après le test de charge.")
      + "<h3>8.8 Supervision avec Grafana</h3><p>La capture montre le pic de charge, le passage du service de rendez-vous à trois pods puis le retour à un seul, et le second pod d’analyse pendant le canary.</p>"
      + figure(5, f'<img src="{(ROOTP / "grafana-k8s.png").as_uri()}">', "Tableau de bord Grafana pendant les essais.")
    )

def table(n, caption, rows):
    head = "".join(f"<th>{c}</th>" for c in rows[0])
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows[1:])
    return f'<p class="cap">Tableau {n}. {caption}</p><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'

def figure(n, content, caption):
    return f'<figure>{content}<figcaption>Figure {n}. {caption}</figcaption></figure>'

def img(name, alt):
    return f'<img src="{(here/name).as_uri()}" alt="{alt}">'

TOC = ["1. Introduction", "2. Besoins fonctionnels", "3. Architecture", "4. Technologies et choix", "5. Comment les services travaillent ensemble",
       "6. Déploiement sur Kubernetes", "7. Interface utilisateur", "8. Tests et résultats", "9. Limites et perspectives", "10. Conclusion", "Annexe : lancer le projet"]

def document(pages):
    toc = "".join(f'<div class="toc"><span>{t}</span><i></i><span>{pages.get(t, "")}</span></div>' for t in TOC)
    return f"""<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>Atlas CRM : rapport de projet</title>
<style>
@page {{ size: A4; margin: 18mm 18mm 20mm;
  @bottom-left {{ content: "Atlas CRM : rapport de projet"; border-top: 1px solid #111; font: 8.5pt LM; color: #333 }}
  @bottom-right {{ content: counter(page); border-top: 1px solid #111; font: 8.5pt LM; color: #333 }} }}
@page :first {{ @bottom-left {{ content: none }} @bottom-right {{ content: none }} }}
body {{ font: 10.5pt/1.5 LM, 'Times New Roman', serif; color: #111; margin: 0 }}
h1, h2, h3 {{ color: #111; break-after: avoid; line-height: 1.25 }}
h1 {{ font-size: 32pt; margin: 22mm 0 4mm }} h2 {{ font-size: 16pt; margin: 8mm 0 3mm }} h3 {{ font-size: 12pt; margin: 5mm 0 2mm; color: #111 }}
p {{ margin: 0 0 3mm }}
table {{ width: 100%; border-collapse: collapse; margin-bottom: 4mm; font-size: 9.5pt }} tr {{ break-inside: avoid }}
th, td {{ text-align: left; vertical-align: top; padding: 1.8mm 2.5mm; border-bottom: 1px solid #999 }} th {{ background: #ececec }}
td:first-child {{ font-weight: 600; width: 28% }}
.cap, figcaption {{ font-size: 9pt; color: #222; margin: 2mm 0 }} .cap {{ break-after: avoid }}
figure {{ margin: 3mm 0; break-inside: avoid }} figure img, svg {{ width: 100%; display: block }} figure img {{ border: 1px solid #999 }}
svg text {{ font: 11px LM, serif; text-anchor: middle; fill: #111 }} svg text.b {{ font-weight: 700 }}
pre {{ background: #f6f6f6; padding: 3mm; font: 9pt/1.6 Consolas, monospace; break-inside: avoid }}
.toc {{ display: flex; gap: 3mm; font-size: 10pt }} .toc i {{ flex: 1; border-bottom: 1px dotted #555; margin-bottom: 1.3mm }}
.sub {{ font-size: 14pt; color: #111 }} .break {{ break-before: page }}
@font-face {{ font-family: LM; src: url('file:///C:/Users/hzizi/AppData/Local/Programs/MiKTeX/fonts/opentype/public/lm/lmroman10-regular.otf'); font-weight: 400; font-style: normal }}
@font-face {{ font-family: LM; src: url('file:///C:/Users/hzizi/AppData/Local/Programs/MiKTeX/fonts/opentype/public/lm/lmroman10-bold.otf'); font-weight: 700; font-style: normal }}
@font-face {{ font-family: LM; src: url('file:///C:/Users/hzizi/AppData/Local/Programs/MiKTeX/fonts/opentype/public/lm/lmroman10-italic.otf'); font-weight: 400; font-style: italic }}
body {{ font-size: 11pt; text-align: justify; hyphens: auto }}
h2 {{ font-size: 17pt; border-bottom: 1.5px solid #111; padding-bottom: 2mm; margin-bottom: 4mm }}
h3 {{ font-size: 12.5pt }}
table {{ border-top: 1.5px solid #111; border-bottom: 1.5px solid #111; text-align: left; hyphens: manual }}
th {{ background: none; border-bottom: 1px solid #111 }} th, td {{ border-bottom-color: #ccc }}
td:first-child {{ font-weight: 700 }}
pre.out {{ font-size: 7.5pt; line-height: 1.4; margin: 0; text-align: left; white-space: pre-wrap }} figure.lst {{ break-inside: avoid; margin: 3mm 0 }}
.cap, figcaption {{ text-align: center; font-style: italic; color: #111 }}
figure img {{ border: 1px solid #111 }}
.toc {{ font-size: 11pt }}
.cover {{ box-sizing: border-box; height: 256mm; border: 1.2px solid #111; padding: 10mm 14mm; text-align: center; font: 12pt/1.6 LM, 'Times New Roman', serif; color: #111; display: flex; flex-direction: column }}
.cover p {{ margin: 0 }}
.logos {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 4mm }} .logos img {{ width: 26mm }}
.cover .kind {{ font-weight: 700; font-size: 14pt; margin: 14mm 0 9mm }}
.cover .title {{ border-top: 2px solid #111; border-bottom: 2px solid #111; padding: 4mm 2mm; font-weight: 700; font-size: 14pt; line-height: 1.45 }}
.cover .label {{ font-style: italic; font-size: 16pt; margin: 11mm 0 2mm }}
.cover .year {{ margin-top: auto; margin-bottom: 8mm; font-size: 11pt }}
</style></head><body>
<div class="cover">
<div class="logos">{img("logo-utm.png", "Université de Tunis El Manar")}{img("logo-enit.png", "École Nationale d’Ingénieurs de Tunis")}</div>
<p>Université de Tunis El Manar<br><b>École Nationale d’Ingénieurs de Tunis</b><br>Département Technologies de l’Information et de la Communication</p>
<p class="kind">Rapport de Projet</p>
<div class="title">Atlas CRM : conception et déploiement d’un CRM cloud native basé sur une architecture microservices pour un réseau de concessionnaires automobiles</div>
<p class="label">Auteurs :</p><p>Hazem Haddar<br>Mohamed Ali Besbes</p>
<p class="label">Classe :</p><p>3AInfo1</p>
<p class="year">Année universitaire : 2026-2027</p>
</div>
<h2 class="break">Résumé</h2>
<p>Atlas CRM est une application de gestion de la relation client pour des concessions automobiles. Elle suit un client du premier contact jusqu’à l’achat et à l’entretien de sa voiture. L’application est composée de cinq microservices indépendants qui s’exécutent sur Kubernetes et échangent la plupart de leurs informations par évènements.</p>
<p>Les tests montrent trois résultats principaux. Les 15 vérifications de bout en bout ont réussi. Le service de rendez-vous est passé d’un à trois pods sous la charge et a répondu à 8 364 requêtes sans erreur. Quand le service de notification était arrêté, les clients pouvaient toujours réserver, et l’e-mail en attente a été envoyé après le redémarrage.</p>
<h2>Sommaire</h2>{toc}

<h2 class="break">1. Introduction</h2>
<h3>1.1 Contexte</h3>
<p>Un CRM (Customer Relationship Management) est une application qui aide une entreprise à gérer ses clients et ses ventes. Ce projet applique cette idée à un réseau de cinq concessions à Tunis, Sousse, Sfax, Bizerte et Gabès. La marque « Atlas » et ses trois modèles sont fictifs.</p>
<p>Dans une concession, un même client rencontre plusieurs équipes. L’équipe commerciale suit l’achat, l’atelier planifie l’entretien et le responsable consulte les résultats. Tous ont besoin de la même information à jour.</p>
<h3>1.2 Problématique</h3>
<p>Quand la marque lance un nouveau modèle, beaucoup de personnes demandent un essai en même temps. Une application monolithique a alors deux faiblesses : il faut la dupliquer en entier même si une seule partie est chargée, et une panne dans une partie peut tout arrêter.</p>
<h3>1.3 Objectifs</h3>
<ul><li>Construire un CRM utile qui couvre tout le parcours du client.</li><li>Le découper en microservices, chacun avec sa propre base de données.</li><li>Utiliser la communication asynchrone, pour qu’un service puisse s’arrêter sans bloquer les autres.</li><li>Le déployer sur Kubernetes avec autoscaling, sécurité et supervision.</li><li>Tester son comportement sous la charge et pendant les pannes.</li></ul>

<h2>2. Besoins fonctionnels</h2>
{table(1, "Principales fonctionnalités", [["Fonctionnalité", "Ce que l’utilisateur peut faire"],
 ["Clients", "Créer et rechercher des clients. Voir leurs véhicules et leur historique, ajouter un appel, une visite ou une note."],
 ["Ventes", "Suivre chaque lead (vente possible) sur un tableau à cinq étapes et créer des devis avec une remise jusqu’à 20 %."],
 ["Rendez-vous", "Réserver un essai ou un entretien, puis le marquer comme effectué ou annulé."],
 ["Notifications", "Voir les messages envoyés aux clients et ceux qui ont échoué. L’envoi est simulé."],
 ["Tableau de bord", "Voir les ventes, le chiffre d’affaires, les résultats par concession et les leads à appeler en premier."]])}
<h3>Règles métier</h3>
<p>Les services vérifient eux-mêmes ces règles : on ne peut donc pas les contourner en appelant directement l’API.</p>
<ul><li>Un lead passe par les étapes Nouveau, Essai, Négociation, puis Gagné ou Perdu. Un lead clos ne peut pas être rouvert.</li><li>Une vente exige d’abord un devis.</li><li>Un client ne peut avoir qu’un seul lead ouvert par modèle.</li><li>Chaque concession accepte trois rendez-vous par créneau d’une heure, de 8 h à 18 h, et ferme le dimanche.</li><li>Deux clients ne peuvent pas avoir la même adresse e-mail.</li></ul>

<h2>3. Architecture</h2>
<p>La figure 1 montre l’architecture générale. Le navigateur s’adresse à un point d’entrée unique, la passerelle Istio, qui envoie chaque requête au bon service. Chaque service possède ses données et utilise Dapr pour accéder à Kafka, RabbitMQ et Redis.</p>
{figure(1, svg(366, f1), "Architecture générale. Les flèches courtes entre services sont des appels REST directs au service client.")}
<h3>3.1 Les cinq microservices</h3>
{table(2, "Rôle de chaque microservice", [["Service", "Technologie", "Rôle", "Écoute"],
 ["Clients", "Spring Boot", "Clients, véhicules et historique", "Évènements leads et rendez-vous"],
 ["Ventes", "Spring Boot", "Leads, devis et étapes de vente", "Évènements rendez-vous"],
 ["Rendez-vous", "Spring Boot", "Essais, entretiens et places libres", "Rien"],
 ["Notification", "Python, FastAPI", "E-mails simulés", "Tâches RabbitMQ"],
 ["Analyse", "Python, FastAPI", "Score des leads et indicateurs", "Tous les évènements métier"]])}
<h3>3.2 Une base de données par microservice</h3>
<p>Chaque service a sa propre base PostgreSQL. Aucun service ne lit la base d’un autre, et une règle réseau Kubernetes bloque toute tentative. Chaque service peut donc modifier ses tables sans casser les autres.</p>
<p>En contrepartie, les données ne sont pas à jour partout au même instant. Après une vente, le tableau de bord est normalement à jour en une ou deux secondes. C’est la cohérence à terme.</p>
<h3>3.3 Deux façons de communiquer</h3>
<p><b>Synchrone (REST).</b> L’appelant attend la réponse. L’interface web l’utilise, ainsi que Ventes et Rendez-vous quand ils doivent vérifier qu’un client existe.</p>
<p><b>Asynchrone (évènements et tâches).</b> L’émetteur publie un message et continue son travail. On l’utilise pour tout ce qui n’exige pas de réponse immédiate, comme la mise à jour du tableau de bord ou l’envoi d’un e-mail.</p>

<h2>4. Technologies et choix</h2>
{table(3, "Pourquoi chaque technologie est utilisée", [["Technologie", "Rôle dans le projet"],
 ["Spring Boot", "Les trois services qui portent les règles métier et les transactions."],
 ["Python (FastAPI)", "Les deux services plus légers : notifications et analyse."],
 ["PostgreSQL", "Stockage permanent, une base par service."],
 ["Kafka", "Publication et abonnement aux évènements métier. Ils sont conservés et plusieurs services peuvent lire le même."],
 ["RabbitMQ", "File d’attente des e-mails, avec reprises et file des échecs."],
 ["Redis", "Cache qui garde les fiches client pendant 60 secondes."],
 ["Dapr", "Une seule API HTTP pour utiliser Kafka, RabbitMQ et Redis."],
 ["Docker", "Une image par service, qui s’exécute de la même façon partout."],
 ["Kubernetes", "Exécute les pods, les redémarre après une panne et les multiplie."],
 ["Istio", "Maillage de services : point d’entrée, chiffrement, règles d’accès et mises en production progressives."],
 ["Prometheus, Grafana", "Collecte des métriques et affichage en direct."]])}
<h3>4.1 Kafka et RabbitMQ</h3>
<p>Les deux transportent des messages, mais n’ont pas le même rôle. Kafka dit « ceci s’est passé » : un évènement de réservation est lu par trois services, chacun à son rythme. RabbitMQ dit « fais ceci » : un e-mail doit être envoyé par un seul travailleur, et réessayé en cas d’échec.</p>
<h3>4.2 Dapr et Istio</h3>
<p>Les deux placent un petit conteneur d’aide, appelé sidecar, à côté de chaque service. Istio gère les appels directs entre services ; Dapr gère les messages et le cache. Grâce à Dapr, le code des services ne contient aucune bibliothèque Kafka, RabbitMQ ou Redis.</p>

<h2>5. Comment les services travaillent ensemble</h2>
<h3>5.1 Exemple : réserver un essai</h3>
{figure(2, svg(190, f2), "Une réservation d’essai déclenche quatre actions, sans faire attendre le client.")}
<ol><li>Le service de rendez-vous vérifie le client, la date et les places libres.</li><li>Il enregistre la réservation et les messages, puis répond immédiatement au client.</li><li>Un évènement part vers Kafka. Ventes crée un lead ou fait avancer le lead existant, Clients complète l’historique et Analyse met à jour les indicateurs.</li><li>Une tâche part vers RabbitMQ, et le service de notification envoie la confirmation.</li></ol>
<p>Pour un rendez-vous d’entretien, aucun lead n’est créé : les autres actions restent les mêmes.</p>
<h3>5.2 Ne pas perdre de message</h3>
<p>Si Kafka s’arrête juste après une vente, l’évènement pourrait être perdu. Pour l’éviter, le service écrit l’évènement dans sa propre base, dans la même transaction que la vente. Un petit programme lit ensuite cette table toutes les demi-secondes et publie les évènements. Si Kafka est arrêté, ils attendent dans la table. Cette méthode s’appelle l’<i>outbox</i> transactionnelle.</p>
<p>Une limite subsiste pour RabbitMQ : la file est créée au premier démarrage du service de notification. Un message publié avant ce premier démarrage n’est pas reçu.</p>
<h3>5.3 Éviter les doubles traitements</h3>
<p>Avec cette méthode, un même message peut parfois arriver deux fois. Chaque évènement a un identifiant unique. Les services Clients, Ventes et Analyse l’enregistrent et ignorent un évènement déjà traité.</p>
<p>Le service de notification enregistre lui aussi chaque message une seule fois, mais il vérifie le doublon après l’envoi : un message livré deux fois pourrait donc être envoyé deux fois. C’est sans effet tant que l’envoi est simulé, et à corriger avant de brancher un vrai fournisseur.</p>
<h3>5.4 Pas de surréservation</h3>
<p>Deux clients peuvent demander la dernière place d’un créneau au même instant, même sur deux pods différents. Un verrou PostgreSQL fait passer les demandes du même créneau l’une après l’autre. La première obtient la place et la seconde reçoit un refus clair.</p>
<h3>5.5 Score des leads</h3>
<p>Le service d’analyse donne à chaque lead ouvert un score de 0 à 100, à partir de l’étape de vente, de l’origine du contact, du budget, des essais effectués et de l’ancienneté du lead. À partir de 65 points le lead est « chaud », à partir de 40 il est « tiède ». Ce sont des règles fixes, pas de l’apprentissage automatique : un vendeur peut comprendre chaque score.</p>

<h2>6. Déploiement sur Kubernetes</h2>
<p>Le projet s’exécute sur un cluster Kubernetes local créé avec k3d, qui fait tourner Kubernetes dans Docker. Un script crée le cluster, installe Istio et Dapr et déploie l’application. Une version Docker Compose plus légère sert au développement, sans Istio ni autoscaling.</p>
<h3>6.1 Nœuds du cluster</h3>
<p>Un <b>nœud</b> est une machine sur laquelle Kubernetes exécute les pods. Le cluster k3d de ce projet contient <b>un seul nœud</b>, nommé <i>k3d-autocrm-server-0</i>. C’est un conteneur Docker qui joue à la fois le rôle de plan de contrôle et de nœud de travail. Sur la machine de démonstration, il dispose de <b>8 processeurs logiques</b> et d’environ <b>7,7 Gio de mémoire</b>, partagés avec Docker. Avec un seul nœud, il n’y a pas de haute disponibilité : si ce nœud s’arrête, toute l’application s’arrête.</p>
<h3>6.2 Pods et sondes de santé</h3>
<p>Un <b>pod</b> est la plus petite unité de Kubernetes. Chaque microservice s’exécute dans un pod à trois conteneurs : l’application, le sidecar Dapr et le sidecar Istio. Les bases de données, Kafka, RabbitMQ, Redis, l’interface web et la supervision ont un seul conteneur. Kubernetes vérifie que l’application est vivante (<i>liveness</i>) et prête à recevoir du trafic (<i>readiness</i>), et la redémarre si elle ne répond plus.</p>
<h3>6.3 Nombre de réplicas</h3>
<p>Un <b>réplica</b> est une copie d’un pod. Au repos, l’espace de noms <i>autocrm</i> contient 16 pods.</p>
{table(4, "Pods et réplicas", [["Composant", "Contrôleur", "Réplicas", "Conteneurs par pod"],
 ["Clients, Ventes, Notification, Analyse", "Deployment", "1 chacun", "3"],
 ["Rendez-vous", "Deployment + HPA", "1 à 3", "3"],
 ["Cinq bases PostgreSQL", "StatefulSet", "1 chacune", "1"],
 ["Kafka, RabbitMQ", "StatefulSet", "1 chacun", "1"],
 ["Redis, web, Prometheus, Grafana", "Deployment", "1 chacun", "1"],
 ["Analyse v2 (seulement pendant un canary)", "Deployment", "1", "3"]])}
<h3>6.4 Ressources</h3>
<p>La <b>requête</b> (<i>request</i>) est la quantité réservée pour un conteneur et sert à choisir le nœud. La <b>limite</b> (<i>limit</i>) est le maximum autorisé : au-delà de la limite de mémoire, le conteneur est arrêté. Le symbole 100m signifie un dixième de processeur.</p>
{table(5, "Ressources par conteneur", [["Conteneur", "CPU demandé", "Mémoire demandée", "CPU maximal", "Mémoire maximale"],
 ["Clients, Ventes, Rendez-vous", "100m", "224 Mio", "1", "384 Mio"],
 ["Notification, Analyse", "30m", "64 Mio", "500m", "160 Mio"],
 ["Sidecar Dapr", "20m", "48 Mio", "non fixé", "192 Mio"],
 ["Sidecar Istio", "10m", "48 Mio", "défaut Istio", "défaut Istio"],
 ["Base PostgreSQL", "20m", "48 Mio", "non fixé", "192 Mio"],
 ["Kafka", "50m", "256 Mio", "non fixé", "640 Mio"],
 ["RabbitMQ", "50m", "160 Mio", "non fixé", "384 Mio"],
 ["Redis, web", "10m", "24 Mio", "non fixé", "64 Mio"],
 ["Prometheus", "30m", "96 Mio", "non fixé", "384 Mio"],
 ["Grafana", "30m", "128 Mio", "1", "384 Mio"]])}
<h3>6.5 Autoscaling</h3>
<p>Le service de rendez-vous reçoit le plus de requêtes lors d’un lancement. Un HorizontalPodAutoscaler mesure le processeur du seul conteneur applicatif. Au-dessus de 70 % de la requête (100m), il ajoute un pod toutes les 15 secondes au maximum, jusqu’à trois. Quand la charge baisse, il attend 60 secondes avant de réduire le nombre de pods.</p>
<h3>6.6 Sécurité avec Istio</h3>
<ul><li>Le trafic entre services est chiffré, et chaque service prouve son identité avec un certificat (TLS mutuel).</li><li>Seuls Ventes, Rendez-vous et la passerelle peuvent appeler le service client, qui contient les données personnelles.</li><li>Chaque base n’accepte que les connexions de son propre service.</li></ul>
<h3>6.7 Déploiement canary</h3>
<p>Un déploiement canary envoie une petite partie du trafic vers une nouvelle version avant que tout le monde l’utilise. Si la nouvelle version pose problème, seule une partie des requêtes est touchée et le retour en arrière est immédiat. Il est appliqué au service d’analyse : la version 2 du score ajoute 10 points aux clients venus à l’atelier pour un entretien.</p>
<p>Le mécanisme repose sur trois éléments :</p>
<ul><li>un second Deployment, <i>analytics-service-v2</i>, avec la même image et la variable <i>SCORING_MODEL=v2</i> ;</li><li>une <i>DestinationRule</i> Istio qui définit les sous-ensembles v1 et v2 d’après l’étiquette <i>version</i> des pods ;</li><li>un <i>VirtualService</i> Istio qui répartit les requêtes <i>/api/analytics</i> selon des poids (au départ 100 % vers v1).</li></ul>
<p>Le script <i>canary.sh</i> automatise ces étapes :</p>
<pre>./scripts/canary.sh 20    # déploie v2 et lui envoie 20 % des requêtes
./scripts/canary.sh 100   # tout le trafic vers v2
./scripts/canary.sh 0     # retour à v1 et suppression de v2</pre>
<p>Chaque réponse indique la version qui a calculé le score (champ <i>scoringModel</i>), et un panneau Grafana montre les demandes par version.</p>
<h3>6.8 Supervision</h3>
<p>Prometheus collecte les métriques et Grafana les affiche dans un tableau de bord de 12 panneaux. Certains sont techniques (pods, temps de réponse, erreurs), d’autres suivent le métier (rendez-vous, ventes, notifications).</p>

<h2>7. Interface utilisateur</h2>
<p>L’interface est un site web simple en français, de cinq pages. Le tableau de bord et les notifications se rafraîchissent automatiquement toutes les cinq secondes.</p>
{figure(3, img("tableau-de-bord.png", "Tableau de bord"), "Tableau de bord avec les chiffres principaux et les leads à appeler en premier.")}
{figure(4, img("ventes.png", "Tableau des ventes"), "Tableau des ventes. Chaque colonne est une étape, et les boutons ne proposent que les actions autorisées.")}

<h2 class="break">8. Preuve de concept</h2>
{preuves()}
<h2>9. Tests et résultats</h2>
<p>Cette section résume une campagne de tests antérieure à l’exécution de la section 8, d’où des chiffres différents (par exemple pour la charge et le canary). Sauf mention contraire, les résultats viennent de tests sur la version Kubernetes. Le cluster et le programme de test tournaient sur le même ordinateur portable, avec 8 Go de mémoire attribués à Linux : les vitesses ne sont qu’indicatives.</p>
{table(6, "Synthèse des tests", [["Test", "Résultat"],
 ["Vérifications de bout en bout", "15 sur 15 réussies. Elles couvrent les règles métier, le cache, Kafka, RabbitMQ et la file des échecs."],
 ["Interface web", "Le parcours complet du client fonctionne avec de vrais clics dans un navigateur automatisé."],
 ["Réservations simultanées", "10 demandes pour un créneau à 2 places libres : 2 acceptées, 8 refusées."],
 ["Charge (75 secondes)", "8 364 requêtes, aucune erreur. 8 356 réservations acceptées et 8 refusées car le créneau était complet."],
 ["Autoscaling", "De 1 à 3 pods pendant la charge, puis retour à 1 environ une minute et demie après la fin."],
 ["Notification arrêtée", "La réservation fonctionnait toujours. L’e-mail a attendu dans RabbitMQ et a été envoyé après le redémarrage."],
 ["Kafka, Redis et Notification arrêtés (Docker Compose)", "Trois leads et devis ont quand même été créés. Tous les évènements et e-mails sont arrivés 6 secondes après le redémarrage."],
 ["Canary à 20 %", "Sur 50 requêtes, 44 sont allées vers la version 1 et 6 vers la version 2, soit 12 %. La répartition est aléatoire : un tel écart est possible sur un petit échantillon. Après le retour en arrière, les 20 requêtes sont allées vers la version 1."],
 ["Sécurité", "Un pod sans certificat a été refusé. Un service non autorisé a reçu une erreur 403."]])}
<h3>Détail du test de charge</h3>
<p>Vingt utilisateurs simulés ont envoyé des demandes de réservation sans pause. La moitié des réponses a pris moins de 175 ms, et 95 % moins de 315 ms. Toutes les réservations acceptées ont ensuite été retrouvées dans la base d’analyse : aucun évènement n’a été perdu.</p>
{figure(6, img("grafana.png", "Grafana pendant le test de charge"), "Grafana pendant le test de charge : pods par service, processeur, requêtes par seconde et temps de réponse. La courbe jaune du premier panneau montre le service de rendez-vous passant à trois pods. Le court pic vert est la version canary du service d’analyse.")}
<h3>Un problème découvert par les tests</h3>
<p>Sur Docker Compose, le premier test de panne a échoué : les e-mails restaient dans la file après le redémarrage du service de notification. Son sidecar Dapr était encore attaché à l’ancien réseau du service. Aucun e-mail n’a été perdu, et redémarrer le sidecar a suffi. La configuration redémarre désormais les deux ensemble avec <i>docker compose restart</i>. Sur Kubernetes, ce problème n’apparaît pas, car les conteneurs d’un pod partagent le même réseau.</p>

<h2>10. Limites et perspectives</h2>
{table(7, "Limites actuelles et améliorations possibles", [["Limite actuelle", "Amélioration possible"],
 ["Pas de connexion utilisateur", "Ajouter Keycloak, avec des rôles pour les vendeurs et les responsables."],
 ["E-mails simulés", "Brancher un vrai fournisseur d’e-mail ou de SMS."],
 ["Un e-mail redélivré peut partir deux fois", "Réserver l’identifiant du message avant l’envoi."],
 ["Un message publié avant le premier démarrage de Notification est perdu", "Déclarer la file au déploiement de RabbitMQ."],
 ["Score à règles fixes", "Entraîner un modèle quand assez de données de vente réelles existeront."],
 ["Une seule instance de chaque base, de Kafka et de RabbitMQ", "Utiliser plusieurs copies sur un cluster de plusieurs machines."],
 ["Mots de passe de démonstration dans les fichiers", "Les stocker dans un gestionnaire de secrets."],
 ["Trafic vers les bases et les brokers non chiffré", "Activer TLS sur chacun."]])}

<h2>11. Conclusion</h2>
<p>Atlas CRM couvre le parcours client d’une concession automobile avec cinq microservices. Chacun a un rôle clair et sa propre base. Les évènements les relient sans les rendre dépendants les uns des autres à chaque instant.</p>
<p>Les tests confirment l’intérêt de cette architecture : le service le plus sollicité peut grandir seul, et un service arrêté ne bloque ni les réservations ni les ventes. Ils montrent aussi son coût : plus de composants à installer, plus de mémoire, et des données qui mettent un moment à être identiques partout. Pour une petite application, un seul programme serait plus simple. Pour un réseau avec de forts pics d’activité, cette architecture est une bonne réponse.</p>
<p>La prochaine étape la plus importante est d’ajouter la connexion des utilisateurs, car l’application gère des données personnelles.</p>

<h2 class="break">Annexe : lancer le projet</h2>
<p>Le projet demande Docker, kubectl, Python 3 et environ 5 Go de mémoire libre, sous Linux ou WSL2. Depuis le dossier du projet :</p>
<pre>./scripts/k8s-up.sh                   # créer le cluster et déployer
export CRM_URL=http://localhost:8600
./scripts/crm.py seed                 # ajouter des données d’exemple
./scripts/crm.py test                 # lancer les 15 vérifications
./scripts/crm.py load 120             # lancer le test de charge
./scripts/k8s-down.sh                 # arrêter en gardant les données</pre>
<p>L’application est alors disponible sur http://localhost:8600 et Grafana sur http://localhost:8600/grafana/d/autocrm.</p>
</body></html>"""

browser = next(p for p in [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                           r"C:\Program Files\Google\Chrome\Application\chrome.exe", shutil.which("chromium") or ""] if p and pathlib.Path(p).exists())
pdf = here.parent / "AutoCRM_Rapport_FR.pdf"

def render(pages):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        page = pathlib.Path(tmp, "rapport.html")
        page.write_text(document(pages), encoding="utf-8")
        subprocess.run([browser, "--headless", "--disable-gpu", f"--user-data-dir={tmp}/profil", "--no-pdf-header-footer",
                        "--virtual-time-budget=10000", f"--print-to-pdf={pdf}", page.as_uri()], check=True, capture_output=True, timeout=120)

# Premier passage pour connaître la page de chaque titre, second pour remplir le sommaire.
render({})
if shutil.which("pdftotext"):
    text = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(pdf), "-"], capture_output=True, check=True).stdout.decode("utf-8").split("\f")
    render({t: n for t in TOC for n, p in enumerate(text, 1) if n > 2 and any(l.strip() == t for l in p.splitlines())})
print(pdf)
