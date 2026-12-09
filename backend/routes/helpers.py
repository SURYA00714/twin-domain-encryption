"""Shared request parsing, key extraction, and operation-logging helpers for routes."""

from flask import current_app, jsonify, request
from backend.crypto.key_manager import TwinKeyPair, generate_twin_keys, import_key_package
from backend.extensions import db
from backend.models import OperationRecord
from backend.services.file_service import FileService
from backend.services.storage_service import StorageService
from backend.utils.exceptions import ValidationError


def get_storage_service() -> StorageService:
    return StorageService(
        encrypted_dir=current_app.config["ENCRYPTED_DIR"],
        temp_dir=current_app.config["TEMP_DIR"],
    )


def get_file_service() -> FileService:
    return FileService(
        storage=get_storage_service(),
        max_upload_bytes=current_app.config["MAX_CONTENT_LENGTH"],
    )


def extract_keys_from_request(allow_generate: bool = False) -> tuple[TwinKeyPair, bool]:
    """Extract TwinKeyPair from either JSON body or multipart form.

    Supports:
    1. Direct pair: aes_key_b64 + chacha_key_b64
    2. Key package: key_package file (multipart) or key_package_text (JSON/form) + password
    3. Auto-generation (only when allow_generate=True and no keys provided)

    Returns (TwinKeyPair, was_generated).
    """
    data = request.get_json(silent=True) if request.is_json else request.form

    aes_b64 = data.get("aes_key_b64") if data else None
    chacha_b64 = data.get("chacha_key_b64") if data else None
    if aes_b64 or chacha_b64:
        if not (aes_b64 and chacha_b64):
            raise ValidationError("Both aes_key_b64 and chacha_key_b64 are required.")
        return TwinKeyPair.from_b64_pair(aes_b64, chacha_b64), False

    password = data.get("password") if data else None
    pkg_file = request.files.get("key_package") if request.files else None
    pkg_text = data.get("key_package") if data else None

    if pkg_file is not None or pkg_text is not None:
        if not password:
            raise ValidationError("Password is required to unlock the key package.")
        pkg_bytes = pkg_file.read() if pkg_file is not None else str(pkg_text).encode("utf-8")
        return import_key_package(pkg_bytes, password), False

    if allow_generate:
        return generate_twin_keys(), True

    raise ValidationError(
        "Cryptographic keys are required (provide aes_key_b64 + chacha_key_b64 or key_package + password)."
    )


def record_operation(
    operation_type: str,
    duration_seconds: float,
    status: str,
    file_id: str | None = None,
    algorithm_configuration: str = "AES-256-GCM + ChaCha20-Poly1305",
) -> None:
    """Persist an operation audit record (never storing secrets or plaintext)."""
    op = OperationRecord(
        file_id=file_id,
        operation_type=operation_type,
        algorithm_configuration=algorithm_configuration,
        processing_duration=duration_seconds,
        operation_status=status,
    )
    db.session.add(op)
    db.session.commit()


def success_response(data: dict, status_code: int = 200):
    return jsonify({"status": "success", "data": data}), status_code
