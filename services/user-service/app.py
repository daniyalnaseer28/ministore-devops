"""User Service - stores and returns users (PostgreSQL)."""
import os
import time

from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from prometheus_flask_exporter import PrometheusMetrics
from sqlalchemy.exc import IntegrityError, OperationalError

db = SQLAlchemy()
APP_VERSION = os.getenv("APP_VERSION", "dev")


class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)

    def to_dict(self):
        return {"id": self.id, "name": self.name, "email": self.email}


def init_db(app, retries=30, delay=2):
    """Create tables, retrying until the database is reachable."""
    for attempt in range(1, retries + 1):
        try:
            with app.app_context():
                db.create_all()
            return
        except OperationalError:
            print(f"[user-service] database not ready (attempt {attempt}/{retries})", flush=True)
            time.sleep(delay)
    raise RuntimeError("Database not reachable")


def database_url():
    """Read DATABASE_URL and pin the PostgreSQL driver to psycopg2 (installed in the image)."""
    url = os.getenv("DATABASE_URL", "sqlite:///users.db")
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return url


def create_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url()
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True, "pool_recycle": 300}
    db.init_app(app)
    PrometheusMetrics(app, default_labels={"app": "user-service"})

    @app.get("/health")
    def health():
        return jsonify(status="UP", service="user-service", version=APP_VERSION)

    @app.get("/api/users")
    def list_users():
        limit = request.args.get("limit", type=int)
        query = User.query.order_by(User.id.desc())
        if limit:
            query = query.limit(limit)
        return jsonify([u.to_dict() for u in query.all()])

    @app.get("/api/users/<int:user_id>")
    def get_user(user_id):
        user = db.session.get(User, user_id)
        if user is None:
            return jsonify(error="User not found"), 404
        return jsonify(user.to_dict())

    @app.post("/api/users")
    def create_user():
        data = request.get_json(silent=True) or {}
        name = (data.get("name") or "").strip()
        email = (data.get("email") or "").strip().lower()
        if not name or not email or "@" not in email:
            return jsonify(error="Valid name and email are required"), 400
        user = User(name=name, email=email)
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return jsonify(error="Email already exists"), 409
        return jsonify(user.to_dict()), 201

    @app.get("/api/users/count")
    def count_users():
        return jsonify(count=User.query.count())

    return app


app = create_app()

if os.getenv("SKIP_DB_INIT") != "1":
    init_db(app)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
