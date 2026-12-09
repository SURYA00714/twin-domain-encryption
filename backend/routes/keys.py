"""Key management API endpoints (/api/keys/*)."""

import time
from flask import Blueprint, Response, request

from backend.crypto.key_manager import (
    TwinKeyPair,
    export_key_package,
    generate_twin_keys,
    import_key_package,
)
from backend.routes.helpers import record_operation, success_response
from backend.utils.exceptions import ValidationError

keys_bp = Blueprint("keys", __name__, url_prefix="/api/keys")


@keys_bp.post("/generate")
def generate_keys():
    t0 = time.perf_counter()
    keys = generate_twin_keys()
    duration = time.perf_counter() - t0
    record_operation("KEY_GENERATE", duration, "SUCCESS")
    return success_response(
        {
            **keys.to_b64_dict(),
            "algorithms": {
                "domain_a": "AES-256-GCM",
                "domain_b": "ChaCha20-Poly1305",
            },
            "note": "Store these keys securely. They are never saved on the server.",
        },
        201,
    )


@keys_bp.post("/export")
def export_keys():
    t0 = time.perf_counter()
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError("Valid JSON payload is required.")

    aes_b64 = data.get("aes_key_b64")
    chacha_b64 = data.get("chacha_key_b64")
    password = data.get("password")

    if not (aes_b64 and chacha_b64 and password):
        raise ValidationError("aes_key_b64, chacha_key_b64, and password are required.")

    keys = TwinKeyPair.from_b64_pair(aes_b64, chacha_b64)
    package_bytes = export_key_package(keys, password)
    duration = time.perf_counter() - t0
    record_operation("KEY_EXPORT", duration, "SUCCESS")

    return Response(
        package_bytes,
        status=200,
        mimetype="application/octet-stream",
        headers={"Content-Disposition": 'attachment; filename="twin_domain.tdkey"'},
    )


@keys_bp.post("/import")
def import_keys():
    t0 = time.perf_counter()
    if request.is_json:
        data = request.get_json(silent=True) or {}
        password = data.get("password", "")
        pkg_raw = data.get("key_package")
        if not pkg_raw:
            raise ValidationError("key_package is required.")
        pkg_bytes = str(pkg_raw).encode("utf-8")
    else:
        pkg_file = request.files.get("key_package")
        password = request.form.get("password", "")
        if pkg_file is None:
            raise ValidationError("key_package file is required.")
        pkg_bytes = pkg_file.read()

    keys = import_key_package(pkg_bytes, password)
    duration = time.perf_counter() - t0
    record_operation("KEY_IMPORT", duration, "SUCCESS")
    return success_response({"valid": True, **keys.to_b64_dict()})
