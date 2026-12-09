"""File and message encryption/decryption service."""

from backend.crypto.key_manager import TwinKeyPair
from backend.crypto.twin_engine import (
    TwinDecryptResult,
    TwinEncryptResult,
    decrypt_container,
    encrypt_data,
)
from backend.services.storage_service import StorageService
from backend.utils.validators import MAX_TEXT_LENGTH, validate_file_size


class FileService:
    """Coordinates validation, Twin Domain encryption/decryption, and local storage."""

    def __init__(self, storage: StorageService, max_upload_bytes: int) -> None:
        self.storage = storage
        self.max_upload_bytes = max_upload_bytes

    def encrypt_and_store_file(
        self, raw_bytes: bytes, original_filename: str, keys: TwinKeyPair
    ) -> tuple[TwinEncryptResult, str]:
        """Validate, encrypt, and store a binary/text file as <uuid>.tdenc."""
        validate_file_size(len(raw_bytes), self.max_upload_bytes)
        result = encrypt_data(
            plaintext=raw_bytes,
            keys=keys,
            original_filename=original_filename,
            content_type="file",
        )
        stored_filename = f"{result.file_id}.tdenc"
        self.storage.save_encrypted(stored_filename, result.container_bytes)
        return result, stored_filename

    def encrypt_text(self, text: str, keys: TwinKeyPair) -> TwinEncryptResult:
        """Encrypt UTF-8 text message into a .tdenc container."""
        encoded = text.encode("utf-8")
        validate_file_size(len(encoded), MAX_TEXT_LENGTH)
        return encrypt_data(
            plaintext=encoded,
            keys=keys,
            original_filename="message.txt",
            content_type="text",
        )

    def decrypt_bytes(self, container_bytes: bytes, keys: TwinKeyPair) -> TwinDecryptResult:
        """Decrypt an uploaded .tdenc container."""
        validate_file_size(len(container_bytes), self.max_upload_bytes + 1024 * 1024)
        return decrypt_container(container_bytes, keys)

    def decrypt_stored_file(self, stored_filename: str, keys: TwinKeyPair) -> TwinDecryptResult:
        """Read stored .tdenc container and decrypt it."""
        container_bytes = self.storage.read_encrypted(stored_filename)
        return decrypt_container(container_bytes, keys)
