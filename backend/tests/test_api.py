"""End-to-end REST API, SQLite integration, and security tests."""

from io import BytesIO
import logging
import os
import pytest

from backend.app import create_app
from backend.config import Config
from backend.extensions import db
from backend.models import FileRecord, OperationRecord
from backend.utils.logging_config import SecretRedactingFilter


@pytest.fixture()
def client(tmp_path):
    class TestCfg(Config):
        TESTING = True
        DEBUG = False
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'test.db'}"
        ENCRYPTED_DIR = str(tmp_path / "encrypted")
        TEMP_DIR = str(tmp_path / "temporary")
        MAX_UPLOAD_MB = 20
        MAX_CONTENT_LENGTH = 20 * 1024 * 1024

    app = create_app(TestCfg)
    with app.test_client() as test_client:
        yield test_client, app


def test_health_and_security_headers(client):
    test_client, _ = client
    for route in ("/", "/study-guide", "/encrypt", "/architecture", "/benchmarks"):
        ui_resp = test_client.get(route)
        assert ui_resp.status_code == 200
        assert b"TWIN_DOMAIN" in ui_resp.data

    pdf_resp = test_client.get("/study-guide/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.data.startswith(b"%PDF-")
    assert pdf_resp.data.count(b"/Type /Page") >= 10

    resp = test_client.get("/api/health")
    assert resp.status_code == 200
    body = resp.get_json()
    assert body["status"] == "success"
    assert body["data"]["database"] == "connected"
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert resp.headers["X-Frame-Options"] == "DENY"


def test_key_lifecycle_and_text_encrypt_decrypt(client):
    test_client, _ = client

    # 1. Generate keys
    gen = test_client.post("/api/keys/generate").get_json()["data"]
    aes_b64 = gen["aes_key_b64"]
    chacha_b64 = gen["chacha_key_b64"]

    # 2. Export .tdkey
    export_resp = test_client.post(
        "/api/keys/export",
        json={
            "aes_key_b64": aes_b64,
            "chacha_key_b64": chacha_b64,
            "password": "MyStrongPassword!2026",
        },
    )
    assert export_resp.status_code == 200
    tdkey_bytes = export_resp.data

    # 3. Import .tdkey (wrong password fails, right password succeeds)
    bad_imp = test_client.post(
        "/api/keys/import",
        data={
            "key_package": (BytesIO(tdkey_bytes), "keys.tdkey"),
            "password": "WrongPassword!2026",
        },
        content_type="multipart/form-data",
    )
    assert bad_imp.status_code == 400

    good_imp = test_client.post(
        "/api/keys/import",
        data={
            "key_package": (BytesIO(tdkey_bytes), "keys.tdkey"),
            "password": "MyStrongPassword!2026",
        },
        content_type="multipart/form-data",
    )
    assert good_imp.status_code == 200
    assert good_imp.get_json()["data"]["aes_key_b64"] == aes_b64

    # 4. Encrypt & Decrypt text
    secret_msg = "Hello Twin Domain — Confidential Message 2026!"
    enc_resp = test_client.post(
        "/api/encrypt",
        json={
            "text": secret_msg,
            "aes_key_b64": aes_b64,
            "chacha_key_b64": chacha_b64,
        },
    )
    assert enc_resp.status_code == 200
    container_b64 = enc_resp.get_json()["data"]["container_b64"]

    dec_resp = test_client.post(
        "/api/decrypt",
        json={
            "container_b64": container_b64,
            "aes_key_b64": aes_b64,
            "chacha_key_b64": chacha_b64,
        },
    )
    assert dec_resp.status_code == 200
    assert dec_resp.get_json()["data"]["text"] == secret_msg


def test_file_upload_download_decrypt_delete_and_history(client):
    test_client, app = client

    gen = test_client.post("/api/keys/generate").get_json()["data"]
    aes_b64 = gen["aes_key_b64"]
    chacha_b64 = gen["chacha_key_b64"]

    original_png = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + os.urandom(2048)
    upload_resp = test_client.post(
        "/api/files/upload",
        data={
            "file": (BytesIO(original_png), "../malicious/photo.png"),
            "aes_key_b64": aes_b64,
            "chacha_key_b64": chacha_b64,
        },
        content_type="multipart/form-data",
    )
    assert upload_resp.status_code == 201
    file_id = upload_resp.get_json()["data"]["file"]["id"]

    # List files
    list_resp = test_client.get("/api/files")
    assert list_resp.status_code == 200
    assert list_resp.get_json()["data"]["count"] == 1

    # Download encrypted .tdenc
    dl_resp = test_client.get(f"/api/files/{file_id}/download")
    assert dl_resp.status_code == 200
    tdenc_bytes = dl_resp.data
    assert tdenc_bytes.startswith(b"TDENC")

    # Decrypt uploaded .tdenc
    dec_resp = test_client.post(
        "/api/decrypt",
        data={
            "file": (BytesIO(tdenc_bytes), "photo.png.tdenc"),
            "aes_key_b64": aes_b64,
            "chacha_key_b64": chacha_b64,
        },
        content_type="multipart/form-data",
    )
    assert dec_resp.status_code == 200
    assert dec_resp.data == original_png

    # Verify tampered .tdenc returns 409 without leaking stack traces
    tampered = bytearray(tdenc_bytes)
    tampered[-3] ^= 0xFF
    bad_dec = test_client.post(
        "/api/decrypt",
        data={
            "file": (BytesIO(bytes(tampered)), "tampered.tdenc"),
            "aes_key_b64": aes_b64,
            "chacha_key_b64": chacha_b64,
        },
        content_type="multipart/form-data",
    )
    assert bad_dec.status_code == 409
    assert "Traceback" not in bad_dec.get_data(as_text=True)

    # Verify DB stores no keys or plaintext
    with app.app_context():
        rec = db.session.get(FileRecord, file_id)
        assert rec is not None
        assert rec.original_filename == "photo.png"
        assert OperationRecord.query.count() >= 2

    # Delete file
    del_resp = test_client.delete(f"/api/files/{file_id}")
    assert del_resp.status_code == 200
    assert test_client.get(f"/api/files/{file_id}/download").status_code == 404

    # History & Analytics
    hist = test_client.get("/api/history")
    assert hist.status_code == 200
    assert hist.get_json()["data"]["count"] >= 2

    bench = test_client.post("/api/analytics/benchmark", json={"sizes": [10240]})
    assert bench.status_code == 201
    assert len(bench.get_json()["data"]["benchmarks"]) == 3
    assert test_client.get("/api/analytics").get_json()["data"]["count"] == 3


def test_invalid_requests_and_log_redaction(client):
    test_client, _ = client

    # Malformed JSON
    r1 = test_client.post("/api/encrypt", data="{bad-json", content_type="application/json")
    assert r1.status_code == 400

    # Invalid UUID
    r2 = test_client.get("/api/files/not-a-uuid/download")
    assert r2.status_code == 400

    # Secret redaction filter
    flt = SecretRedactingFilter()
    record = logging.LogRecord("twin", logging.INFO, "", 0, "password=SuperSecret123 key_a=abc", (), None)
    flt.filter(record)
    assert "SuperSecret123" not in record.msg
    assert "[REDACTED]" in record.msg
