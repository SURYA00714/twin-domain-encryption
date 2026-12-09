"""Input, cryptographic parameter, filename, and payload validators."""

import os
import uuid
from werkzeug.utils import secure_filename
from backend.utils.exceptions import ValidationError, KeyValidationError, PayloadTooLargeError

KEY_SIZE_BYTES = 32  # 256-bit
NONCE_SIZE_BYTES = 12  # 96-bit
MAX_FILENAME_LENGTH = 200
MAX_TEXT_LENGTH = 5 * 1024 * 1024  # 5 MB for inline text API


def validate_bytes(data: bytes, name: str = "data", allow_empty: bool = False) -> bytes:
    """Ensure input is bytes and respects emptiness constraint."""
    if not isinstance(data, (bytes, bytearray)):
        raise ValidationError(f"{name} must be bytes.")
    raw = bytes(data)
    if not allow_empty and len(raw) == 0:
        raise ValidationError(f"{name} must not be empty.")
    return raw


def validate_key_256(key: bytes, label: str = "key") -> bytes:
    """Validate that a cryptographic key is exactly 32 bytes (256 bits)."""
    if not isinstance(key, (bytes, bytearray)):
        raise KeyValidationError(f"{label} must be raw bytes.")
    raw = bytes(key)
    if len(raw) != KEY_SIZE_BYTES:
        raise KeyValidationError(
            f"{label} must be {KEY_SIZE_BYTES} bytes (256 bits), got {len(raw)} bytes."
        )
    return raw


def validate_nonce_96(nonce: bytes, label: str = "nonce") -> bytes:
    """Validate that an AEAD nonce is exactly 12 bytes (96 bits)."""
    if not isinstance(nonce, (bytes, bytearray)):
        raise ValidationError(f"{label} must be raw bytes.")
    raw = bytes(nonce)
    if len(raw) != NONCE_SIZE_BYTES:
        raise ValidationError(
            f"{label} must be {NONCE_SIZE_BYTES} bytes (96 bits), got {len(raw)} bytes."
        )
    return raw


def sanitize_original_filename(filename: str | None) -> tuple[str, str]:
    """Safely sanitize untrusted client filename and extract extension.

    Returns (safe_filename, extension_with_dot_or_empty).
    Never used directly as a filesystem storage path.
    """
    if not filename or not isinstance(filename, str):
        return "untitled.bin", ".bin"

    # Reject explicit path traversal characters early before sanitizing
    base = os.path.basename(filename.replace("\\", "/"))
    cleaned = secure_filename(base)
    if not cleaned:
        cleaned = "untitled.bin"

    if len(cleaned) > MAX_FILENAME_LENGTH:
        stem, ext = os.path.splitext(cleaned)
        cleaned = stem[: MAX_FILENAME_LENGTH - len(ext)] + ext

    _, ext = os.path.splitext(cleaned)
    return cleaned, ext.lower()


def validate_file_size(size_bytes: int, max_bytes: int) -> None:
    """Enforce maximum upload/input size."""
    if size_bytes <= 0:
        raise ValidationError("File or payload must not be empty.")
    if size_bytes > max_bytes:
        raise PayloadTooLargeError(
            f"Payload size ({size_bytes} bytes) exceeds limit ({max_bytes} bytes)."
        )


def validate_uuid(value: str, label: str = "file_id") -> str:
    """Validate canonical UUID string."""
    try:
        parsed = uuid.UUID(str(value))
        return str(parsed)
    except (ValueError, AttributeError, TypeError) as exc:
        raise ValidationError(f"Invalid {label} format.") from exc
