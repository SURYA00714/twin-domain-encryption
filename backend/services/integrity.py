"""Integrity verification and tamper-detection service."""

from backend.crypto.container_format import ParsedContainer, unpack_container
from backend.crypto.key_manager import TwinKeyPair
from backend.crypto.twin_engine import TwinDecryptResult, decrypt_container


def inspect_container(container_bytes: bytes) -> ParsedContainer:
    """Validate .tdenc container structure, version, algorithms, and length bounds."""
    return unpack_container(container_bytes)


def verify_and_decrypt(container_bytes: bytes, keys: TwinKeyPair) -> TwinDecryptResult:
    """Perform full authenticated decryption across Domain B and Domain A.

    Rejects any ciphertext modification, nonce modification, metadata tampering,
    truncation, or incorrect key without exposing partial plaintext.
    """
    return decrypt_container(container_bytes, keys)
