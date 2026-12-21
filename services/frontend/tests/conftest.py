import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest  # noqa: E402
import app as frontend  # noqa: E402


@pytest.fixture()
def client():
    frontend.app.config["TESTING"] = True
    return frontend.app.test_client()


@pytest.fixture()
def fake_backend(monkeypatch):
    """Replace calls to the backend services with canned responses."""
    calls = []

    def fake_call(method, url, **kwargs):
        calls.append((method, url, kwargs))
        if method == "GET" and url.endswith("/api/users"):
            return [{"id": 1, "name": "Ali", "email": "ali@test.com"}], 200
        if method == "GET" and url.endswith("/api/products"):
            return [{"id": 1, "name": "Laptop", "price": 1200.0, "owner_id": 1}], 200
        if method == "GET" and url.endswith("/report"):
            return {"product_count": 1, "total_value": 1200.0, "average_price": 1200.0, "checksum": "abc"}, 200
        if method == "POST" and url.endswith("/api/users"):
            return {"id": 2, "name": kwargs["json"]["name"], "email": kwargs["json"]["email"]}, 201
        if method == "POST" and url.endswith("/api/products"):
            return {"id": 2, "name": kwargs["json"]["name"], "owner_name": "Ali"}, 201
        return None, None

    monkeypatch.setattr(frontend, "call", fake_call)
    return calls


@pytest.fixture()
def backend_down(monkeypatch):
    monkeypatch.setattr(frontend, "call", lambda method, url, **kw: (None, None))
