"""File service, storage security, path traversal, and temp-cleanup tests."""

import os
import pytest

from backend.crypto.key_manager import generate_twin_keys
from backend.services.file_service import FileService
from backend.services.storage_service import StorageService
from backend.utils.exceptions import PayloadTooLargeError, ValidationError
from backend.utils.validators import sanitize_original_filename


def test_file_service_storage_and_traversal_defense(tmp_path):
    enc_dir = tmp_path / "encrypted"
    tmp_dir = tmp_path / "temporary"
    storage = StorageService(str(enc_dir), str(tmp_dir))
    service = FileService(storage, max_upload_bytes=1024 * 1024)
    keys = generate_twin_keys()

    # Path traversal filename must be sanitized and stored by UUID only
    payload = b"%PDF-1.4\nFake PDF binary stream \x00\x01\x02"
    res, stored_name = service.encrypt_and_store_file(
        payload, "../../../../etc/passwd.pdf", keys
    )
    assert stored_name == f"{res.file_id}.tdenc"
    assert os.path.isfile(enc_dir / stored_name)

    dec = service.decrypt_stored_file(stored_name, keys)
    assert dec.plaintext == payload
    assert dec.original_filename == "passwd.pdf"

    # Direct storage path traversal must be rejected
    with pytest.raises(ValidationError):
        storage.read_encrypted("../secret.tdenc")

    # Oversized upload must be rejected
    with pytest.raises(PayloadTooLargeError):
        service.encrypt_and_store_file(b"A" * (1024 * 1024 + 1), "big.bin", keys)


def test_temp_file_cleanup_on_error(tmp_path):
    enc_dir = tmp_path / "encrypted"
    tmp_dir = tmp_path / "temporary"
    storage = StorageService(str(enc_dir), str(tmp_dir))

    with pytest.raises(RuntimeError):
        with storage.temp_file_path() as p:
            assert os.path.exists(p)
            raise RuntimeError("Simulated crash")

    assert list(tmp_dir.iterdir()) == []


def test_sanitize_malicious_filenames():
    name, ext = sanitize_original_filename("../../evil\\..\\payload.exe")
    assert "/" not in name and "\\" not in name and ".." not in name
    assert ext == ".exe"

    fallback, fext = sanitize_original_filename("...")
    assert fallback == "untitled.bin"
    assert fext == ".bin"
