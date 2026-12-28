#!/usr/bin/env bash
# Crée le cluster k3d "autocrm" et y déploie tout le projet. Peut être relancé sans danger.
set -euo pipefail
cd "$(dirname "$0")/.."
./scripts/install-tools.sh >/dev/null
export PATH="$PWD/.tools/bin:$PATH"
ISTIO=1.32.2
DAPR=1.19.3
CTX=k3d-autocrm
retry() { local n; for n in $(seq 12); do "$@" && return; echo "  nouvel essai…"; sleep 5; done; return 1; }

# Trop peu de mémoire ferait ramer tout l'ordinateur : mieux vaut s'arrêter avant.
FREE_MB=$(awk '/MemAvailable/ {print int($2 / 1024)}' /proc/meminfo)
if [ "$FREE_MB" -lt 5000 ] && [ "${FORCE:-}" != 1 ] && ! curl -s -o /dev/null -m 2 http://localhost:8600; then
  echo "Seulement $FREE_MB Mo de mémoire disponibles, il en faut environ 5000."
  echo "Arrêtez d'autres conteneurs (docker ps, docker stop …) ou lancez : FORCE=1 $0"
  exit 1
fi

echo "== 1/5 Images Docker"
docker compose build -q
IMAGES=$(docker compose --profile monitoring config --images | sort -u)
IMAGES="$IMAGES docker.io/istio/pilot:$ISTIO docker.io/istio/proxyv2:$ISTIO docker.io/daprio/operator:$DAPR docker.io/daprio/injector:$DAPR docker.io/daprio/sentry:$DAPR"
for i in $IMAGES; do docker image inspect "$i" >/dev/null 2>&1 || retry docker pull -q "$i"; done

echo "== 2/5 Cluster Kubernetes"
if ! k3d cluster get autocrm >/dev/null 2>&1; then
  k3d cluster create autocrm --port "127.0.0.1:8600:80@loadbalancer" \
    --k3s-arg "--disable=traefik@server:0" --wait --timeout 300s
else
  k3d cluster start autocrm
fi
echo "   copie des images dans le cluster"
docker save $IMAGES | docker exec -i k3d-autocrm-server-0 ctr -n k8s.io images import - >/dev/null

echo "== 3/5 Istio"
# Les charts sont gardés dans .tools/charts : les lancements suivants ne dépendent plus d'Internet.
mkdir -p .tools/charts
fetch() { curl -fsSL --retry 40 --retry-delay 1 --retry-all-errors --retry-max-time 240 "$1" -o "$2" 2>/dev/null; }
chart() { # dépôt, nom, version : télécharge puis compare à l'empreinte SHA-256 publiée dans l'index
  local f=".tools/charts/$2-$3.tgz" tmp; [ -f "$f" ] && return
  tmp=$(mktemp -d)
  fetch "$1/index.yaml" "$tmp/index"; fetch "$1/$2-$3.tgz" "$tmp/chart"
  grep -q "$(sha256sum "$tmp/chart" | cut -d' ' -f1)" "$tmp/index" || { echo "Empreinte invalide : $2"; exit 1; }
  mv "$tmp/chart" "$f"; rm -r "$tmp"
}
for c in base istiod gateway; do chart https://blob.istio.io/istio-release/charts $c $ISTIO; done
[ -f ".tools/charts/dapr-$DAPR.tgz" ] || retry .tools/bin/helm pull dapr --repo https://dapr.github.io/helm-charts/ --version $DAPR -d .tools/charts
hup() { local release=$1 file=$2; shift 2
  helm --kube-context $CTX upgrade --install "$release" ".tools/charts/$file.tgz" "$@" >/dev/null && echo "   $release"; }
hup istio-base base-$ISTIO -n istio-system --create-namespace --set defaultRevision=default
hup istiod istiod-$ISTIO -n istio-system --wait \
  --set global.hub=docker.io/istio --set resources.requests.memory=128Mi --set resources.requests.cpu=50m \
  --set autoscaleEnabled=false --set global.proxy.resources.requests.cpu=10m \
  --set global.proxy.resources.requests.memory=48Mi --set meshConfig.defaultConfig.concurrency=1
hup gateway gateway-$ISTIO -n istio-gateway --create-namespace \
  --set autoscaling.enabled=false --set resources.requests.cpu=20m --set resources.requests.memory=48Mi

echo "== 4/5 Dapr"
# Fail : un pod attend que Dapr soit prêt au lieu de démarrer sans sidecar (après un redémarrage du cluster).
hup dapr dapr-$DAPR -n dapr-system --create-namespace --wait \
  --set global.registry=docker.io/daprio --set global.actors.enabled=false --set global.scheduler.enabled=false \
  --set dapr_sidecar_injector.webhookFailurePolicy=Fail \
  --set dapr_sidecar_injector.namespaceSelector.matchLabels.istio-injection=enabled

echo "== 5/5 AutoCRM"
kubectl --context $CTX apply -k k8s
for s in customer sales appointment notification analytics; do
  kubectl --context $CTX -n autocrm rollout status "deploy/$s-service" --timeout=400s
done
kubectl --context $CTX -n autocrm rollout status deploy/grafana --timeout=300s
echo
echo "Application : http://localhost:8600"
echo "Grafana     : http://localhost:8600/grafana/d/autocrm"
