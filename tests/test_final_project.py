import uuid
import pytest
from fastapi.testclient import TestClient
from app.factory import CalculationFactory
from app.main import app

client = TestClient(app)


def register_and_get_headers():
    """Helper to register a fresh user and return Bearer headers, email, and password."""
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


def test_integration_advanced_calculations_and_stats():
    """Integration test verifying Power/Modulus persistence and user statistics endpoint."""
    headers, _, _, _ = register_and_get_headers()

    empty_stats = client.get("/calculations/stats", headers=headers)
    assert empty_stats.status_code == 200
    assert empty_stats.json()["total_calculations"] == 0

    res1 = client.post(
        "/calculations",
        json={"a": 3, "b": 4, "type": "Power"},
        headers=headers,
    )
    assert res1.status_code == 201
    assert res1.json()["result"] == 81.0

    res2 = client.post(
        "/calculations",
        json={"a": 11, "b": 4, "type": "Modulus"},
        headers=headers,
    )
    assert res2.status_code == 201
    assert res2.json()["result"] == 3.0

    res3 = client.post(
        "/calculations",
        json={"a": 5, "b": 2, "type": "Power"},
        headers=headers,
    )
    assert res3.status_code == 201

    stats_res = client.get("/calculations/stats", headers=headers)
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert stats["total_calculations"] == 3
    assert stats["most_used_operation"] == "Power"
    assert stats["average_result"] == round((81.0 + 3.0 + 25.0) / 3, 2)


def test_integration_profile_update_and_password_change():
    """Integration test verifying profile update, password hashing update, and re-login."""
    headers, _, email, old_password = register_and_get_headers()
    new_username = f"updated_{uuid.uuid4().hex[:6]}"
    new_email = f"updated_{uuid.uuid4().hex[:6]}@example.com"

    update_res = client.put(
        "/users/me",
        json={"username": new_username, "email": new_email},
        headers=headers,
    )
    assert update_res.status_code == 200
    assert update_res.json()["username"] == new_username
    assert update_res.json()["email"] == new_email

    wrong_pw_res = client.post(
        "/users/change-password",
        json={"current_password": "wrongpassword", "new_password": "newpassword456"},
        headers=headers,
    )
    assert wrong_pw_res.status_code == 400

    change_res = client.post(
        "/users/change-password",
        json={"current_password": old_password, "new_password": "newpassword456"},
        headers=headers,
    )
    assert change_res.status_code == 200

    old_login = client.post("/login", json={"email": new_email, "password": old_password})
    assert old_login.status_code == 401

    new_login = client.post("/login", json={"email": new_email, "password": "newpassword456"})
    assert new_login.status_code == 200
    assert "access_token" in new_login.json()
