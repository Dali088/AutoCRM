#!/usr/bin/env bash
# Déploiement canary du nouveau score des leads (analytics v2).
#   canary.sh 20   envoie 20 % des requêtes vers v2      canary.sh 0   retour complet à v1
set -euo pipefail
cd "$(dirname "$0")/.."
P=${1:-}
[[ "$P" =~ ^[0-9]+$ ]] && [ "$P" -le 100 ] || { echo "Usage : canary.sh <pourcentage entre 0 et 100>"; exit 1; }
K="kubectl --context k3d-autocrm -n autocrm"
if [ "$P" -gt 0 ]; then
  $K apply -f k8s/canary/analytics-v2.yaml
  $K rollout status deploy/analytics-service-v2 --timeout=180s
fi
i=$($K get virtualservice autocrm -o json | python3 -c 'import json,sys; print([r.get("name") for r in json.load(sys.stdin)["spec"]["http"]].index("analytics"))')
$K patch virtualservice autocrm --type=json -p "[
  {\"op\":\"replace\",\"path\":\"/spec/http/$i/route/0/weight\",\"value\":$((100 - P))},
  {\"op\":\"replace\",\"path\":\"/spec/http/$i/route/1/weight\",\"value\":$P}]"
if [ "$P" -eq 0 ]; then $K delete deploy analytics-service-v2 --ignore-not-found; fi
echo "Trafic : v1 $((100 - P)) %, v2 $P %"
