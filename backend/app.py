import time
from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix
import config
from extensions import limiter
from storage import store
from routes.auth import auth_bp


def wait_for_database(attempts=30):
    """In Docker the database may still be starting, so retry for up to ~30 seconds."""
    for i in range(attempts):
        try:
            store.init()  # also creates tables / indexes on first run
            print("Database ready")
            return
        except Exception as e:
            print(f"Waiting for database ({i + 1}/{attempts}): {e.__class__.__name__}")
            time.sleep(1)
    raise RuntimeError("Could not connect to the database. Check DATABASE_URL.")


wait_for_database()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20 MB of audio per request
if config.TRUST_PROXY:
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1)
CORS(app, origins=config.ALLOWED_ORIGINS)
limiter.init_app(app)

app.register_blueprint(auth_bp)


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.errorhandler(429)
def too_many_requests(_e):
    return jsonify({"error": "Too many attempts. Wait a minute and try again."}), 429


if __name__ == "__main__":
    app.run(debug=True, port=5000)
