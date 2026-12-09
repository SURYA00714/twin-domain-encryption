"""Key management module for generating, exporting, and importing Twin Domain keys (.tdkey)."""

import base64
from dataclasses import dataclass
import json
import os
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from backend.crypto import aes_engine, chacha_engine
from backend.utils.exceptions import KeyPackageError, KeyValidationError, ValidationError
from backend.utils.validators import KEY_SIZE_BYTES, NONCE_SIZE_BYTES, validate_key_256

KEY_PACKAGE_FORMAT = "TWIN_DOMAIN_KEY"
KEY_PACKAGE_VERSION = 1
SCRYPT_N = 2**15  # 32768
SCRYPT_R = 8
SCRYPT_P = 1
SALT_SIZE_BYTES = 16
MAX_KEY_PACKAGE_BYTES = 64 * 1024
MIN_PASSWORD_LENGTH = 8


@dataclass(frozen=True)
class TwinKeyPair:
    """Two independent 256-bit keys for Domain A (AES) and Domain B (ChaCha20)."""

    aes_key: bytes
    chacha_key: bytes

    def __post_init__(self) -> None:
        validate_key_256(self.aes_key, "AES key")
        validate_key_256(self.chacha_key, "ChaCha20 key")
        if self.aes_key == self.chacha_key:
            raise KeyValidationError("Domain A and Domain B keys must be independent.")

    def to_b64_dict(self) -> dict[str, str]:
        return {
            "aes_key_b64": base64.b64encode(self.aes_key).decode("ascii"),
            "chacha_key_b64": base64.b64encode(self.chacha_key).decode("ascii"),
        }

    @classmethod
    def from_b64_pair(cls, aes_key_b64: str, chacha_key_b64: str) -> "TwinKeyPair":
        try:
            aes_raw = base64.b64decode(aes_key_b64, validate=True)
            chacha_raw = base64.b64decode(chacha_key_b64, validate=True)
        except Exception as exc:
            raise KeyValidationError("Keys must be valid base64 strings.") from exc
        return cls(aes_key=aes_raw, chacha_key=chacha_raw)


def generate_twin_keys() -> TwinKeyPair:
    """Generate two independent 256-bit cryptographic keys."""
    aes_key = aes_engine.generate_key()
    chacha_key = chacha_engine.generate_key()
    while chacha_key == aes_key:
        chacha_key = chacha_engine.generate_key()
    return TwinKeyPair(aes_key=aes_key, chacha_key=chacha_key)


