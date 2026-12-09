"""Analytics, benchmarking, and health API endpoints (/api/analytics, /api/health)."""

from flask import Blueprint, current_app, request
from sqlalchemy import text

from backend.extensions import db
from backend.models import BenchmarkRecord
from backend.routes.helpers import get_storage_service, success_response
from backend.services.benchmark import run_benchmark_suite
from backend.utils.exceptions import ValidationError

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api")


@analytics_bp.get("/health")
def health_check():
    db.session.execute(text("SELECT 1"))
    storage = get_storage_service()
    storage.ensure_directories()
    return success_response(
        {
            "service": "twin-domain-encryption",
            "database": "connected",
            "max_upload_mb": current_app.config["MAX_UPLOAD_MB"],
            "algorithms": ["AES-256-GCM", "ChaCha20-Poly1305"],
        }
    )


@analytics_bp.get("/analytics")
def get_analytics():
    records = BenchmarkRecord.query.order_by(BenchmarkRecord.test_timestamp.desc()).limit(100).all()
    return success_response(
        {
            "benchmarks": [r.to_dict() for r in records],
            "count": len(records),
        }
    )


@analytics_bp.post("/analytics/benchmark")
def trigger_benchmark():
    data = request.get_json(silent=True) or {}
    sizes = data.get("sizes")
    if sizes is not None:
        if not isinstance(sizes, list) or not all(
            isinstance(s, int) and 1024 <= s <= 20 * 1024 * 1024 for s in sizes
        ):
            raise ValidationError("sizes must be a list of integers between 1024 and 20971520.")

    entries = run_benchmark_suite(sizes=sizes)
    saved = []
    for entry in entries:
        rec = BenchmarkRecord(
            algorithm_mode=entry.algorithm_mode,
            file_size=entry.file_size,
            encryption_time=entry.encryption_time,
            decryption_time=entry.decryption_time,
            throughput=entry.throughput_mb_s,
            memory_usage=entry.memory_usage_mb,
        )
        db.session.add(rec)
        saved.append(rec)
    db.session.commit()

    return success_response(
        {"benchmarks": [r.to_dict() for r in saved], "count": len(saved)}, 201
    )
