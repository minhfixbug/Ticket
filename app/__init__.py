"""
Flask application factory with extensions initialization.

This module sets up the Flask app with:
- Flask-SQLAlchemy for database access
- Flask-Login for session management
- Blueprint registration
"""

from datetime import datetime, timedelta

from flask import Flask, jsonify, redirect, request, session, url_for
from werkzeug.middleware.proxy_fix import ProxyFix
from flask_login import LoginManager
from flask_mail import Mail
from flask_migrate import Migrate
from flask_socketio import SocketIO
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import OperationalError, ProgrammingError

from config import Config

# Initialize extensions (without app context)
db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
socketio = SocketIO()
mail = Mail()


def create_app(config_class=Config) -> Flask:
    """
    Application factory pattern.

    Args:
        config_class: Configuration class to use

    Returns:
        Configured Flask application
    """
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Trust Cloudflare proxy headers (X-Forwarded-For, X-Forwarded-Proto, X-Forwarded-Host)
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    # Session cookie security settings
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    # Note: SESSION_COOKIE_SECURE should be True in production (HTTPS)
    app.config["SESSION_COOKIE_SECURE"] = app.config.get("APP_ENV") != "dev"

    # Initialize extensions with app
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*", async_mode="eventlet")
    mail.init_app(app)

    # Configure Flask-Login
    login_manager.login_view = "pages.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "warning"

    @login_manager.unauthorized_handler
    def handle_unauthorized():
        """
        Return JSON 401 for API routes instead of redirecting HTML login page.
        """
        if request.path.startswith("/api/"):
            return jsonify({"error": "Authentication required"}), 401
        return redirect(url_for("pages.login"))

    # User loader callback for Flask-Login
    @login_manager.user_loader
    def load_user(user_id: str):
        """Load user by ID for session management."""
        from app.models.user import User

        return db.session.get(User, int(user_id))

    # Register blueprints
    from app.routes.auth import auth_api_bp, auth_bp
    from app.routes.pages import pages_bp
    from app.routes.categories import categories_bp
    from app.routes.tickets import tickets_bp
    from app.routes.notifications import notifications_bp
    from app.routes.attachments import attachments_bp
    from app.routes.admin import admin_bp
    from app.routes.manager import manager_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(auth_api_bp, url_prefix="/api/auth")
    app.register_blueprint(pages_bp)
    app.register_blueprint(categories_bp, url_prefix="/api")
    app.register_blueprint(tickets_bp, url_prefix="/api")
    app.register_blueprint(notifications_bp, url_prefix="/api")
    app.register_blueprint(attachments_bp, url_prefix="/api")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(manager_bp, url_prefix="/api/manager")

    @app.before_request
    def enforce_session_timeout():
        """
        Inactivity timeout guard based on system setting.

        Applies to authenticated users only. API requests receive JSON 401 when
        expired; HTML requests are redirected to login.
        """
        from flask_login import current_user, logout_user
        from app.models.system_setting import SystemSetting

        if not current_user.is_authenticated:
            session.pop("last_activity_at", None)
            return None

        if request.endpoint == "static":
            return None

        timeout_minutes = 30
        try:
            settings = SystemSetting.get_all_merged()
            timeout_minutes = int(settings.get("session_timeout_minutes", 30))
        except (OperationalError, ProgrammingError, TypeError, ValueError):
            db.session.rollback()
            timeout_minutes = 30

        timeout_minutes = max(5, min(timeout_minutes, 10080))
        now = datetime.utcnow()
        last_activity_raw = session.get("last_activity_at")

        if last_activity_raw:
            try:
                last_activity_at = datetime.fromisoformat(last_activity_raw)
            except (TypeError, ValueError):
                last_activity_at = now

            if now - last_activity_at > timedelta(minutes=timeout_minutes):
                logout_user()
                session.clear()
                if request.path.startswith("/api/"):
                    return jsonify({"error": "Session expired due to inactivity"}), 401
                return redirect(url_for("pages.login"))

        session["last_activity_at"] = now.isoformat()
        return None

    # Health check endpoints (keep backward compatible)
    @app.get("/health")
    def health():
        return (
            jsonify(
                status="ok",
                env=app.config.get("APP_ENV"),
                db_host=app.config.get("DB_HOST"),
                db_port=app.config.get("DB_PORT"),
                db_name=app.config.get("DB_NAME"),
            ),
            200,
        )

    @app.get("/db-health")
    def db_health():
        import pymysql

        conn = pymysql.connect(
            host=app.config["DB_HOST"],
            port=int(app.config["DB_PORT"]),
            user=app.config["DB_USER"],
            password=app.config["DB_PASSWORD"],
            database=app.config["DB_NAME"],
        )
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                row = cur.fetchone()
            return jsonify(status="ok", db=row[0]), 200
        finally:
            conn.close()

    # Register socket events (must be after socketio.init_app)
    from app.routes import socket_events  # noqa: F401

    return app
