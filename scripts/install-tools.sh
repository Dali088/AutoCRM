#!/usr/bin/env bash
# Installe k3d et helm dans .tools/bin (aucun sudo, rien hors du projet).
set -euo pipefail
cd "$(dirname "$0")/.."
K3D_VERSION=v5.9.0
HELM_VERSION=v4.3.3
mkdir -p .tools/bin
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT

if [ ! -x .tools/bin/k3d ]; then
  base="https://github.com/k3d-io/k3d/releases/download/$K3D_VERSION"
  curl -fsSL "$base/k3d-linux-amd64" -o "$tmp/k3d-linux-amd64"
  curl -fsSL "$base/checksums.txt" -o "$tmp/checksums.txt"
  want=$(grep 'k3d-linux-amd64$' "$tmp/checksums.txt" | awk '{print $1}')
  echo "$want  $tmp/k3d-linux-amd64" | sha256sum -c -
  install -m 755 "$tmp/k3d-linux-amd64" .tools/bin/k3d
fi
if [ ! -x .tools/bin/helm ]; then
  f="helm-$HELM_VERSION-linux-amd64.tar.gz"
  curl -fsSL "https://get.helm.sh/$f" -o "$tmp/$f"
  curl -fsSL "https://get.helm.sh/$f.sha256sum" -o "$tmp/$f.sha256sum"
  (cd "$tmp" && sha256sum -c "$f.sha256sum" && tar xzf "$f")
  install -m 755 "$tmp/linux-amd64/helm" .tools/bin/helm
fi
.tools/bin/k3d version
.tools/bin/helm version --short
