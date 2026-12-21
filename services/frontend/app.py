"""Frontend - web UI that talks to the User Service and Product Service."""
import os

import requests
from flask import Flask, flash, jsonify, redirect, render_template, request, url_for
from prometheus_flask_exporter import PrometheusMetrics

APP_VERSION = os.getenv("APP_VERSION", "dev")
USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://localhost:5001")
PRODUCT_SERVICE_URL = os.getenv("PRODUCT_SERVICE_URL", "http://localhost:5002")
TIMEOUT = 5

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "ministore-dev-secret")
PrometheusMetrics(app, default_labels={"app": "frontend"})


def call(method, url, **kwargs):
    """Call a backend service. Returns (json | None, status_code | None)."""
    try:
        res = requests.request(method, url, timeout=TIMEOUT, **kwargs)
        return res.json(), res.status_code
    except (requests.RequestException, ValueError):
        return None, None


@app.get("/health")
def health():
    return jsonify(status="UP", service="frontend", version=APP_VERSION)


@app.get("/")
def index():
    users, u_status = call("GET", f"{USER_SERVICE_URL}/api/users", params={"limit": 20})
    products, p_status = call("GET", f"{PRODUCT_SERVICE_URL}/api/products", params={"limit": 20})
    errors = []
    if u_status != 200:
        errors.append("User Service is unavailable")
        users = []
    if p_status != 200:
        errors.append("Product Service is unavailable")
        products = []
    return render_template("index.html", users=users, products=products,
                           errors=errors, version=APP_VERSION)


@app.post("/users")
def add_user():
    payload = {"name": request.form.get("name", ""), "email": request.form.get("email", "")}
    body, status = call("POST", f"{USER_SERVICE_URL}/api/users", json=payload)
    if status == 201:
        flash(f"User '{body['name']}' added with ID {body['id']}", "success")
    else:
        flash((body or {}).get("error", "Could not add user"), "error")
    return redirect(url_for("index"))


@app.post("/products")
def add_product():
    payload = {
        "name": request.form.get("name", ""),
        "price": request.form.get("price", ""),
        "owner_id": request.form.get("owner_id", ""),
    }
    body, status = call("POST", f"{PRODUCT_SERVICE_URL}/api/products", json=payload)
    if status == 201:
        flash(f"Product '{body['name']}' added for {body['owner_name']}", "success")
    else:
        flash((body or {}).get("error", "Could not add product"), "error")
    return redirect(url_for("index"))


@app.get("/report")
def report():
    data, status = call("GET", f"{PRODUCT_SERVICE_URL}/api/products/report")
    if status != 200:
        return render_template("report.html", report=None, version=APP_VERSION), 503
    return render_template("report.html", report=data, version=APP_VERSION)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
