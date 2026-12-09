"""Domain B cryptographic engine: ChaCha20-Poly1305 (Authenticated Encryption with Associated Data)."""

import os
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305

from backend.utils.exceptions import AuthenticationFailedError
from backend.utils.validators import (
    NONCE_SIZE_BYTES,
    validate_bytes,
    validate_key_256,
    validate_nonce_96,
)

ALGORITHM_ID = "ChaCha20-Poly1305"
ALGORITHM_CODE = 0x02
POLY1305_TAG_SIZE_BYTES = 16


def generate_key() -> bytes:
    """Generate a cryptographically secure 256-bit ChaCha20-Poly1305 key."""
    return ChaCha20Poly1305.generate_key()


def generate_nonce() -> bytes:
    """Generate a fresh 96-bit (12-byte) random nonce."""
    return os.urandom(NONCE_SIZE_BYTES)


def encrypt(
    plaintext: bytes,
    key: bytes,
    associated_data: bytes | None = None,
    nonce: bytes | None = None,
) -> tuple[bytes, bytes]:
    """Encrypt plaintext with ChaCha20-Poly1305.

    Returns (nonce_12_bytes, ciphertext_with_tag).
    """
    valid_key = validate_key_256(key, "ChaCha20 key")
    valid_plaintext = validate_bytes(plaintext, "plaintext", allow_empty=False)
    valid_nonce = generate_nonce() if nonce is None else validate_nonce_96(nonce, "ChaCha20 nonce")
    aad = bytes(associated_data) if associated_data is not None else None

    cipher = ChaCha20Poly1305(valid_key)
    ciphertext = cipher.encrypt(valid_nonce, valid_plaintext, aad)
    return valid_nonce, ciphertext


def decrypt(
    ciphertext: bytes,
    key: bytes,
    nonce: bytes,
    associated_data: bytes | None = None,
) -> bytes:
    """Decrypt and verify ChaCha20-Poly1305 ciphertext.

    Raises AuthenticationFailedError if the Poly1305 tag or AAD check fails.
    """
    valid_key = validate_key_256(key, "ChaCha20 key")
    valid_nonce = validate_nonce_96(nonce, "ChaCha20 nonce")
    valid_ciphertext = validate_bytes(ciphertext, "ciphertext", allow_empty=False)
    if len(valid_ciphertext) < POLY1305_TAG_SIZE_BYTES:
        raise AuthenticationFailedError("Ciphertext is truncated or invalid.")
    aad = bytes(associated_data) if associated_data is not None else None

    cipher = ChaCha20Poly1305(valid_key)
    try:
        return cipher.decrypt(valid_nonce, valid_ciphertext, aad)
    except InvalidTag as exc:
        raise AuthenticationFailedError(
            "Domain B (ChaCha20-Poly1305) authentication failed."
        ) from exc
