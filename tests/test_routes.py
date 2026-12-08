import uuid
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def create_auth_headers():
    unique = uuid.uuid4().hex[:8]
    email = f"route_{unique}@example.com"
    password = "secretpassword123"
    res = client.post(
        "/register",
        json={"username": f"user_{unique}", "email": email, "password": password},
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, email, password


def test_register_and_login():
    _, email, password = create_auth_headers()
    login_res = client.post("/login", json={"email": email, "password": password})
    assert login_res.status_code == 200
    data = login_res.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password():
    _, email, _ = create_auth_headers()
    res = client.post("/login", json={"email": email, "password": "wrongpassword"})
    assert res.status_code == 401


def test_calculation_bread():
    unauth_res = client.get("/calculations")
    assert unauth_res.status_code == 401

    headers, _, _ = create_auth_headers()

    add_res = client.post(
        "/calculations",
        json={"a": 10, "b": 5, "type": "Add"},
        headers=headers,
    )
    assert add_res.status_code == 201
    created = add_res.json()
    assert created["result"] == 15
    calc_id = created["id"]

    browse_res = client.get("/calculations", headers=headers)
    assert browse_res.status_code == 200
    assert any(item["id"] == calc_id for item in browse_res.json())

    read_res = client.get(f"/calculations/{calc_id}", headers=headers)
    assert read_res.status_code == 200
    assert read_res.json()["result"] == 15

    edit_res = client.put(
        f"/calculations/{calc_id}",
        json={"a": 20, "b": 4, "type": "Multiply"},
        headers=headers,
    )
    assert edit_res.status_code == 200
    assert edit_res.json()["result"] == 80

    del_res = client.delete(f"/calculations/{calc_id}", headers=headers)
    assert del_res.status_code == 204

    after_del = client.get(f"/calculations/{calc_id}", headers=headers)
    assert after_del.status_code == 404


def test_calculation_invalid_inputs():
    headers, _, _ = create_auth_headers()

    zero_div = client.post(
        "/calculations",
        json={"a": 10, "b": 0, "type": "Divide"},
        headers=headers,
    )
    assert zero_div.status_code == 422

    missing_res = client.get("/calculations/999999", headers=headers)
    assert missing_res.status_code == 404
