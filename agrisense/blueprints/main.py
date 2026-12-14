import os
from flask import Blueprint, render_template

main_bp = Blueprint("main", __name__)

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def disease_scanner_available() -> bool:
    model_exists = os.path.exists(os.path.join(HERE, "models", "leaf_disease_cnn.keras"))
    if not model_exists:
        return False
    try:
        import tensorflow  # noqa: F401
        return True
    except ImportError:
        return False


@main_bp.route("/")
def index():
    return render_template("index.html", disease_available=disease_scanner_available())


@main_bp.route("/carbon")
def carbon_page():
    return render_template("carbon.html")


@main_bp.route("/disease")
def disease_page():
    return render_template("disease.html", disease_available=disease_scanner_available())


@main_bp.route("/history")
def history_page():
    return render_template("history.html")
