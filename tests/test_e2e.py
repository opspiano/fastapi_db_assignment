import subprocess
import sys
import time
import urllib.request
import uuid
import pytest
from playwright.sync_api import sync_playwright, expect

BASE_URL = "http://127.0.0.1:8000"
TEST_EMAIL = f"e2e_{uuid.uuid4().hex[:8]}@example.com"
TEST_PASSWORD = "password123"


def is_server_running():
    try:
        urllib.request.urlopen(f"{BASE_URL}/", timeout=1)
        return True
    except Exception:
        return False


@pytest.fixture(scope="session", autouse=True)
def ensure_server():
    proc = None
    if not is_server_running():
        proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"]
        )
        for _ in range(30):
            if is_server_running():
                break
            time.sleep(0.5)
    yield
    if proc:
        proc.terminate()
        proc.wait()


def test_register_positive():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(f"{BASE_URL}/register.html")

        page.fill("#email", TEST_EMAIL)
        page.fill("#password", TEST_PASSWORD)
        page.fill("#confirmPassword", TEST_PASSWORD)
        page.click("#registerBtn")

        message = page.locator("#message")
        expect(message).to_contain_text("Registration successful!")

        token = page.evaluate("localStorage.getItem('access_token')")
        assert token is not None and len(token) > 10
        browser.close()


def test_login_positive():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(f"{BASE_URL}/login.html")

        page.fill("#email", TEST_EMAIL)
        page.fill("#password", TEST_PASSWORD)
        page.click("#loginBtn")

        message = page.locator("#message")
        expect(message).to_contain_text("Login successful!")

        token = page.evaluate("localStorage.getItem('access_token')")
        assert token is not None and len(token) > 10
        browser.close()


def test_register_short_password_negative():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(f"{BASE_URL}/register.html")

        page.fill("#email", "shortpass@example.com")
        page.fill("#password", "123")
        page.fill("#confirmPassword", "123")
        page.click("#registerBtn")

        message = page.locator("#message")
        expect(message).to_contain_text("Password must be at least 6 characters")
        browser.close()


def test_login_wrong_password_negative():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(f"{BASE_URL}/login.html")

        page.fill("#email", TEST_EMAIL)
        page.fill("#password", "wrongpassword999")

        with page.expect_response("**/login") as response_info:
            page.click("#loginBtn")
        assert response_info.value.status == 401

        message = page.locator("#message")
        expect(message).to_contain_text("Invalid email or password")
        browser.close()


def test_calculations_bread_positive():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(f"{BASE_URL}/login.html")
        page.fill("#email", TEST_EMAIL)
        page.fill("#password", TEST_PASSWORD)
        page.click("#loginBtn")
        expect(page.locator("#message")).to_contain_text("Login successful!")

        page.goto(f"{BASE_URL}/calculations.html")
        expect(page.locator("#userEmail")).to_contain_text(TEST_EMAIL)

        page.fill("#calcA", "12")
        page.select_option("#calcType", "Add")
        page.fill("#calcB", "8")
        page.click("#addCalcBtn")
        expect(page.locator("#message")).to_contain_text("Calculation added! Result: 20")
        expect(page.locator("#calcTableBody")).to_contain_text("20")

        page.locator(".view-btn").first.click()
        expect(page.locator("#readDetails")).to_contain_text("Result: 20")

        page.locator(".edit-btn").first.click()
        page.fill("#editA", "15")
        page.select_option("#editType", "Multiply")
        page.fill("#editB", "3")
        page.click("#saveEditBtn")
        expect(page.locator("#message")).to_contain_text("Calculation updated! Result: 45")
        expect(page.locator("#calcTableBody")).to_contain_text("45")

        page.locator(".delete-btn").first.click()
        expect(page.locator("#message")).to_contain_text("Calculation deleted!")
        browser.close()


