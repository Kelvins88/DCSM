#!/usr/bin/env python3
"""UJ-07: pemeriksaan kredensial yang tertinggal di repo Git, manifest Kubernetes, dan image container.

Yang dicari: kunci privat, token pengguna yang sedang aktif, berkas kredensial
(users.json, client-tokens.json, *-key.pem), objek Secret di manifest, dan
variabel env bernama PASSWORD/TOKEN/SECRET/API_KEY yang diisi nilai langsung.
Nilai rahasia tidak pernah dicetak. Keluar dengan kode 1 bila ada temuan.
Folder tambahan dapat diperiksa lewat env SCAN_EXTRA.
"""
import glob
import json
import os
import re
import subprocess
import sys
import tarfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IMAGES = ["dcsm-gateway:1.0", "dcsm-storage:1.0"]
KEY_RE = re.compile(rb"-----BEGIN (RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----")
BAD_NAME_RE = re.compile(r"(-key\.pem|\.key|users\.json|client-tokens\.json|\.env)$")
ENV_NAME_RE = re.compile(r"-\s*name:\s*\S*(PASS|TOKEN|SECRET|API_?KEY)", re.I)
MAX_SIZE = 5 * 1024 * 1024
temuan = []


def lapor(lokasi, alasan):
    temuan.append((lokasi, alasan))
    print(f"  TEMUAN: {lokasi} -> {alasan}")


def muat_token():
    """Token aktif dari pki/client-tokens.json, hanya untuk dicocokkan."""
    hasil = set()

    def kumpulkan(o):
        if isinstance(o, dict):
            for v in o.values():
                kumpulkan(v)
        elif isinstance(o, list):
            for v in o:
                kumpulkan(v)
        elif isinstance(o, str) and len(o) >= 16:
            hasil.add(o.encode())

    path = os.path.join(ROOT, "pki", "client-tokens.json")
    if os.path.exists(path):
        with open(path) as f:
            kumpulkan(json.load(f))
    return hasil


def periksa_isi(lokasi, data, token):
    if KEY_RE.search(data):
        lapor(lokasi, "kunci privat")
    if any(t in data for t in token):
        lapor(lokasi, "token pengguna aktif")


def periksa_manifest(lokasi, teks):
    baris = teks.splitlines()
    for i, b in enumerate(baris):
        if re.match(r"\s*kind:\s*Secret\s*$", b):
            lapor(lokasi, f"objek Secret ditulis di manifest (baris {i + 1})")
        if ENV_NAME_RE.search(b) and i + 1 < len(baris) and re.match(r"\s*value:", baris[i + 1]):
            lapor(lokasi, f"env rahasia diisi nilai langsung (baris {i + 2})")


def periksa_berkas(path, nama, token):
    if BAD_NAME_RE.search(nama):
        lapor(nama, "nama berkas kredensial")
    if os.path.isfile(path) and os.path.getsize(path) <= MAX_SIZE:
        with open(path, "rb") as f:
            data = f.read()
        periksa_isi(nama, data, token)
        if nama.endswith((".yaml", ".yml")):
            periksa_manifest(nama, data.decode("utf-8", "replace"))


def periksa_repo(token):
    print("=== 1. berkas yang dilacak Git ===")
    out = subprocess.run(["git", "-C", ROOT, "ls-files", "-z"], capture_output=True, check=True).stdout
    berkas = [p for p in out.decode().split("\0") if p]
    for p in berkas:
        periksa_berkas(os.path.join(ROOT, p), p, token)
    print(f"  diperiksa: {len(berkas)} berkas")


def periksa_k8s(token):
    print("=== 2. manifest Kubernetes (k8s/, tests/) ===")
    daftar = sorted(glob.glob(os.path.join(ROOT, "k8s", "*.y*ml")) + glob.glob(os.path.join(ROOT, "tests", "*.y*ml")))
    for p in daftar:
        with open(p) as f:
            periksa_manifest(os.path.relpath(p, ROOT), f.read())
    print(f"  diperiksa: {len(daftar)} manifest")


def periksa_image(img, token):
    print(f"=== 3. image {img} (folder aplikasi /app dan berkas kredensial di seluruh image) ===")
    cid = subprocess.run(["docker", "create", img], capture_output=True, text=True, check=True).stdout.strip()
    jumlah = 0
    try:
        proc = subprocess.Popen(["docker", "export", cid], stdout=subprocess.PIPE)
        with tarfile.open(fileobj=proc.stdout, mode="r|") as tar:
            for m in tar:
                if not m.isfile():
                    continue
                nama = m.name
                if BAD_NAME_RE.search(nama) and not nama.startswith(("usr/", "lib/", "etc/ssl/")):
                    lapor(f"{img}:/{nama}", "nama berkas kredensial")
                if nama.startswith("app/") and m.size <= MAX_SIZE:
                    jumlah += 1
                    periksa_isi(f"{img}:/{nama}", tar.extractfile(m).read(), token)
        proc.wait()
    finally:
        subprocess.run(["docker", "rm", cid], capture_output=True)
    print(f"  diperiksa: {jumlah} berkas di /app")


def periksa_extra(path, token):
    print(f"=== 4. folder tambahan {path} ===")
    for p in sorted(glob.glob(os.path.join(path, "**", "*"), recursive=True)):
        periksa_berkas(p, p, token)


def main():
    token = muat_token()
    print(f"token aktif yang dicocokkan: {len(token)} (nilai tidak dicetak)")
    periksa_repo(token)
    periksa_k8s(token)
    for img in IMAGES:
        periksa_image(img, token)
    extra = os.environ.get("SCAN_EXTRA")
    if extra:
        periksa_extra(extra, token)
    if temuan:
        print(f"HASIL: {len(temuan)} TEMUAN kredensial")
        sys.exit(1)
    print("HASIL: BERSIH, tidak ada kredensial tertinggal")


if __name__ == "__main__":
    main()
