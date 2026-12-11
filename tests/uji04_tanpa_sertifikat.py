# UJ-04: klien tanpa sertifikat client mencoba memanggil Gateway.
# Gateway memakai mTLS (require_client_auth=True), jadi koneksi ini harus ditolak.
import os
import sys

import grpc

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "client"))
import storage_pb2  # noqa: E402
import storage_pb2_grpc  # noqa: E402

target = os.environ.get("DCSM_TARGET", "gateway.dcsm.local:443")
pki = os.environ.get("DCSM_PKI_DIR", os.path.join(HERE, "..", "pki"))

with open(os.path.join(pki, "ca-cert.pem"), "rb") as f:
    ca = f.read()

stub_cls = next(getattr(storage_pb2_grpc, n) for n in dir(storage_pb2_grpc) if n.endswith("Stub"))

# Hanya CA untuk memverifikasi server, tanpa kunci dan sertifikat client.
creds = grpc.ssl_channel_credentials(root_certificates=ca)

print(f"target: {target}")
print("kredensial: CA saja, tanpa sertifikat client")
with grpc.secure_channel(target, creds) as channel:
    stub = stub_cls(channel)
    try:
        stub.List(storage_pb2.ListRequest(), timeout=5)
        print("HASIL: koneksi DITERIMA tanpa sertifikat client (UJI GAGAL)")
    except grpc.RpcError as e:
        print(f"HASIL: koneksi DITOLAK, status={e.code().name}")
        print(f"detail: {(e.details() or '')[:200]}")
