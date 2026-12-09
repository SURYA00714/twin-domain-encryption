"""Unit tests for key_manager (.tdkey export/import)."""

import json
import pytest

from backend.crypto.key_manager import (
    export_key_package,
    generate_twin_keys,
    import_key_package,
)
from backend.utils.exceptions import KeyPackageError, ValidationError


def test_key_package_export_import_roundtrip():
    keys = generate_twin_keys()
    pkg = export_key_package(keys, "StrongPassphrase!123")
    restored = import_key_package(pkg, "StrongPassphrase!123")
    assert restored.aes_key == keys.aes_key
    assert restored.chacha_key == keys.chacha_key


def test_key_package_wrong_password_and_corruption():
    keys = generate_twin_keys()
    pkg = export_key_package(keys, "CorrectPassword!99")

    with pytest.raises(KeyPackageError):
        import_key_package(pkg, "WrongPassword!99")

    # Corrupted JSON
    with pytest.raises(KeyPackageError):
        import_key_package(b"{not-valid-json", "CorrectPassword!99")

    # Tampered scrypt parameter (AAD check should catch it)
    data = json.loads(pkg.decode("utf-8"))
    data["kdf_params"]["r"] = 4
    with pytest.raises(KeyPackageError):
        import_key_package(json.dumps(data).encode("utf-8"), "CorrectPassword!99")


def test_short_password_rejected():
    keys = generate_twin_keys()
    with pytest.raises(ValidationError):
        export_key_package(keys, "short")
