"""Application configuration loaded from environment variables."""

import os
import secrets
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IS_SERVERLESS = os.getenv("VERCEL") == "1"
INSTANCE_DIR = "/tmp/instance" if IS_SERVERLESS else os.path.join(BASE_DIR, "instance")


def _normalize_database_url(raw_url: str | None) -> str:
    """Normalize PostgreSQL URLs for SQLAlchemy 2.0 + psycopg3."""
    if not raw_url:
        return f"sqlite:///{os.path.join(INSTANCE_DIR, 'twin_domain.db')}"
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+psycopg://", 1)
    if raw_url.startswith("postgresql://"):
        return raw_url.replace("postgresql://", "postgresql+psycopg://", 1)
    return raw_url


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32)
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"

    MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))
    MAX_CONTENT_LENGTH = MAX_UPLOAD_MB * 1024 * 1024

    DEFAULT_STORAGE = (
        "/tmp/twin_domain_storage"
        if IS_SERVERLESS
        else os.path.join(BASE_DIR, "backend", "storage")
    )
    STORAGE_DIR = os.path.abspath(os.getenv("STORAGE_DIR", DEFAULT_STORAGE))
    ENCRYPTED_DIR = os.path.join(STORAGE_DIR, "encrypted")
    TEMP_DIR = os.path.join(STORAGE_DIR, "temporary")

    SQLALCHEMY_DATABASE_URI = _normalize_database_url(os.getenv("DATABASE_URL"))
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }

    CORS_ALLOWED_ORIGINS = [
        origin.strip().rstrip("/")
        for origin in os.getenv(
            "CORS_ALLOWED_ORIGINS",
            "http://127.0.0.1:5000,http://localhost:5000,https://twin-domain-encryption.vercel.app",
        ).split(",")
        if origin.strip()
    ]
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")


class TestingConfig(Config):
    TESTING = True
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
