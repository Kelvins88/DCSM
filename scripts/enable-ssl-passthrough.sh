#!/usr/bin/env bash
# Mengaktifkan SSL passthrough pada ingress-nginx Minikube.
# Addon ingress Minikube dapat mengembalikan konfigurasi controller saat minikube start,
# sehingga skrip ini dijalankan ulang setiap selesai minikube start.
set -euo pipefail
NS=ingress-nginx
DEP=ingress-nginx-controller

args() {
  kubectl -n "$NS" get deploy "$DEP" -o jsonpath='{.spec.template.spec.containers[0].args}'
}

if args | grep -q -- '--enable-ssl-passthrough'; then
  echo "SSL passthrough sudah aktif"
else
  kubectl -n "$NS" patch deploy "$DEP" --type=json \
    -p='[{"op":"add","path":"/spec/template/spec/containers/0/args/-","value":"--enable-ssl-passthrough"}]'
  kubectl -n "$NS" rollout status deploy "$DEP" --timeout=180s
fi

args | tr ',' '\n' | grep -- '--enable-ssl-passthrough'
