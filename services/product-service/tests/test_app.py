import app as product_app


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["service"] == "product-service"


def test_create_product_with_valid_owner(client, owner_exists):
    res = client.post("/api/products", json={"name": "Laptop", "price": 1200, "owner_id": 1})
    assert res.status_code == 201
    body = res.get_json()
    assert body["owner_name"] == "Ali"
    assert len(client.get("/api/products").get_json()) == 1


def test_create_product_with_missing_owner(client, owner_missing):
    res = client.post("/api/products", json={"name": "Phone", "price": 300, "owner_id": 99})
    assert res.status_code == 400


def test_user_service_down_returns_503(client, user_service_down):
    res = client.post("/api/products", json={"name": "Phone", "price": 300, "owner_id": 1})
    assert res.status_code == 503


def test_invalid_price_rejected(client, owner_exists):
    res = client.post("/api/products", json={"name": "Pen", "price": "abc", "owner_id": 1})
    assert res.status_code == 400


def test_report_totals(client, owner_exists):
    client.post("/api/products", json={"name": "A", "price": 10, "owner_id": 1})
    client.post("/api/products", json={"name": "B", "price": 30, "owner_id": 1})
    report = client.get("/api/products/report").get_json()
    assert report["product_count"] == 2
    assert report["total_value"] == 40
    assert report["average_price"] == 20


def test_build_report_empty():
    assert product_app.build_report([])["average_price"] == 0


def test_postgres_url_uses_psycopg2(monkeypatch):
    import app as app_module
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@db:5432/x")
    assert app_module.database_url() == "postgresql+psycopg2://u:p@db:5432/x"
