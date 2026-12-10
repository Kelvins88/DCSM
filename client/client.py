import grpc
import json
import os
import sys

import storage_pb2
import storage_pb2_grpc

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Semua nilai bisa diganti lewat environment variable. Sertifikat dan token
# dibaca dari folder pki/ yang berada di luar git (lihat .gitignore).
PKI_DIR = os.environ.get("DCSM_PKI_DIR", os.path.join(BASE_DIR, "..", "pki"))
TARGET = os.environ.get("DCSM_TARGET", "gateway.dcsm.local:443")
TOKENS_FILE = os.environ.get("DCSM_TOKENS_FILE", os.path.join(PKI_DIR, "client-tokens.json"))


def load_tokens():
    try:
        with open(TOKENS_FILE) as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Berkas token tidak ditemukan: {TOKENS_FILE}")
        sys.exit(1)


def get_stub():
    with open(os.path.join(PKI_DIR, "client-key.pem"), "rb") as f:
        private_key = f.read()
    with open(os.path.join(PKI_DIR, "client-cert.pem"), "rb") as f:
        certificate_chain = f.read()
    with open(os.path.join(PKI_DIR, "ca-cert.pem"), "rb") as f:
        root_cert = f.read()

    credentials = grpc.ssl_channel_credentials(
        root_certificates=root_cert,
        private_key=private_key,
        certificate_chain=certificate_chain,
    )

    channel = grpc.secure_channel(TARGET, credentials)
    return storage_pb2_grpc.StorageStub(channel)


def get_token(username):
    token = load_tokens().get(username)
    if token is None:
        print(f"User '{username}' tidak dikenal di sisi client (cek {TOKENS_FILE})")
        sys.exit(1)
    return token


def do_upload(username, filepath, label):
    with open(filepath, "rb") as f:
        content = f.read()

    filename = filepath.split("/")[-1].split("\\")[-1]
    stub = get_stub()
    reply = stub.Upload(storage_pb2.UploadRequest(
        token=get_token(username),
        username=username,
        filename=filename,
        content=content,
        label=label,
    ))
    print("Success:", reply.success)
    print("Message:", reply.message)
    if reply.checksum:
        print("Checksum:", reply.checksum)


def do_download(username, filename):
    stub = get_stub()
    reply = stub.Download(storage_pb2.DownloadRequest(
        token=get_token(username),
        username=username,
        filename=filename,
    ))
    print("Success:", reply.success)
    print("Message:", reply.message)
    if reply.success:
        out = "downloaded_" + filename
        with open(out, "wb") as f:
            f.write(reply.content)
        print("Tersimpan sebagai:", out)
        print("Checksum:", reply.checksum)


def do_list(username):
    stub = get_stub()
    reply = stub.List(storage_pb2.ListRequest(
        token=get_token(username),
        username=username,
    ))
    if not reply.files:
        print("(kosong atau tidak diizinkan)")
    for f in reply.files:
        print(f"{f.filename:25} | {f.label:12} | owner={f.owner} | {f.checksum[:16]}...")


def do_delete(username, filename):
    stub = get_stub()
    reply = stub.Delete(storage_pb2.DeleteRequest(
        token=get_token(username),
        username=username,
        filename=filename,
    ))
    print("Success:", reply.success)
    print("Message:", reply.message)


def usage():
    print("Cara pakai:")
    print("  python client.py upload   <user> <filepath> <label>")
    print("  python client.py download <user> <filename>")
    print("  python client.py list     <user>")
    print("  python client.py delete   <user> <filename>")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        usage()
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "upload" and len(sys.argv) == 5:
        do_upload(sys.argv[2], sys.argv[3], sys.argv[4])
    elif cmd == "download" and len(sys.argv) == 4:
        do_download(sys.argv[2], sys.argv[3])
    elif cmd == "list" and len(sys.argv) == 3:
        do_list(sys.argv[2])
    elif cmd == "delete" and len(sys.argv) == 4:
        do_delete(sys.argv[2], sys.argv[3])
    else:
        usage()
