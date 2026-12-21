"""Product Service - stores products and validates owners via the User Service."""
import hashlib
import os
import time

import requests
from flask import Flask, jsonify, request
from flask_sqlalchemy import SQLAlchemy
from prometheus_flask_exporter import PrometheusMetrics
from sqlalchemy.exc import OperationalError

db = SQLAlchemy()
APP_VERSION = os.getenv("APP_VERSION", "dev")
USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://localhost:5001")
REPORT_WORK = int(os.getenv("REPORT_WORK", "30000"))


class Product(db.Model):
    __tablename__ = "products"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    owner_id = db.Column(db.Integer, nullable=False)

    def to_dict(self):
        return {"id": self.id, "name": self.name, "price": self.price, "owner_id": self.owner_id}


def init_db(app, retries=30, delay=2):
    for attempt in range(1, retries + 1):
        try:
            with app.app_context():
                db.create_all()
            return
        except OperationalError:
            print(f"[product-service] database not ready (attempt {attempt}/{retries})", flush=True)
            time.sleep(delay)
    raise RuntimeError("Database not reachable")


def fetch_user(user_id):
    """Ask the User Service whether the owner exists. Returns (user_dict | None, error | None)."""
    try:
        res = requests.get(f"{USER_SERVICE_URL}/api/users/{user_id}", timeout=3)
    except requests.RequestException:
        return None, "User Service unavailable"
    if res.status_code == 404:
        return None, "Owner does not exist"
    if res.status_code != 200:
        return None, "User Service error"
    return res.json(), None


def build_report(products):
    """CPU-intensive report generation (used to demonstrate autoscaling)."""
    digest = b"ministore"
    for _ in range(REPORT_WORK):
        digest = hashlib.sha256(digest).digest()
    total = sum(p.price for p in products)
    return {
        "product_count": len(products),
        "total_value": round(total, 2),
        "average_price": round(total / len(products), 2) if products else 0,
        "checksum": digest.hex()[:16],
    }


def database_url():
    """Read DATABASE_URL and pin the PostgreSQL driver to psycopg2 (installed in the image)."""
    url = os.getenv("DATABASE_URL", "sqlite:///products.db")
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return url


def create_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url()
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True, "pool_recycle": 300}
    db.init_app(app)
    PrometheusMetrics(app, default_labels={"app": "product-service"})

    @app.get("/health")
    def health():
        return jsonify(status="UP", service="product-service", version=APP_VERSION)

    @app.get("/api/products")
    def list_products():
        limit = request.args.get("limit", type=int)
        query = Product.query.order_by(Product.id.desc())
        if limit:
            query = query.limit(limit)
        return jsonify([p.to_dict() for p in query.all()])

    @app.post("/api/products")
    def create_product():
        data = request.get_json(silent=True) or {}
        name = (data.get("name") or "").strip()
        try:
            price = float(data.get("price"))
            owner_id = int(data.get("owner_id"))
        except (TypeError, ValueError):
            return jsonify(error="Valid name, price and owner_id are required"), 400
        if not name or price < 0:
            return jsonify(error="Valid name, price and owner_id are required"), 400

        owner, error = fetch_user(owner_id)
        if error == "Owner does not exist":
            return jsonify(error=error), 400
        if error:
            return jsonify(error=error), 503

        product = Product(name=name, price=price, owner_id=owner_id)
        db.session.add(product)
        db.session.commit()
        result = product.to_dict()
        result["owner_name"] = owner["name"]
        return jsonify(result), 201

    @app.get("/api/products/report")
    def report():
        return jsonify(build_report(Product.query.all()))

    return app


app = create_app()

if os.getenv("SKIP_DB_INIT") != "1":
    init_db(app)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)
