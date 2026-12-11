#!/usr/bin/env bash
# Build image, buat Secret dari pki/ dan users.json, deploy manifest k8s/ ke minikube.
# Prasyarat: minikube start, addon ingress aktif, folder pki/ dan users.json lokal tersedia.
set -euo pipefail
cd "$(dirname "$0")/.."

NS=dcsm
PKI=pki

for f in ca-cert.pem gateway-cert.pem gateway-key.pem \
         storage-primary-cert.pem storage-primary-key.pem \
         storage-backup-cert.pem storage-backup-key.pem; do
  [ -f "$PKI/$f" ] || { echo "GAGAL: $PKI/$f tidak ditemukan"; exit 1; }
done
[ -f users.json ] || { echo "GAGAL: users.json tidak ditemukan"; exit 1; }

echo "[1/6] Build image"
docker build -t dcsm-gateway:1.0 -f k8s/Dockerfile.gateway .
docker build -t dcsm-storage:1.0 -f k8s/Dockerfile.storage storage/storage-primary

echo "[2/6] Muat image ke minikube"
minikube image load dcsm-gateway:1.0
minikube image load dcsm-storage:1.0

echo "[3/6] Namespace"
kubectl apply -f k8s/00-namespace.yaml

echo "[4/6] Secret dari pki/ dan users.json"
mk() { kubectl -n "$NS" create secret generic "$@" --dry-run=client -o yaml | kubectl apply -f -; }
mk gateway-tls --from-file="$PKI/ca-cert.pem" --from-file="$PKI/gateway-cert.pem" --from-file="$PKI/gateway-key.pem"
mk primary-tls --from-file="$PKI/ca-cert.pem" --from-file="$PKI/storage-primary-cert.pem" --from-file="$PKI/storage-primary-key.pem"
mk backup-tls --from-file="$PKI/ca-cert.pem" --from-file="$PKI/storage-backup-cert.pem" --from-file="$PKI/storage-backup-key.pem"
mk gateway-users --from-file=users.json

echo "[5/6] Apply manifest"
kubectl -n ingress-nginx wait --for=condition=Ready pod -l app.kubernetes.io/component=controller --timeout=300s
for m in 10-rbac 20-storage 30-gateway 40-ingress 50-networkpolicy; do
  kubectl apply -f "k8s/$m.yaml"
done

echo "[6/6] Tunggu Pod siap dan aktifkan SSL passthrough"
kubectl -n "$NS" rollout status statefulset/storage-primary --timeout=300s
kubectl -n "$NS" rollout status statefulset/storage-backup --timeout=300s
kubectl -n "$NS" rollout status deployment/gateway --timeout=300s
bash scripts/enable-ssl-passthrough.sh
kubectl -n "$NS" get pods,svc,ingress
echo "SELESAI"
