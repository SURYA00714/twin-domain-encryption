"""Local encrypted file storage and secure temporary-file management."""

from contextlib import contextmanager
import os
import tempfile
from typing import Iterator

from backend.utils.exceptions import FileNotFoundError_, StorageError, ValidationError


class StorageService:
    """Manages UUID-based encrypted storage and restricted-permission temp files."""

    def __init__(self, encrypted_dir: str, temp_dir: str) -> None:
        self.encrypted_dir = os.path.abspath(encrypted_dir)
        self.temp_dir = os.path.abspath(temp_dir)
        self.ensure_directories()

    def ensure_directories(self) -> None:
        for directory in (self.encrypted_dir, self.temp_dir):
            os.makedirs(directory, mode=0o700, exist_ok=True)
            try:
                os.chmod(directory, 0o700)
            except OSError:
                pass

    def _resolve_safe_path(self, base_dir: str, filename: str) -> str:
        if not filename or "/" in filename or "\\" in filename or ".." in filename:
            raise ValidationError("Invalid storage filename.")
        candidate = os.path.realpath(os.path.join(base_dir, filename))
        base_real = os.path.realpath(base_dir)
        if not candidate.startswith(base_real + os.sep):
            raise ValidationError("Path traversal attempt detected.")
        return candidate

    def save_encrypted(self, stored_filename: str, data: bytes) -> str:
        """Atomically write encrypted container bytes to protected local storage."""
        target = self._resolve_safe_path(self.encrypted_dir, stored_filename)
        try:
            with self.temp_file_path(suffix=".tmp") as tmp_path:
                with open(tmp_path, "wb") as f:
                    f.write(data)
                os.replace(tmp_path, target)
            os.chmod(target, 0o600)
            return target
        except OSError as exc:
            raise StorageError("Failed to write encrypted file to storage.") from exc

    def read_encrypted(self, stored_filename: str) -> bytes:
        """Read encrypted container bytes from storage."""
        target = self._resolve_safe_path(self.encrypted_dir, stored_filename)
        if not os.path.isfile(target):
            raise FileNotFoundError_("Encrypted file not found in storage.")
        try:
            with open(target, "rb") as f:
                return f.read()
        except OSError as exc:
            raise StorageError("Failed to read encrypted file from storage.") from exc

    def delete_encrypted(self, stored_filename: str) -> bool:
        """Delete an encrypted file from storage if it exists."""
        target = self._resolve_safe_path(self.encrypted_dir, stored_filename)
        if not os.path.isfile(target):
            return False
        try:
            os.remove(target)
            return True
        except OSError as exc:
            raise StorageError("Failed to delete encrypted file from storage.") from exc

    @contextmanager
    def temp_file_path(self, suffix: str = ".tmp") -> Iterator[str]:
        """Create a 0600 temporary file and guarantee cleanup even on errors."""
        self.ensure_directories()
        fd, path = tempfile.mkstemp(suffix=suffix, dir=self.temp_dir)
        os.close(fd)
        try:
            os.chmod(path, 0o600)
            yield path
        finally:
            if os.path.exists(path):
                try:
                    os.remove(path)
                except OSError:
                    pass
