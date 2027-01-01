import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
IS_VERCEL = os.getenv("VERCEL") == "1"


def _database_uri():
    """Use a managed database when configured; otherwise use local/demo SQLite.

    Vercel functions cannot write into the deployed source directory. The /tmp
    fallback is only for previews because it is ephemeral and instance-local.
    """
    database_url = os.getenv("DATABASE_URL", "").strip()
    if IS_VERCEL and database_url.startswith("sqlite"):
        return "sqlite:////tmp/hairah_demo.db"
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    if database_url:
        return database_url
    if IS_VERCEL:
        return "sqlite:////tmp/hairah_demo.db"
    return f"sqlite:///{BASE_DIR / 'instance' / 'hairah_demo.db'}"

try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / ".env")
except ImportError:
    pass

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-this-secret-before-deployment")
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"
    SQLALCHEMY_DATABASE_URI = _database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_TIME_LIMIT = 3600
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", 8 * 1024 * 1024))
    UPLOAD_FOLDER = os.getenv(
        "UPLOAD_FOLDER",
        "/tmp/hairah-uploads" if IS_VERCEL else str(BASE_DIR / "app" / "static" / "uploads"),
    )
    BUSINESS_NAME = os.getenv("BUSINESS_NAME", "Hairah Cake & More")
    GOOGLE_DISPLAY_NAME = os.getenv("GOOGLE_DISPLAY_NAME", "Hairah Cake and More")
    BUSINESS_EMAIL = os.getenv("BUSINESS_EMAIL", "hello@example.com")
    BUSINESS_PHONE = os.getenv("BUSINESS_PHONE", "Add business phone number")
    WHATSAPP_NUMBER = os.getenv("WHATSAPP_NUMBER", "")
    BUSINESS_ADDRESS = os.getenv("BUSINESS_ADDRESS", "Business address to be confirmed")
    CURRENCY = os.getenv("CURRENCY", "NGN")
    TIMEZONE = os.getenv("TIMEZONE", "Africa/Lagos")
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "1" if IS_VERCEL else "0") == "1"
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = os.getenv("REMEMBER_COOKIE_SECURE", "1" if IS_VERCEL else "0") == "1"
    REMEMBER_COOKIE_SAMESITE = "Lax"

class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    SECRET_KEY = "test-secret-key"
