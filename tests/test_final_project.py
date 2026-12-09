import uuid
import pytest
from fastapi.testclient import TestClient
from app.factory import CalculationFactory
from app.main import app

client = TestClient(app)


def register_and_get_headers():
    """Helper to register a fresh user and return Bearer headers, username, email, and password."""
    unique = uuid.uuid4().hex[:8]
    username = f"fp_user_{unique}"
    email = f"fp_{unique}@example.com"
    password = "initialpassword123"
    res = client.post(
        "/register",
        json={"username": username, "email": email, "password": password},
    )
    assert res.status_code == 201
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, username, email, password


def test_unit_factory_power_and_modulus():
    """Unit test verifying Power and Modulus calculation logic and edge cases."""
    power_calc = CalculationFactory.create_calculation("Power", 2, 5)
    assert power_calc.result == 32.0

    mod_calc = CalculationFactory.create_calculation("Modulus", 17, 5)
    assert mod_calc.result == 2.0

    with pytest.raises(ValueError, match="Modulus by zero is not allowed"):
        CalculationFactory.create_calculation("Modulus", 10, 0)

    with pytest.raises(ValueError, match="Exponent is too large"):
        CalculationFactory.create_calculation("Power", 2, 5000)


def test_integration_frontend_routes_and_auth_guards():
    """Verify static HTML routes and JWT authentication/authorization guards."""
    for path in ["/", "/register.html", "/login.html", "/calculations.html", "/profile.html"]:
        res = client.get(path)
        assert res.status_code == 200

    bad_token_res = client.get("/users/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert bad_token_res.status_code == 401

    short_reg = client.post(
        "/register",
        json={"email": f"short_{uuid.uuid4().hex[:6]}@example.com", "password": "123"},
    )
    assert short_reg.status_code == 400

    missing_user = client.get("/users/999999")
    assert missing_user.status_code == 404


def test_integration_advanced_calculations_stats_and_ownership():
    """Verify Power/Modulus persistence, stats endpoint, PATCH update, and cross-user 403 guards."""
    headers_a, _, _, _ = register_and_get_headers()
    headers_b, _, _, _ = register_and_get_headers()

    empty_stats = client.get("/calculations/stats", headers=headers_a)
    assert empty_stats.status_code == 200
    assert empty_stats.json()["total_calculations"] == 0

    res1 = client.post(
        "/calculations",
        json={"a": 3, "b": 4, "type": "Power"},
        headers=headers_a,
    )
    assert res1.status_code == 201
    calc_id = res1.json()["id"]
    assert res1.json()["result"] == 81.0

    res2 = client.post(
        "/calculations",
        json={"a": 11, "b": 4, "type": "Modulus"},
        headers=headers_a,
    )
    assert res2.status_code == 201
    assert res2.json()["result"] == 3.0

    res3 = client.post(
        "/calculations",
        json={"a": 5, "b": 2, "type": "Power"},
        headers=headers_a,
    )
    assert res3.status_code == 201

    patch_res = client.patch(
        f"/calculations/{calc_id}",
        json={"a": 2, "b": 6},
        headers=headers_a,
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["result"] == 64.0

    assert client.get(f"/calculations/{calc_id}", headers=headers_b).status_code == 403
    assert client.put(
        f"/calculations/{calc_id}",
        json={"a": 1, "b": 1, "type": "Add"},
        headers=headers_b,
    ).status_code == 403
    assert client.delete(f"/calculations/{calc_id}", headers=headers_b).status_code == 403

    assert client.put(
        "/calculations/999999",
        json={"a": 1, "b": 1, "type": "Add"},
        headers=headers_a,
    ).status_code == 404
    assert client.delete("/calculations/999999", headers=headers_a).status_code == 404

    stats_res = client.get("/calculations/stats", headers=headers_a)
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert stats["total_calculations"] == 3
    assert stats["most_used_operation"] == "Power"


def test_integration_profile_update_and_password_change():
    """Integration test verifying profile updates, validation errors, password change, and re-login."""
    headers_a, _, _, old_password = register_and_get_headers()
    _, username_b, email_b, _ = register_and_get_headers()

    empty_name = client.put("/users/me", json={"username": "   "}, headers=headers_a)
    assert empty_name.status_code == 400

    dup_name = client.put("/users/me", json={"username": username_b}, headers=headers_a)
    assert dup_name.status_code == 400

    dup_email = client.put("/users/me", json={"email": email_b}, headers=headers_a)
    assert dup_email.status_code == 400

    new_username = f"updated_{uuid.uuid4().hex[:6]}"
    new_email = f"updated_{uuid.uuid4().hex[:6]}@example.com"
    update_res = client.put(
        "/users/me",
        json={"username": new_username, "email": new_email},
        headers=headers_a,
    )
    assert update_res.status_code == 200
    assert update_res.json()["username"] == new_username
    assert update_res.json()["email"] == new_email

    wrong_pw_res = client.post(
        "/users/change-password",
        json={"current_password": "wrongpassword", "new_password": "newpassword456"},
        headers=headers_a,
    )
    assert wrong_pw_res.status_code == 400

    short_pw_res = client.post(
        "/users/change-password",
        json={"current_password": old_password, "new_password": "123"},
        headers=headers_a,
    )
    assert short_pw_res.status_code == 400

    same_pw_res = client.post(
        "/users/change-password",
        json={"current_password": old_password, "new_password": old_password},
        headers=headers_a,
    )
    assert same_pw_res.status_code == 400

    change_res = client.post(
        "/users/change-password",
        json={"current_password": old_password, "new_password": "newpassword456"},
        headers=headers_a,
    )
    assert change_res.status_code == 200

    old_login = client.post("/login", json={"email": new_email, "password": old_password})
    assert old_login.status_code == 401

    new_login = client.post("/login", json={"email": new_email, "password": "newpassword456"})
    assert new_login.status_code == 200
    assert "access_token" in new_login.json()
