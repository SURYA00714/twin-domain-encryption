"""Central Twin Domain Encryption orchestrator.

Sequential Encryption:
  Plaintext -> Domain A (AES-256-GCM) -> Intermediate Ciphertext -> Domain B (ChaCha20-Poly1305) -> .tdenc Container

Reverse-Order Decryption:
  .tdenc Container -> Domain B (ChaCha20-Poly1305) -> Intermediate Ciphertext -> Domain A (AES-256-GCM) -> Plaintext
"""

from dataclasses import dataclass
import uuid

from backend.crypto import aes_engine, chacha_engine
from backend.crypto.container_format import (
    CONTAINER_VERSION,
    build_aad,
    pack_container,
    serialize_metadata,
    unpack_container,
)
from backend.crypto.key_manager import TwinKeyPair
from backend.utils.validators import sanitize_original_filename, validate_bytes

STAGE_A_LABEL = b"STAGE_A"
STAGE_B_LABEL = b"STAGE_B"


@dataclass(frozen=True)
class TwinEncryptResult:
    file_id: str
    container_bytes: bytes
    original_filename: str
    original_extension: str
    original_size: int
    encrypted_size: int


@dataclass(frozen=True)
class TwinDecryptResult:
    file_id: str
    plaintext: bytes
    original_filename: str
    original_extension: str
    original_size: int
    content_type: str


def encrypt_data(
    plaintext: bytes,
    keys: TwinKeyPair,
    original_filename: str = "message.txt",
    content_type: str = "file",
) -> TwinEncryptResult:
    """Encrypt bytes sequentially with AES-256-GCM (Domain A) then ChaCha20-Poly1305 (Domain B)."""
    raw_plaintext = validate_bytes(plaintext, "plaintext", allow_empty=False)
    safe_name, safe_ext = sanitize_original_filename(original_filename)
    file_id = str(uuid.uuid4())
    file_id_bytes = uuid.UUID(file_id).bytes

    meta_bytes = serialize_metadata(
        original_filename=safe_name,
        original_size=len(raw_plaintext),
        original_extension=safe_ext,
        content_type=content_type,
    )

    # Domain A: AES-256-GCM
    aad_a = build_aad(
        CONTAINER_VERSION,
        file_id_bytes,
        aes_engine.ALGORITHM_CODE,
        chacha_engine.ALGORITHM_CODE,
        STAGE_A_LABEL,
        meta_bytes,
    )
    nonce_a, intermediate_ct = aes_engine.encrypt(
        raw_plaintext, keys.aes_key, associated_data=aad_a
    )

    # Domain B: ChaCha20-Poly1305 on Domain A's complete output
    aad_b = build_aad(
        CONTAINER_VERSION,
        file_id_bytes,
        aes_engine.ALGORITHM_CODE,
        chacha_engine.ALGORITHM_CODE,
        STAGE_B_LABEL,
        meta_bytes,
    )
    nonce_b, final_ct = chacha_engine.encrypt(
        intermediate_ct, keys.chacha_key, associated_data=aad_b
    )

    container_bytes = pack_container(
        file_id=file_id,
        nonce_a=nonce_a,
        nonce_b=nonce_b,
        metadata_bytes=meta_bytes,
        ciphertext=final_ct,
    )

    return TwinEncryptResult(
        file_id=file_id,
        container_bytes=container_bytes,
        original_filename=safe_name,
        original_extension=safe_ext,
        original_size=len(raw_plaintext),
        encrypted_size=len(container_bytes),
    )


def decrypt_container(container_bytes: bytes, keys: TwinKeyPair) -> TwinDecryptResult:
    """Verify container, decrypt Domain B (ChaCha20-Poly1305) then Domain A (AES-256-GCM)."""
    parsed = unpack_container(container_bytes)

    # Domain B decryption first (reverse order)
    aad_b = build_aad(
        parsed.version,
        parsed.file_id_bytes,
        parsed.alg_a_code,
        parsed.alg_b_code,
        STAGE_B_LABEL,
        parsed.metadata_bytes,
    )
    intermediate_ct = chacha_engine.decrypt(
        parsed.ciphertext,
        keys.chacha_key,
        parsed.nonce_b,
        associated_data=aad_b,
    )

    # Domain A decryption second
    aad_a = build_aad(
        parsed.version,
        parsed.file_id_bytes,
        parsed.alg_a_code,
        parsed.alg_b_code,
        STAGE_A_LABEL,
        parsed.metadata_bytes,
    )
    plaintext = aes_engine.decrypt(
        intermediate_ct,
        keys.aes_key,
        parsed.nonce_a,
        associated_data=aad_a,
    )

    safe_name, safe_ext = sanitize_original_filename(parsed.metadata.get("original_filename"))
    return TwinDecryptResult(
        file_id=parsed.file_id,
        plaintext=plaintext,
        original_filename=safe_name,
        original_extension=safe_ext,
        original_size=len(plaintext),
        content_type=str(parsed.metadata.get("content_type", "file")),
    )
