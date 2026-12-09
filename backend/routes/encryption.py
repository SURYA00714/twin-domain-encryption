"""Encryption API endpoint (/api/encrypt)."""

import base64
import time
from flask import Blueprint, request

from backend.extensions import db
from backend.models import FileRecord
from backend.routes.helpers import (
    extract_keys_from_request,
    get_file_service,
    record_operation,
    success_response,
)
from backend.utils.exceptions import ValidationError

encryption_bp = Blueprint("encryption", __name__, url_prefix="/api")


@encryption_bp.post("/encrypt")
def encrypt_endpoint():
    t0 = time.perf_counter()
    file_service = get_file_service()
    keys, generated = extract_keys_from_request(allow_generate=True)

    if request.is_json:
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or "text" not in data:
            raise ValidationError("JSON body must include 'text' field.")
        text = data.get("text")
        if not isinstance(text, str) or not text:
            raise ValidationError("'text' must be a non-empty string.")

        result = file_service.encrypt_text(text, keys)
        duration = time.perf_counter() - t0
        record_operation("ENCRYPT_TEXT", duration, "SUCCESS")

        payload = {
            "mode": "text",
            "file_id": result.file_id,
            "original_size": result.original_size,
            "encrypted_size": result.encrypted_size,
            "container_b64": base64.b64encode(result.container_bytes).decode("ascii"),
            "processing_duration": round(duration, 6),
        }
        if generated:
            payload["generated_keys"] = keys.to_b64_dict()
        return success_response(payload, 200)

    uploaded = request.files.get("file")
    if uploaded is None:
        raise ValidationError("Multipart request must include a 'file' field or JSON 'text'.")

    raw_bytes = uploaded.read()
    result, stored_filename = file_service.encrypt_and_store_file(
        raw_bytes, uploaded.filename, keys
    )

    file_record = FileRecord(
        id=result.file_id,
        original_filename=result.original_filename,
        stored_filename=stored_filename,
        file_extension=result.original_extension,
        original_size=result.original_size,
        encrypted_size=result.encrypted_size,
        storage_status="STORED",
    )
    db.session.add(file_record)
    db.session.commit()

    duration = time.perf_counter() - t0
    record_operation("ENCRYPT_FILE", duration, "SUCCESS", file_id=result.file_id)

    payload = {
        "mode": "file",
        "file": file_record.to_dict(),
        "download_url": f"/api/files/{result.file_id}/download",
        "processing_duration": round(duration, 6),
    }
    if generated:
        payload["generated_keys"] = keys.to_b64_dict()
    return success_response(payload, 201)
