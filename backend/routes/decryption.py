"""Decryption API endpoint (/api/decrypt)."""

import base64
from io import BytesIO
import time
from flask import Blueprint, request, send_file

from backend.routes.helpers import (
    extract_keys_from_request,
    get_file_service,
    record_operation,
    success_response,
)
from backend.utils.exceptions import ValidationError

decryption_bp = Blueprint("decryption", __name__, url_prefix="/api")


@decryption_bp.post("/decrypt")
def decrypt_endpoint():
    t0 = time.perf_counter()
    file_service = get_file_service()
    keys, _ = extract_keys_from_request(allow_generate=False)

    if request.is_json:
        data = request.get_json(silent=True)
        if not isinstance(data, dict) or not data.get("container_b64"):
            raise ValidationError("JSON body must include 'container_b64'.")
        try:
            container_bytes = base64.b64decode(data["container_b64"], validate=True)
        except Exception as exc:
            raise ValidationError("container_b64 must be valid base64.") from exc

        result = file_service.decrypt_bytes(container_bytes, keys)
        duration = time.perf_counter() - t0
        record_operation("DECRYPT_TEXT", duration, "SUCCESS")

        response_data = {
            "file_id": result.file_id,
            "original_filename": result.original_filename,
            "original_extension": result.original_extension,
            "original_size": result.original_size,
            "content_type": result.content_type,
            "processing_duration": round(duration, 6),
        }
        if result.content_type == "text":
            try:
                response_data["text"] = result.plaintext.decode("utf-8")
            except UnicodeDecodeError:
                response_data["plaintext_b64"] = base64.b64encode(result.plaintext).decode("ascii")
        else:
            response_data["plaintext_b64"] = base64.b64encode(result.plaintext).decode("ascii")
        return success_response(response_data, 200)

    uploaded = request.files.get("file")
    if uploaded is None:
        raise ValidationError("Multipart request must include encrypted '.tdenc' file.")

    container_bytes = uploaded.read()
    result = file_service.decrypt_bytes(container_bytes, keys)
    duration = time.perf_counter() - t0
    record_operation("DECRYPT_FILE", duration, "SUCCESS")

    return send_file(
        BytesIO(result.plaintext),
        as_attachment=True,
        download_name=result.original_filename,
        mimetype="application/octet-stream",
    )
