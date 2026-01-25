from flask import Flask, jsonify
from config import Config

def create_app() -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)

    @app.get("/health")
    def health():
        return jsonify(
            status="ok",
            env=app.config.get("APP_ENV"),
            db_host=app.config.get("DB_HOST"),
            db_port=app.config.get("DB_PORT"),
            db_name=app.config.get("DB_NAME"),
        ), 200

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

    return app


app = create_app()

if __name__ == "__main__":
    # Local dev only
    app.run(host="127.0.0.1", port=5000, debug=True)
