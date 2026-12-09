"""SQLAlchemy database models.

IMPORTANT: Never store raw encryption keys, key-package passwords,
or plaintext data in the database.
"""

from datetime import datetime, timezone
from backend.extensions import db


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class FileRecord(db.Model):
    __tablename__ = "files"

    id = db.Column(db.String(36), primary_key=True)
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False, unique=True)
    file_extension = db.Column(db.String(32), nullable=False, default="")
    original_size = db.Column(db.Integer, nullable=False)
    encrypted_size = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)
    storage_status = db.Column(db.String(32), nullable=False, default="STORED")

    operations = db.relationship(
        "OperationRecord",
        back_populates="file",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "original_filename": self.original_filename,
            "stored_filename": self.stored_filename,
            "file_extension": self.file_extension,
            "original_size": self.original_size,
            "encrypted_size": self.encrypted_size,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "storage_status": self.storage_status,
        }


class OperationRecord(db.Model):
    __tablename__ = "operations"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    file_id = db.Column(
        db.String(36),
        db.ForeignKey("files.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    operation_type = db.Column(db.String(32), nullable=False, index=True)
    algorithm_configuration = db.Column(
        db.String(128), nullable=False, default="AES-256-GCM + ChaCha20-Poly1305"
    )
    processing_duration = db.Column(db.Float, nullable=False)
    operation_status = db.Column(db.String(32), nullable=False)
    timestamp = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow, index=True)

    file = db.relationship("FileRecord", back_populates="operations")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "file_id": self.file_id,
            "operation_type": self.operation_type,
            "algorithm_configuration": self.algorithm_configuration,
            "processing_duration": round(self.processing_duration, 6),
            "operation_status": self.operation_status,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
        }


class BenchmarkRecord(db.Model):
    __tablename__ = "benchmarks"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    algorithm_mode = db.Column(db.String(64), nullable=False, index=True)
    file_size = db.Column(db.Integer, nullable=False)
    encryption_time = db.Column(db.Float, nullable=False)
    decryption_time = db.Column(db.Float, nullable=False)
    throughput = db.Column(db.Float, nullable=False)
    memory_usage = db.Column(db.Float, nullable=False)
    test_timestamp = db.Column(db.DateTime(timezone=True), nullable=False, default=_utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "algorithm_mode": self.algorithm_mode,
            "file_size": self.file_size,
            "encryption_time": round(self.encryption_time, 6),
            "decryption_time": round(self.decryption_time, 6),
            "throughput": round(self.throughput, 4),
            "memory_usage": round(self.memory_usage, 4),
            "test_timestamp": self.test_timestamp.isoformat() if self.test_timestamp else None,
        }
