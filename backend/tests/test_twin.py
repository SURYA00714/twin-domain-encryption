"""Unit tests for Twin Domain Encryption orchestrator."""

import io
import zipfile
import pytest

from backend.crypto.key_manager import TwinKeyPair, generate_twin_keys
from backend.crypto.twin_engine import decrypt_container, encrypt_data
from backend.utils.exceptions import AuthenticationFailedError, KeyValidationError


def test_twin_text_and_binary_roundtrip():
    keys = generate_twin_keys()
    text = "Confidential Twin Domain Message — 🔒".encode("utf-8")
    enc = encrypt_data(text, keys, original_filename="secret.txt", content_type="text")
    dec = decrypt_container(enc.container_bytes, keys)
    assert dec.plaintext == text
    assert dec.original_filename == "secret.txt"
    assert dec.content_type == "text"

    # Binary ZIP roundtrip
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("hello.txt", "binary zip content")
    zip_bytes = buf.getvalue()

    enc_zip = encrypt_data(zip_bytes, keys, original_filename="archive.zip")
    dec_zip = decrypt_container(enc_zip.container_bytes, keys)
    assert dec_zip.plaintext == zip_bytes
    assert dec_zip.original_extension == ".zip"


def test_twin_rejects_wrong_aes_or_chacha_key():
    keys = generate_twin_keys()
    other = generate_twin_keys()
    enc = encrypt_data(b"sensitive payload", keys, "doc.pdf")

    with pytest.raises(AuthenticationFailedError):
        decrypt_container(
            enc.container_bytes,
            TwinKeyPair(aes_key=other.aes_key, chacha_key=keys.chacha_key),
        )

    with pytest.raises(AuthenticationFailedError):
        decrypt_container(
            enc.container_bytes,
            TwinKeyPair(aes_key=keys.aes_key, chacha_key=other.chacha_key),
        )


def test_twin_rejects_identical_keys():
    k = generate_twin_keys().aes_key
    with pytest.raises(KeyValidationError):
        TwinKeyPair(aes_key=k, chacha_key=k)
