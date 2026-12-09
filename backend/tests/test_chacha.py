"""Unit tests for Domain B: ChaCha20-Poly1305 engine."""

import pytest
from backend.crypto import chacha_engine
from backend.utils.exceptions import (
    AuthenticationFailedError,
    KeyValidationError,
    ValidationError,
)


def test_chacha_roundtrip_text_and_binary():
    key = chacha_engine.generate_key()
    assert len(key) == 32
    payload = b"\x89PNG\r\n\x1a\nBinaryPayload" * 50
    aad = b"version=1|stage=B"

    nonce, ciphertext = chacha_engine.encrypt(payload, key, associated_data=aad)
    assert len(nonce) == 12
    assert ciphertext != payload

    recovered = chacha_engine.decrypt(ciphertext, key, nonce, associated_data=aad)
    assert recovered == payload


def test_chacha_wrong_key_rejected():
    key1 = chacha_engine.generate_key()
    key2 = chacha_engine.generate_key()
    nonce, ct = chacha_engine.encrypt(b"secret message", key1)

    with pytest.raises(AuthenticationFailedError):
        chacha_engine.decrypt(ct, key2, nonce)


def test_chacha_tampered_ciphertext_and_aad_rejected():
    key = chacha_engine.generate_key()
    aad = b"meta-b"
    nonce, ct = chacha_engine.encrypt(b"sensitive data", key, associated_data=aad)

    tampered = bytearray(ct)
    tampered[-1] ^= 0x01
    with pytest.raises(AuthenticationFailedError):
        chacha_engine.decrypt(bytes(tampered), key, nonce, associated_data=aad)

    with pytest.raises(AuthenticationFailedError):
        chacha_engine.decrypt(ct, key, nonce, associated_data=b"wrong-aad")


def test_chacha_invalid_inputs():
    with pytest.raises(KeyValidationError):
        chacha_engine.encrypt(b"data", b"16-bytes-is-bad!")
    with pytest.raises(ValidationError):
        chacha_engine.encrypt(b"", chacha_engine.generate_key())
    with pytest.raises(ValidationError):
        chacha_engine.decrypt(b"0" * 20, chacha_engine.generate_key(), b"bad")


def test_chacha_nonce_uniqueness():
    key = chacha_engine.generate_key()
    nonces = {chacha_engine.encrypt(b"same", key)[0] for _ in range(200)}
    assert len(nonces) == 200
