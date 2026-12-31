import os

DB_TYPE = os.getenv("DB_TYPE", "mysql").lower()      # "mysql" or "sqlite"
SQLITE_PATH = os.path.join(os.path.dirname(__file__), "health_chatbot.db")

MYSQL = {
    "host": os.getenv("MYSQL_HOST", "localhost"),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", ""),
    "database": os.getenv("MYSQL_DATABASE", "health_chatbot"),
    "charset": "utf8mb4",
}

SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")

SUPPORTED_LANGS = {"en": "English", "kn": "ಕನ್ನಡ (Kannada)", "hi": "हिन्दी (Hindi)",
                   "te": "తెలుగు (Telugu)", "ta": "தமிழ் (Tamil)"}
