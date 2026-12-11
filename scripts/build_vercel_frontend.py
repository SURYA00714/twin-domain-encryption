"""Build static frontend bundle in dist/ for Vercel CDN hosting."""

import os
import shutil
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT_DIR)

from flask import render_template
from backend.app import create_app
from backend.config import TestingConfig
from backend.services.pdf_guide import build_study_guide_pdf


def main() -> None:
    dist_dir = os.path.join(ROOT_DIR, "dist")
    if os.path.exists(dist_dir):
        shutil.rmtree(dist_dir)
    os.makedirs(dist_dir, exist_ok=True)

    api_base = os.getenv("RENDER_BACKEND_URL", "").rstrip("/")
    app = create_app(TestingConfig)

    pages = [
        ("landing.html", "landing", "index.html"),
        ("encrypt.html", "encrypt", "encrypt/index.html"),
        ("architecture.html", "architecture", "architecture/index.html"),
        ("benchmarks.html", "benchmarks", "benchmarks/index.html"),
        ("study_guide.html", "study_guide", "study-guide/index.html"),
    ]

    with app.app_context():
        for template_name, active_page, out_rel in pages:
            html = render_template(template_name, active_page=active_page)
            if api_base:
                cfg_script = f'<script>window.TWIN_CONFIG={{API_BASE_URL:"{api_base}"}};</script>\n'
                html = html.replace('<script src="/static/js/app.js"></script>', cfg_script + '  <script src="/static/js/app.js"></script>')
            out_path = os.path.join(dist_dir, out_rel)
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(html)

    shutil.copytree(os.path.join(ROOT_DIR, "backend", "static"), os.path.join(dist_dir, "static"))

    pdf_dir = os.path.join(dist_dir, "study-guide")
    os.makedirs(pdf_dir, exist_ok=True)
    with open(os.path.join(pdf_dir, "pdf"), "wb") as f:
        f.write(build_study_guide_pdf())

    print(f"Built static frontend in {dist_dir} (API_BASE={api_base or 'same-origin'})")


if __name__ == "__main__":
    main()
