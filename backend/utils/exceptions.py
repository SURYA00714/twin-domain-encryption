"""Centralized exception hierarchy for Twin Domain Encryption.

Separates safe, user-facing error messages from internal diagnostic details
so cryptographic or system internals are never leaked to untrusted clients.
"""


class TwinDomainError(Exception):
    """Base exception for all application errors."""

    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"
    public_message: str = "An unexpected internal error occurred."

    def __init__(self, public_message: str | None = None, detail: str | None = None) -> None:
        self.public_message = public_message or self.__class__.public_message
        self.detail = detail or self.public_message
        super().__init__(self.detail)


class ValidationError(TwinDomainError):
    status_code = 400
    error_code = "VALIDATION_ERROR"
    public_message = "Invalid input provided."


class KeyValidationError(ValidationError):
    status_code = 400
    error_code = "INVALID_KEY"
    public_message = "Invalid cryptographic key material."


class KeyPackageError(TwinDomainError):
    status_code = 400
    error_code = "INVALID_KEY_PACKAGE"
    public_message = "Invalid or corrupted key package, or incorrect password."


class AuthenticationFailedError(TwinDomainError):
    status_code = 409
    error_code = "AUTHENTICATION_FAILED"
    public_message = "Decryption failed: integrity or authenticity verification failed."


class ContainerFormatError(TwinDomainError):
    status_code = 400
    error_code = "INVALID_CONTAINER"
    public_message = "Malformed or unsupported encrypted container."


class FileNotFoundError_(TwinDomainError):
    status_code = 404
    error_code = "FILE_NOT_FOUND"
    public_message = "Requested file was not found."


class PayloadTooLargeError(TwinDomainError):
    status_code = 413
    error_code = "PAYLOAD_TOO_LARGE"
    public_message = "Uploaded file exceeds the maximum allowed size."


class StorageError(TwinDomainError):
    status_code = 500
    error_code = "STORAGE_ERROR"
    public_message = "A storage operation failed."


class DatabaseError(TwinDomainError):
    status_code = 500
    error_code = "DATABASE_ERROR"
    public_message = "A database operation failed."
