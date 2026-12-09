"""Versioned binary encrypted container format (.tdenc) for Twin Domain Encryption.

Binary Layout (Version 1, Big-Endian):
  MAGIC (5 bytes)      : b"TDENC"
  VERSION (1 byte)     : 0x01
  FILE_ID (16 bytes)   : UUID4 raw bytes
  ALG_A (1 byte)       : 0x01 (AES-256-GCM)
  ALG_B (1 byte)       : 0x02 (ChaCha20-Poly1305)
  NONCE_A (12 bytes)   : Domain A 96-bit nonce
  NONCE_B (12 bytes)   : Domain B 96-bit nonce
  META_LEN (4 bytes)   : uint32 length of UTF-8 JSON metadata
  META_BYTES (N bytes) : UTF-8 JSON metadata
  CT_LEN (8 bytes)     : uint64 length of final ciphertext
  CIPHERTEXT (M bytes) : Domain B (ChaCha20-Poly1305) ciphertext + tag
"""

from dataclasses import dataclass
import json
import struct
import uuid

from backend.crypto import aes_engine, chacha_engine
from backend.utils.exceptions import ContainerFormatError

MAGIC = b"TDENC"
FORMAT_NAME = "TWIN_DOMAIN_ENCRYPTED"
CONTAINER_VERSION = 1

HEADER_STRUCT = struct.Struct(">5sB16sBB12s12sI")  # 52 bytes fixed header before metadata
CT_LEN_STRUCT = struct.Struct(">Q")  # 8 bytes uint64

MAX_META_BYTES = 16 * 1024  # 16 KB
MAX_CIPHERTEXT_BYTES = 25 * 1024 * 1024  # 25 MB (covers 20 MB payload + AEAD tags)

SUPPORTED_ALG_A = {aes_engine.ALGORITHM_CODE: aes_engine.ALGORITHM_ID}
SUPPORTED_ALG_B = {chacha_engine.ALGORITHM_CODE: chacha_engine.ALGORITHM_ID}


@dataclass(frozen=True)
class ParsedContainer:
    version: int
    file_id: str
    file_id_bytes: bytes
    alg_a_code: int
    alg_b_code: int
    nonce_a: bytes
    nonce_b: bytes
    metadata: dict
    metadata_bytes: bytes
    ciphertext: bytes


def serialize_metadata(
    original_filename: str,
    original_size: int,
    original_extension: str,
    content_type: str = "file",
) -> bytes:
    """Serialize container metadata into deterministic UTF-8 JSON bytes."""
    payload = {
        "original_filename": original_filename,
        "original_size": int(original_size),
        "original_extension": original_extension,
        "content_type": content_type,
    }
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    if len(raw) > MAX_META_BYTES:
        raise ContainerFormatError("Container metadata exceeds maximum allowed length.")
    return raw


def build_aad(
    version: int,
    file_id_bytes: bytes,
    alg_a_code: int,
    alg_b_code: int,
    stage: bytes,
    metadata_bytes: bytes,
) -> bytes:
    """Build deterministic Associated Authenticated Data (AAD) binding header & metadata."""
    return (
        MAGIC
        + struct.pack(">B16sBB", version, file_id_bytes, alg_a_code, alg_b_code)
        + stage
        + struct.pack(">I", len(metadata_bytes))
        + metadata_bytes
    )


def pack_container(
    file_id: str,
    nonce_a: bytes,
    nonce_b: bytes,
    metadata_bytes: bytes,
    ciphertext: bytes,
    alg_a_code: int = aes_engine.ALGORITHM_CODE,
    alg_b_code: int = chacha_engine.ALGORITHM_CODE,
) -> bytes:
    """Pack encrypted payload and header fields into a .tdenc binary container."""
    file_id_bytes = uuid.UUID(file_id).bytes
    if len(nonce_a) != 12 or len(nonce_b) != 12:
        raise ContainerFormatError("Invalid nonce length for container.")
    if len(metadata_bytes) > MAX_META_BYTES:
        raise ContainerFormatError("Metadata exceeds maximum length.")
    if not ciphertext or len(ciphertext) > MAX_CIPHERTEXT_BYTES:
        raise ContainerFormatError("Ciphertext length out of allowed bounds.")

    header = HEADER_STRUCT.pack(
        MAGIC,
        CONTAINER_VERSION,
        file_id_bytes,
        alg_a_code,
        alg_b_code,
        nonce_a,
        nonce_b,
        len(metadata_bytes),
    )
    ct_len = CT_LEN_STRUCT.pack(len(ciphertext))
    return header + metadata_bytes + ct_len + ciphertext


def unpack_container(raw_bytes: bytes) -> ParsedContainer:
    """Strictly parse and validate a .tdenc binary container without trusting metadata."""
    if not isinstance(raw_bytes, (bytes, bytearray)):
        raise ContainerFormatError("Container data must be bytes.")
    data = bytes(raw_bytes)

    min_size = HEADER_STRUCT.size + CT_LEN_STRUCT.size + 32  # header + ct_len + min 2 tags
    if len(data) < min_size:
        raise ContainerFormatError("Encrypted container is truncated or too small.")

    magic, version, file_id_bytes, alg_a_code, alg_b_code, nonce_a, nonce_b, meta_len = (
        HEADER_STRUCT.unpack_from(data, 0)
    )

    if magic != MAGIC:
        raise ContainerFormatError("Invalid container magic header.")
    if version != CONTAINER_VERSION:
        raise ContainerFormatError(f"Unsupported container version: {version}.")
    if alg_a_code not in SUPPORTED_ALG_A or alg_b_code not in SUPPORTED_ALG_B:
        raise ContainerFormatError("Unsupported algorithm identifier in container.")
    if meta_len == 0 or meta_len > MAX_META_BYTES:
        raise ContainerFormatError("Invalid metadata length in container.")

    offset = HEADER_STRUCT.size
    if offset + meta_len + CT_LEN_STRUCT.size > len(data):
        raise ContainerFormatError("Container truncated before ciphertext.")

    metadata_bytes = data[offset : offset + meta_len]
    offset += meta_len

    (ct_len,) = CT_LEN_STRUCT.unpack_from(data, offset)
    offset += CT_LEN_STRUCT.size

    if ct_len == 0 or ct_len > MAX_CIPHERTEXT_BYTES:
        raise ContainerFormatError("Invalid ciphertext length in container.")
    if offset + ct_len != len(data):
        raise ContainerFormatError("Container length mismatch or trailing bytes detected.")

    ciphertext = data[offset : offset + ct_len]

    try:
        metadata = json.loads(metadata_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ContainerFormatError("Corrupted metadata JSON in container.") from exc

    if not isinstance(metadata, dict) or "original_filename" not in metadata:
        raise ContainerFormatError("Missing required fields in container metadata.")

    return ParsedContainer(
        version=version,
        file_id=str(uuid.UUID(bytes=file_id_bytes)),
        file_id_bytes=file_id_bytes,
        alg_a_code=alg_a_code,
        alg_b_code=alg_b_code,
        nonce_a=nonce_a,
        nonce_b=nonce_b,
        metadata=metadata,
        metadata_bytes=metadata_bytes,
        ciphertext=ciphertext,
    )
