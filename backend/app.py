"""Flask application factory and entrypoint for Twin Domain Encryption."""

import os
from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException

from backend.config import Config, INSTANCE_DIR
from backend.extensions import db
from backend.routes.analytics import analytics_bp
from backend.routes.decryption import decryption_bp
from backend.routes.encryption import encryption_bp
from backend.routes.files import files_bp
from backend.routes.history import history_bp
from backend.routes.keys import keys_bp
from backend.routes.ui import ui_bp
from backend.utils.exceptions import TwinDomainError
from backend.utils.logging_config import configure_logging


def create_app(config_object=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_object)

    logger = configure_logging(app.config.get("LOG_LEVEL", "INFO"))

    os.makedirs(INSTANCE_DIR, mode=0o700, exist_ok=True)
    os.makedirs(app.config["ENCRYPTED_DIR"], mode=0o700, exist_ok=True)
    os.makedirs(app.config["TEMP_DIR"], mode=0o700, exist_ok=True)

    db.init_app(app)
    with app.app_context():
        db.create_all()

    for bp in (ui_bp, keys_bp, encryption_bp, decryption_bp, files_bp, history_bp, analytics_bp):
        app.register_blueprint(bp)

    @app.before_request
    def handle_cors_preflight():
        if request.method == "OPTIONS" and request.path.startswith("/api/"):
            return ("", 204)

    @app.after_request
    def apply_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        response.headers["Cache-Control"] = "no-store"

        origin = (request.headers.get("Origin") or "").rstrip("/")
        allowed = app.config.get("CORS_ALLOWED_ORIGINS", [])
        is_vercel_app = origin.startswith("https://twin-domain-encryption") and origin.endswith(".vercel.app")
        if origin and (origin in allowed or is_vercel_app):
            response.headers["Access-Control-Allow-Origin"] = origin
            response.headers["Vary"] = "Origin"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
            response.headers["Access-Control-Allow-Headers"] = "Content-Type"
            response.headers["Access-Control-Expose-Headers"] = "Content-Disposition"
        return response

    @app.errorhandler(TwinDomainError)
    def handle_domain_error(exc: TwinDomainError):
        logger.warning("Handled error [%s]: %s", exc.error_code, exc.detail)
        return (
            jsonify(
                {
                    "status": "error",
                    "error": {
                        "code": exc.error_code,
                        "message": exc.public_message,
                    },
                }
            ),
            exc.status_code,
        )

    @app.errorhandler(HTTPException)
    def handle_http_error(exc: HTTPException):
        code = exc.code or 500
        message = (
            "Uploaded file exceeds the maximum allowed size."
            if code == 413
            else (exc.description or "HTTP error.")
        )
        return (
            jsonify(
                {
                    "status": "error",
                    "error": {"code": f"HTTP_{code}", "message": message},
                }
            ),
            code,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(exc: Exception):
        logger.exception("Unhandled server exception: %s", type(exc).__name__)
        return (
            jsonify(
                {
                    "status": "error",
                    "error": {
                        "code": "INTERNAL_ERROR",
                        "message": "An unexpected internal error occurred.",
                    },
                }
            ),
            500,
        )

    return app


if __name__ == "__main__":
    application = create_app()
    application.run(host="127.0.0.1", port=5000, debug=application.config["DEBUG"])
