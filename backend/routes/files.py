"""Encrypted file management API endpoints (/api/files/*)."""

from io import BytesIO
import time
from flask import Blueprint, request, send_file

from backend.extensions import db
from backend.models import FileRecord
from backend.routes.helpers import (
    extract_keys_from_request,
    get_file_service,
    get_storage_service,
    record_operation,
    success_response,
)
from backend.utils.exceptions import FileNotFoundError_, ValidationError
from backend.utils.validators import validate_uuid

files_bp = Blueprint("files", __name__, url_prefix="/api/files")


@files_bp.post("/upload")
def upload_file():
    t0 = time.perf_counter()
    uploaded = request.files.get("file")
    if uploaded is None:
        raise ValidationError("No file provided in 'file' field.")

    keys, generated = extract_keys_from_request(allow_generate=True)
    file_service = get_file_service()
    result, stored_filename = file_service.encrypt_and_store_file(
        uploaded.read(), uploaded.filename, keys
    )

    record = FileRecord(
        id=result.file_id,
        original_filename=result.original_filename,
        stored_filename=stored_filename,
        file_extension=result.original_extension,
        original_size=result.original_size,
        encrypted_size=result.encrypted_size,
        storage_status="STORED",
    )
    db.session.add(record)
    db.session.commit()

    duration = time.perf_counter() - t0
    record_operation("UPLOAD_ENCRYPT", duration, "SUCCESS", file_id=result.file_id)

    payload = {
        "file": record.to_dict(),
        "download_url": f"/api/files/{result.file_id}/download",
    }
    if generated:
        payload["generated_keys"] = keys.to_b64_dict()
    return success_response(payload, 201)


@files_bp.get("")
def list_files():
    records = FileRecord.query.order_by(FileRecord.created_at.desc()).all()
    return success_response({"files": [r.to_dict() for r in records], "count": len(records)})


@files_bp.get("/<file_id>/download")
def download_encrypted_file(file_id: str):
    valid_id = validate_uuid(file_id, "file_id")
    record = db.session.get(FileRecord, valid_id)
    if record is None or record.storage_status != "STORED":
        raise FileNotFoundError_("Encrypted file record not found.")

    storage = get_storage_service()
    encrypted_bytes = storage.read_encrypted(record.stored_filename)
    download_name = f"{record.original_filename}.tdenc"

    return send_file(
        BytesIO(encrypted_bytes),
        as_attachment=True,
        download_name=download_name,
        mimetype="application/octet-stream",
    )


@files_bp.delete("/<file_id>")
def delete_file(file_id: str):
    t0 = time.perf_counter()
    valid_id = validate_uuid(file_id, "file_id")
    record = db.session.get(FileRecord, valid_id)
    if record is None:
        raise FileNotFoundError_("File record not found.")

    storage = get_storage_service()
    storage.delete_encrypted(record.stored_filename)
    db.session.delete(record)
    db.session.commit()

    duration = time.perf_counter() - t0
    record_operation("DELETE_FILE", duration, "SUCCESS")
    return success_response({"deleted": True, "file_id": valid_id})
