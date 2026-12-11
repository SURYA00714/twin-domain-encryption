"""Multi-page web UI routes and downloadable Study Guide PDF."""

from io import BytesIO
from flask import Blueprint, render_template, send_file

from backend.services.pdf_guide import build_study_guide_pdf

ui_bp = Blueprint("ui", __name__)


@ui_bp.get("/")
def landing():
    return render_template("landing.html", active_page="landing")


@ui_bp.get("/study-guide")
def study_guide():
    return render_template("study_guide.html", active_page="study_guide")


@ui_bp.get("/study-guide/pdf")
def study_guide_pdf():
    pdf_bytes = build_study_guide_pdf()
    return send_file(
        BytesIO(pdf_bytes),
        as_attachment=True,
        download_name="Twin_Domain_Encryption_Study_Guide.pdf",
        mimetype="application/pdf",
    )


@ui_bp.get("/encrypt")
def encrypt_workspace():
    return render_template("encrypt.html", active_page="encrypt")


@ui_bp.get("/architecture")
def architecture():
    return render_template("architecture.html", active_page="architecture")


@ui_bp.get("/benchmarks")
def benchmarks():
    return render_template("benchmarks.html", active_page="benchmarks")
