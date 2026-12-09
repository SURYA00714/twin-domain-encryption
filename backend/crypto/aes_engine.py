"""Domain A cryptographic engine: AES-256-GCM (Authenticated Encryption with Associated Data)."""

import os
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from backend.utils.exceptions import AuthenticationFailedError
from backend.utils.validators import (
    NONCE_SIZE_BYTES,
    validate_bytes,
    validate_key_256,
    validate_nonce_96,
)

ALGORITHM_ID = "AES-256-GCM"
ALGORITHM_CODE = 0x01
GCM_TAG_SIZE_BYTES = 16


def generate_key() -> bytes:
    """Generate a cryptographically secure 256-bit AES key."""
    return AESGCM.generate_key(bit_length=256)


def generate_nonce() -> bytes:
    """Generate a fresh 96-bit (12-byte) random nonce."""
    return os.urandom(NONCE_SIZE_BYTES)


def encrypt(
    plaintext: bytes,
    key: bytes,
    associated_data: bytes | None = None,
    nonce: bytes | None = None,
) -> tuple[bytes, bytes]:
    """Encrypt plaintext with AES-256-GCM.

    Returns (nonce_12_bytes, ciphertext_with_tag).
    """
    valid_key = validate_key_256(key, "AES key")
    valid_plaintext = validate_bytes(plaintext, "plaintext", allow_empty=False)
    valid_nonce = generate_nonce() if nonce is None else validate_nonce_96(nonce, "AES nonce")
    aad = bytes(associated_data) if associated_data is not None else None

    cipher = AESGCM(valid_key)
    ciphertext = cipher.encrypt(valid_nonce, valid_plaintext, aad)
    return valid_nonce, ciphertext


def decrypt(
    ciphertext: bytes,
    key: bytes,
    nonce: bytes,
    associated_data: bytes | None = None,
) -> bytes:
    """Decrypt and verify AES-256-GCM ciphertext.

    Raises AuthenticationFailedError if the authentication tag or AAD check fails.
    """
    valid_key = validate_key_256(key, "AES key")
    valid_nonce = validate_nonce_96(nonce, "AES nonce")
    valid_ciphertext = validate_bytes(ciphertext, "ciphertext", allow_empty=False)
    if len(valid_ciphertext) < GCM_TAG_SIZE_BYTES:
        raise AuthenticationFailedError("Ciphertext is truncated or invalid.")
    aad = bytes(associated_data) if associated_data is not None else None

    cipher = AESGCM(valid_key)
    try:
        return cipher.decrypt(valid_nonce, valid_ciphertext, aad)
    except InvalidTag as exc:
        raise AuthenticationFailedError(
            "Domain A (AES-256-GCM) authentication failed."
        ) from exc
