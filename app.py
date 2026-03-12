import os
import logging
from datetime import timedelta
from flask import Flask
from flask_session import Session
from dotenv import load_dotenv
from extensions import limiter
from routes.auth import authRoutes
from routes.player import playerRoutes
import db

load_dotenv()

_secret = os.getenv("FLASK_SECRET_KEY")
if not _secret or _secret == "dev-secret-change-me":
    raise RuntimeError("FLASK_SECRET_KEY is not set or is still the default. Set a real value in .env")

app = Flask(__name__)
app.secret_key = _secret
app.config["SESSION_TYPE"] = "filesystem"
app.config["SESSION_FILE_DIR"] = os.path.join(os.path.dirname(__file__), ".sessions")
app.config["SESSION_PERMANENT"] = True
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=30)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("FLASK_DEBUG", "false").lower() != "true"

os.makedirs(app.config["SESSION_FILE_DIR"], exist_ok=True)

Session(app)
db.init_db()

limiter.init_app(app)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

app.register_blueprint(authRoutes)
app.register_blueprint(playerRoutes)

if __name__ == "__main__":
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(debug=debug)
