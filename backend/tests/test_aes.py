"""Unit tests for Domain A: AES-256-GCM engine."""

import pytest
from backend.crypto import aes_engine
from backend.utils.exceptions import (
    AuthenticationFailedError,
    KeyValidationError,
    ValidationError,
)


def test_aes_roundtrip_text_and_binary():
    key = aes_engine.generate_key()
    assert len(key) == 32
    payload = b"\x00\xff\x10Twin-Domain-AES-Payload\x99" * 100
    aad = b"version=1|stage=A"

    nonce, ciphertext = aes_engine.encrypt(payload, key, associated_data=aad)
    assert len(nonce) == 12
    assert ciphertext != payload

    recovered = aes_engine.decrypt(ciphertext, key, nonce, associated_data=aad)
    assert recovered == payload


def test_aes_wrong_key_rejected():
    key1 = aes_engine.generate_key()
    key2 = aes_engine.generate_key()
    nonce, ct = aes_engine.encrypt(b"secret message", key1)

    with pytest.raises(AuthenticationFailedError):
        aes_engine.decrypt(ct, key2, nonce)


def test_aes_tampered_ciphertext_and_aad_rejected():
    key = aes_engine.generate_key()
    aad = b"meta"
    nonce, ct = aes_engine.encrypt(b"sensitive data", key, associated_data=aad)

    tampered = bytearray(ct)
    tampered[0] ^= 0xFF
    with pytest.raises(AuthenticationFailedError):
        aes_engine.decrypt(bytes(tampered), key, nonce, associated_data=aad)

    with pytest.raises(AuthenticationFailedError):
        aes_engine.decrypt(ct, key, nonce, associated_data=b"tampered-meta")


def test_aes_invalid_inputs():
    with pytest.raises(KeyValidationError):
        aes_engine.encrypt(b"data", b"short-key")
    with pytest.raises(ValidationError):
        aes_engine.encrypt(b"", aes_engine.generate_key())
    with pytest.raises(ValidationError):
        aes_engine.decrypt(b"0" * 20, aes_engine.generate_key(), b"bad-nonce")


def test_aes_nonce_uniqueness():
    key = aes_engine.generate_key()
    nonces = {aes_engine.encrypt(b"same", key)[0] for _ in range(200)}
    assert len(nonces) == 200
