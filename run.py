"""
Application entry point.

Uses the factory pattern from app/__init__.py.
Run with: python run.py
"""

from app import create_app, socketio

app = create_app()

if __name__ == "__main__":
    # Cloudflare Tunnel handles HTTPS/SSL termination.
    # Flask serves plain HTTP on localhost:4444.
    # use_reloader=False fixes port binding conflict with eventlet
    # host="0.0.0.0" allows access from other PCs on the network
    socketio.run(
        app,
        host="0.0.0.0",
        port=4444,
        debug=True,
        use_reloader=False,
    )

