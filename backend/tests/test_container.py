"""Unit tests for .tdenc binary container format and tamper rejection."""

import pytest

from backend.crypto.container_format import HEADER_STRUCT, unpack_container
from backend.crypto.key_manager import generate_twin_keys
from backend.crypto.twin_engine import decrypt_container, encrypt_data
from backend.utils.exceptions import AuthenticationFailedError, ContainerFormatError


def test_container_rejects_tampering_and_truncation():
    keys = generate_twin_keys()
    enc = encrypt_data(b"Integrity test payload", keys, "report.pdf")
    raw = bytearray(enc.container_bytes)

    # 1. Invalid magic
    bad_magic = bytearray(raw)
    bad_magic[0:5] = b"BAD!!"
    with pytest.raises(ContainerFormatError):
        unpack_container(bytes(bad_magic))

    # 2. Invalid version
    bad_ver = bytearray(raw)
    bad_ver[5] = 99
    with pytest.raises(ContainerFormatError):
        unpack_container(bytes(bad_ver))

    # 3. Invalid algorithm ID
    bad_alg = bytearray(raw)
    bad_alg[22] = 0x7F
    with pytest.raises(ContainerFormatError):
        unpack_container(bytes(bad_alg))

    # 4. Modified nonce (Domain A & Domain B)
    bad_nonce_a = bytearray(raw)
    bad_nonce_a[24] ^= 0x01
    with pytest.raises(AuthenticationFailedError):
        decrypt_container(bytes(bad_nonce_a), keys)

    bad_nonce_b = bytearray(raw)
    bad_nonce_b[36] ^= 0x01
    with pytest.raises(AuthenticationFailedError):
        decrypt_container(bytes(bad_nonce_b), keys)

    # 5. Modified metadata byte (AAD must catch it)
    bad_meta = bytearray(raw)
    bad_meta[HEADER_STRUCT.size + 2] ^= 0x01
    with pytest.raises((AuthenticationFailedError, ContainerFormatError)):
        decrypt_container(bytes(bad_meta), keys)

    # 6. Modified ciphertext
    bad_ct = bytearray(raw)
    bad_ct[-5] ^= 0xFF
    with pytest.raises(AuthenticationFailedError):
        decrypt_container(bytes(bad_ct), keys)

    # 7. Truncated container
    with pytest.raises(ContainerFormatError):
        unpack_container(bytes(raw[:-10]))

    # 8. Trailing garbage
    with pytest.raises(ContainerFormatError):
        unpack_container(bytes(raw) + b"\x00")
