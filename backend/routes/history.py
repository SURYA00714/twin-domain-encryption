"""Operation history API endpoint (/api/history)."""

from flask import Blueprint, request
from backend.models import OperationRecord
from backend.routes.helpers import success_response

history_bp = Blueprint("history", __name__, url_prefix="/api")


@history_bp.get("/history")
def get_history():
    limit = min(max(request.args.get("limit", default=50, type=int), 1), 200)
    records = (
        OperationRecord.query.order_by(OperationRecord.timestamp.desc())
        .limit(limit)
        .all()
    )
    return success_response({"history": [r.to_dict() for r in records], "count": len(records)})
