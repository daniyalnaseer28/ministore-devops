def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["service"] == "frontend"


def test_home_page_lists_users_and_products(client, fake_backend):
    res = client.get("/")
    assert res.status_code == 200
    assert b"ali@test.com" in res.data
    assert b"Laptop" in res.data


def test_add_user_calls_user_service(client, fake_backend):
    res = client.post("/users", data={"name": "Sara", "email": "sara@test.com"}, follow_redirects=True)
    assert res.status_code == 200
    assert b"User &#39;Sara&#39; added" in res.data
    assert any(m == "POST" and u.endswith("/api/users") for m, u, _ in fake_backend)


def test_add_product_calls_product_service(client, fake_backend):
    res = client.post("/products", data={"name": "Mouse", "price": "20", "owner_id": "1"}, follow_redirects=True)
    assert b"Product &#39;Mouse&#39; added" in res.data


def test_report_page(client, fake_backend):
    res = client.get("/report")
    assert res.status_code == 200
    assert b"1200.0" in res.data


def test_services_down_shows_error(client, backend_down):
    res = client.get("/")
    assert res.status_code == 200
    assert b"User Service is unavailable" in res.data
    assert client.get("/report").status_code == 503