def _derive_wrapping_key(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(
            f"Key-package password must be at least {MIN_PASSWORD_LENGTH} characters."
        )
    kdf = Scrypt(salt=salt, length=KEY_SIZE_BYTES, n=n, r=r, p=p)
    return kdf.derive(password.encode("utf-8"))


def _build_key_package_aad(kdf_params: dict, salt_b64: str) -> bytes:
    header = {
        "format": KEY_PACKAGE_FORMAT,
        "version": KEY_PACKAGE_VERSION,
        "kdf": "scrypt",
        "kdf_params": kdf_params,
        "salt": salt_b64,
        "cipher": "AES-256-GCM",
    }
    return json.dumps(header, separators=(",", ":"), sort_keys=True).encode("utf-8")


def export_key_package(keys: TwinKeyPair, password: str) -> bytes:
    """Encrypt and export a TwinKeyPair into a password-protected .tdkey JSON package."""
    validate_key_256(keys.aes_key, "AES key")
    validate_key_256(keys.chacha_key, "ChaCha20 key")

    salt = os.urandom(SALT_SIZE_BYTES)
    nonce = os.urandom(NONCE_SIZE_BYTES)
    kdf_params = {"n": SCRYPT_N, "r": SCRYPT_R, "p": SCRYPT_P, "length": KEY_SIZE_BYTES}

    wrapping_key = _derive_wrapping_key(password, salt, SCRYPT_N, SCRYPT_R, SCRYPT_P)
    salt_b64 = base64.b64encode(salt).decode("ascii")
    aad = _build_key_package_aad(kdf_params, salt_b64)

    plaintext_keys = keys.aes_key + keys.chacha_key  # 64 bytes
    encrypted_keys = AESGCM(wrapping_key).encrypt(nonce, plaintext_keys, aad)

    package = {
        "format": KEY_PACKAGE_FORMAT,
        "version": KEY_PACKAGE_VERSION,
        "kdf": "scrypt",
        "kdf_params": kdf_params,
        "salt": salt_b64,
        "cipher": "AES-256-GCM",
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "encrypted_keys": base64.b64encode(encrypted_keys).decode("ascii"),
    }
    return json.dumps(package, indent=2).encode("utf-8")


def import_key_package(package_bytes: bytes, password: str) -> TwinKeyPair:
    """Validate and decrypt a password-protected .tdkey package."""
    if not isinstance(package_bytes, (bytes, bytearray)) or len(package_bytes) > MAX_KEY_PACKAGE_BYTES:
        raise KeyPackageError("Invalid or oversized key package.")
    if not isinstance(password, str) or not password:
        raise KeyPackageError("Password is required to unlock the key package.")

    try:
        package = json.loads(bytes(package_bytes).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise KeyPackageError("Corrupted key package JSON.") from exc

    if not isinstance(package, dict):
        raise KeyPackageError("Invalid key package structure.")
    if package.get("format") != KEY_PACKAGE_FORMAT or package.get("version") != KEY_PACKAGE_VERSION:
        raise KeyPackageError("Unsupported key package format or version.")
    if package.get("kdf") != "scrypt" or package.get("cipher") != "AES-256-GCM":
        raise KeyPackageError("Unsupported KDF or cipher in key package.")

    kdf_params = package.get("kdf_params")
    if not isinstance(kdf_params, dict):
        raise KeyPackageError("Missing KDF parameters.")

    n = kdf_params.get("n")
    r = kdf_params.get("r")
    p = kdf_params.get("p")
    length = kdf_params.get("length")
    if (
        not isinstance(n, int)
        or not isinstance(r, int)
        or not isinstance(p, int)
        or length != KEY_SIZE_BYTES
        or n < 1024
        or n > 2**18
        or (n & (n - 1)) != 0
        or r < 1
        or r > 16
        or p < 1
        or p > 8
    ):
        raise KeyPackageError("Invalid or unsafe scrypt parameters in key package.")

    try:
        salt_b64 = package["salt"]
        salt = base64.b64decode(salt_b64, validate=True)
        nonce = base64.b64decode(package["nonce"], validate=True)
        encrypted_keys = base64.b64decode(package["encrypted_keys"], validate=True)
    except Exception as exc:
        raise KeyPackageError("Malformed base64 fields in key package.") from exc

    if len(salt) != SALT_SIZE_BYTES or len(nonce) != NONCE_SIZE_BYTES or len(encrypted_keys) != 80:
        raise KeyPackageError("Invalid salt, nonce, or encrypted key length.")

    if len(password) < MIN_PASSWORD_LENGTH:
        raise KeyPackageError("Incorrect key-package password.")

    wrapping_key = _derive_wrapping_key(password, salt, n, r, p)
    aad = _build_key_package_aad(kdf_params, salt_b64)

    try:
        decrypted = AESGCM(wrapping_key).decrypt(nonce, encrypted_keys, aad)
    except InvalidTag as exc:
        raise KeyPackageError("Invalid key package or incorrect password.") from exc

    if len(decrypted) != KEY_SIZE_BYTES * 2:
        raise KeyPackageError("Decrypted key material has invalid length.")

    return TwinKeyPair(
        aes_key=decrypted[:KEY_SIZE_BYTES],
        chacha_key=decrypted[KEY_SIZE_BYTES:],
    )
