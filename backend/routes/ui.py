"""Multi-page web UI routes."""

from flask import Blueprint, render_template

ui_bp = Blueprint("ui", __name__)


@ui_bp.get("/")
def landing():
    return render_template("landing.html", active_page="landing")


@ui_bp.get("/study-guide")
def study_guide():
    return render_template("study_guide.html", active_page="study_guide")


@ui_bp.get("/encrypt")
def encrypt_workspace():
    return render_template("encrypt.html", active_page="encrypt")


@ui_bp.get("/architecture")
def architecture():
    return render_template("architecture.html", active_page="architecture")


@ui_bp.get("/benchmarks")
def benchmarks():
    return render_template("benchmarks.html", active_page="benchmarks")
