import os
import sys

os.environ["DATABASE_URL"] = "sqlite://"
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest  # noqa: E402
from app import app as flask_app, db  # noqa: E402


@pytest.fixture()
def client():
    with flask_app.app_context():
        db.drop_all()
        db.create_all()
    return flask_app.test_client()
