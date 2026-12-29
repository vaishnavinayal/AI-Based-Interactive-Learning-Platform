import os
from dotenv import load_dotenv
import pathlib

load_dotenv()

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-key-12345'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///learning_platform.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
    # gemini-2.0-flash-lite has the highest free-tier quota — very hard to exceed
    GEMINI_MODEL = os.environ.get('GEMINI_MODEL') or 'gemini-2.0-flash-lite'
    # Fallback models tried in order when the primary model hits its quota (429/503)
    # All models below are confirmed valid via the Gemini models.list() API
    GEMINI_FALLBACK_MODELS = [
        'gemini-2.0-flash-lite',   # primary: largest free quota
        'gemini-2.5-flash-lite',   # secondary: slightly lower quota
        'gemini-2.0-flash',        # tertiary: standard flash
        'gemini-2.5-flash',        # quaternary: latest flash
        'gemini-3-flash-preview',  # last resort: preview tier
    ]
    SESSION_COOKIE_SAMESITE = 'Lax'
    # ── File Uploads ──────────────────────────────────────────────────────
    UPLOAD_FOLDER = str(pathlib.Path(__file__).parent / 'app' / 'static' / 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024   # 16 MB hard limit
    ALLOWED_EXTENSIONS = {
        'pdf',
        'txt', 'md',
        'doc', 'docx',
        'ppt', 'pptx',
        'png', 'jpg', 'jpeg', 'gif', 'webp',
    }
