def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "DOWN"


def test_create_and_get_user(client):
    res = client.post("/api/users", json={"name": "Ali", "email": "ali@test.com"})
    assert res.status_code == 201
    user_id = res.get_json()["id"]
    res = client.get(f"/api/users/{user_id}")
    assert res.status_code == 200
    assert res.get_json()["email"] == "ali@test.com"


def test_list_users_with_limit(client):
    for i in range(3):
        client.post("/api/users", json={"name": f"U{i}", "email": f"u{i}@test.com"})
    res = client.get("/api/users?limit=2")
    assert res.status_code == 200
    assert len(res.get_json()) == 2


def test_invalid_user_rejected(client):
    res = client.post("/api/users", json={"name": "", "email": "bad"})
    assert res.status_code == 400


def test_duplicate_email_rejected(client):
    client.post("/api/users", json={"name": "A", "email": "dup@test.com"})
    res = client.post("/api/users", json={"name": "B", "email": "dup@test.com"})
    assert res.status_code == 409


def test_unknown_user_returns_404(client):
    assert client.get("/api/users/999").status_code == 404


def test_metrics_endpoint(client):
    client.get("/health")
    res = client.get("/metrics")
    assert res.status_code == 200
    assert b"flask_http_request" in res.data


def test_postgres_url_uses_psycopg2(monkeypatch):
    import app as app_module
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@db:5432/x")
    assert app_module.database_url() == "postgresql+psycopg2://u:p@db:5432/x"
