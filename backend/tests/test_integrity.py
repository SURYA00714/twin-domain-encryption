"""Integrity and tamper-detection service tests."""

import pytest

from backend.crypto.key_manager import generate_twin_keys
from backend.crypto.twin_engine import encrypt_data
from backend.services.integrity import inspect_container, verify_and_decrypt
from backend.utils.exceptions import AuthenticationFailedError, ContainerFormatError


def test_integrity_service_valid_and_tampered():
    keys = generate_twin_keys()
    enc = encrypt_data(b"Integrity check bytes", keys, "data.bin")

    parsed = inspect_container(enc.container_bytes)
    assert parsed.file_id == enc.file_id
    assert parsed.metadata["original_filename"] == "data.bin"

    dec = verify_and_decrypt(enc.container_bytes, keys)
    assert dec.plaintext == b"Integrity check bytes"

    # Flip bit in ciphertext
    tampered = bytearray(enc.container_bytes)
    tampered[-10] ^= 0x80
    with pytest.raises(AuthenticationFailedError):
        verify_and_decrypt(bytes(tampered), keys)

    # Corrupt header
    with pytest.raises(ContainerFormatError):
        inspect_container(b"NOT_A_VALID_CONTAINER" * 5)
