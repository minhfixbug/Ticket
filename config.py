import os
from urllib.parse import quote_plus

from dotenv import load_dotenv

# Load .env at project root
load_dotenv()


class Config:
    # General
    APP_ENV = os.getenv("APP_ENV", "dev")
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-change-me")  # set in .env for real use

    # Database
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", "3636"))
    DB_NAME = os.getenv("DB_NAME", "ticket_system")
    DB_USER = os.getenv("DB_USER", "ticket_app")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")

    # Build SQLAlchemy URI safely (escape user/pass)
    _u = quote_plus(DB_USER)
    _p = quote_plus(DB_PASSWORD)
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        f"mysql+pymysql://{_u}:{_p}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
