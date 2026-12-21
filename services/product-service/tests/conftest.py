import os
import sys

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["REPORT_WORK"] = "10"
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest  # noqa: E402
import app as product_app  # noqa: E402


@pytest.fixture()
def client():
    with product_app.app.app_context():
        product_app.db.drop_all()
        product_app.db.create_all()
    return product_app.app.test_client()


@pytest.fixture()
def owner_exists(monkeypatch):
    monkeypatch.setattr(product_app, "fetch_user", lambda uid: ({"id": uid, "name": "Ali"}, None))


@pytest.fixture()
def owner_missing(monkeypatch):
    monkeypatch.setattr(product_app, "fetch_user", lambda uid: (None, "Owner does not exist"))


@pytest.fixture()
def user_service_down(monkeypatch):
    monkeypatch.setattr(product_app, "fetch_user", lambda uid: (None, "User Service unavailable"))
