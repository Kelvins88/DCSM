# Secure Distributed File Storage di Kubernetes

UAS Distributed Computing Security Model (1604C49G), Universitas Surabaya, KP R.

Anggota: Ericko Sutanto (160423088), Kelvin Letsen (160423109), Adrian Devon Budiman (160423118).

Sistem penyimpanan berkas dari UTS (Gateway, Storage Primary, Storage Backup dengan gRPC dan mTLS)
dijalankan di minikube pada namespace `dcsm`. Client terhubung ke Gateway lewat Ingress dengan
SSL passthrough di `gateway.dcsm.local:443`. Penjelasan arsitektur dan kontrol keamanan ada di
Design & Security Document.

## Isi repo

- `k8s/` manifest Kubernetes dan Dockerfile
- `scripts/` skrip deploy dan aktivasi SSL passthrough
- `tests/` skrip pengujian
- `bukti/` output terminal hasil pengujian dan skenario insiden
- `gateway/`, `storage/`, `client/`, `proto/` kode aplikasi dari UTS

Berkas Docker Compose dan `run_tests.sh` adalah peninggalan UTS dan tidak dipakai lagi.

## Persiapan

Dibutuhkan Docker, kubectl, minikube dengan Calico dan addon ingress, serta Python 3.

```bash
minikube start --cni=calico
minikube addons enable ingress
echo "$(minikube ip) gateway.dcsm.local" | sudo tee -a /etc/hosts
python3 -m venv venv && source venv/bin/activate
pip install grpcio==1.84.0 protobuf==7.36.2
```

Sertifikat, kunci, dan token tidak disimpan di repo. Sebelum deploy, folder `pki/` (sertifikat CA,
Gateway, Storage, client, dan `client-tokens.json`) serta `users.json` di root repo harus sudah ada.

## Deploy

```bash
./scripts/deploy.sh
```

Setiap kali minikube dinyalakan ulang, jalankan `./scripts/enable-ssl-passthrough.sh` setelah semua Pod siap.

## Menjalankan client

Dari folder `client/`:

```bash
python client.py upload <user> <file> <label>
python client.py download <user> <file>
python client.py list <user>
```

Pengguna uji: `admin1` (admin, Secret), `budi` (staff, Confidential), `citra` (guest, Public).

## Pengujian

Daftar skenario UJ-01 sampai UJ-08 beserta ekspektasinya ada di laporan. Skrip pendukung:

```bash
python tests/uji04_tanpa_sertifikat.py      # UJ-04 client tanpa sertifikat
kubectl apply -f tests/netpol-test-pod.yaml  # UJ-05 lalu cek: kubectl -n dcsm logs netpol-test
python tests/cek_kredensial.py               # UJ-07 pemindaian kredensial
```
