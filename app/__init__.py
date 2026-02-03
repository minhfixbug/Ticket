"""
Flask application factory with extensions initialization.

This module sets up the Flask app with:
- Flask-SQLAlchemy for database access
- Flask-Login for session management
- Blueprint registration
"""

from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_socketio import SocketIO
from flask_sqlalchemy import SQLAlchemy

from config import Config

# Initialize extensions (without app context)
db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
socketio = SocketIO()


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

    # Configure Flask-Login
    login_manager.login_view = "pages.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "warning"

    # User loader callback for Flask-Login
    @login_manager.user_loader
    def load_user(user_id: str):
        """Load user by ID for session management."""
        from app.models.user import User

        return db.session.get(User, int(user_id))

    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.pages import pages_bp
    from app.routes.categories import categories_bp
    from app.routes.tickets import tickets_bp
    from app.routes.notifications import notifications_bp
    from app.routes.attachments import attachments_bp
    from app.routes.admin import admin_bp
    from app.routes.manager import manager_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(pages_bp)
    app.register_blueprint(categories_bp, url_prefix="/api")
    app.register_blueprint(tickets_bp, url_prefix="/api")
    app.register_blueprint(notifications_bp, url_prefix="/api")
    app.register_blueprint(attachments_bp, url_prefix="/api")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(manager_bp, url_prefix="/api/manager")

    # Health check endpoints (keep backward compatible)
    @app.get("/health")
    def health():
        from flask import jsonify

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
        from flask import jsonify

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
