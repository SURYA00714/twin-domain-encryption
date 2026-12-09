"""Structured logging configuration with secret redaction."""

import logging
import re

_SENSITIVE_PATTERNS = [
    re.compile(r"(password|passphrase|secret|key_a|key_b|raw_key|token)\s*[:=]\s*\S+", re.IGNORECASE),
]


class SecretRedactingFilter(logging.Filter):
    """Redacts accidental secret-like key=value patterns from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            msg = record.msg
            for pattern in _SENSITIVE_PATTERNS:
                msg = pattern.sub(r"\1=[REDACTED]", msg)
            record.msg = msg
        return True


def configure_logging(level_name: str = "INFO") -> logging.Logger:
    """Configure application-wide logging without exposing secrets."""
    level = getattr(logging, level_name.upper(), logging.INFO)
    logger = logging.getLogger("twin_domain")
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        handler.setFormatter(formatter)
        handler.addFilter(SecretRedactingFilter())
        logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False
    return logger