def test_calculations_negative():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        page.goto(f"{BASE_URL}/calculations.html")
        expect(page.locator("#authNotice")).to_be_visible()

        page.goto(f"{BASE_URL}/login.html")
        page.fill("#email", TEST_EMAIL)
        page.fill("#password", TEST_PASSWORD)
        page.click("#loginBtn")
        expect(page.locator("#message")).to_contain_text("Login successful!")

        page.goto(f"{BASE_URL}/calculations.html")

        page.fill("#calcA", "abc")
        page.fill("#calcB", "5")
        page.click("#addCalcBtn")
        expect(page.locator("#message")).to_contain_text("Operands A and B must be valid numbers")

        page.fill("#calcA", "10")
        page.select_option("#calcType", "Divide")
        page.fill("#calcB", "0")
        page.click("#addCalcBtn")
        expect(page.locator("#message")).to_contain_text("Division by zero is not allowed")
        browser.close()


def test_advanced_operations_and_stats_e2e():
    """E2E test for Power/Modulus calculations and live summary statistics updates."""
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(f"{BASE_URL}/login.html")
        page.fill("#email", TEST_EMAIL)
        page.fill("#password", TEST_PASSWORD)
        page.click("#loginBtn")
        expect(page.locator("#message")).to_contain_text("Login successful!")

        page.goto(f"{BASE_URL}/calculations.html")

        page.fill("#calcA", "2")
        page.select_option("#calcType", "Power")
        page.fill("#calcB", "6")
        page.click("#addCalcBtn")
        expect(page.locator("#message")).to_contain_text("Calculation added! Result: 64")
        expect(page.locator("#statTotal")).to_have_text("1")
        expect(page.locator("#statMostUsed")).to_have_text("Power")

        page.fill("#calcA", "10")
        page.select_option("#calcType", "Modulus")
        page.fill("#calcB", "3")
        page.click("#addCalcBtn")
        expect(page.locator("#message")).to_contain_text("Calculation added! Result: 1")
        expect(page.locator("#statTotal")).to_have_text("2")

        page.locator(".delete-btn").first.click()
        expect(page.locator("#message")).to_contain_text("Calculation deleted!")
        page.locator(".delete-btn").first.click()
        expect(page.locator("#message")).to_contain_text("Calculation deleted!")
        browser.close()


def test_profile_and_password_change_e2e():
    """E2E test covering registration, profile update, password change, and re-login."""
    flow_email = f"profile_{uuid.uuid4().hex[:8]}@example.com"
    old_pw = "startpass123"
    new_pw = "updatedpass789"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        page.goto(f"{BASE_URL}/register.html")
        page.fill("#email", flow_email)
        page.fill("#password", old_pw)
        page.fill("#confirmPassword", old_pw)
        page.click("#registerBtn")
        expect(page.locator("#message")).to_contain_text("Registration successful!")

        page.goto(f"{BASE_URL}/profile.html")
        expect(page.locator("#profileEmail")).to_have_value(flow_email)

        page.fill("#profileUsername", f"user_{uuid.uuid4().hex[:6]}")
        page.click("#saveProfileBtn")
        expect(page.locator("#message")).to_contain_text("Profile updated successfully!")

        page.fill("#currentPassword", old_pw)
        page.fill("#newPassword", new_pw)
        page.fill("#confirmNewPassword", "mismatch123")
        page.click("#changePasswordBtn")
        expect(page.locator("#message")).to_contain_text("New passwords do not match")

        page.fill("#currentPassword", old_pw)
        page.fill("#newPassword", new_pw)
        page.fill("#confirmNewPassword", new_pw)
        page.click("#changePasswordBtn")
        expect(page.locator("#message")).to_contain_text("Password updated successfully!")

        page.click("#logoutBtn")
        expect(page).to_have_url(f"{BASE_URL}/login.html")

        page.fill("#email", flow_email)
        page.fill("#password", old_pw)
        page.click("#loginBtn")
        expect(page.locator("#message")).to_contain_text("Invalid email or password")

        page.fill("#email", flow_email)
        page.fill("#password", new_pw)
        page.click("#loginBtn")
        expect(page.locator("#message")).to_contain_text("Login successful!")
        browser.close()
