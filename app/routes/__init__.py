"""Routes package initialization."""

from app.routes.auth import auth_bp
from app.routes.pages import pages_bp

__all__ = ["auth_bp", "pages_bp"]
