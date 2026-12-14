import os

SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")
MONGO_URI = os.environ.get("MONGO_URI", "")  # leave empty to use local JSON fallback
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")  # optional, only used by ml/explainer.py
DEBUG = os.environ.get("FLASK_DEBUG", "1") == "1"
