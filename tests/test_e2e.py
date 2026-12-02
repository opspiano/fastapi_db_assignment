import subprocess
import sys
import time
import urllib.request
import uuid
import pytest
from playwright.sync_api import sync_playwright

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
        message.wait_for(state="visible")
        assert "Registration successful!" in message.inner_text()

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
        message.wait_for(state="visible")
        assert "Login successful!" in message.inner_text()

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
        message.wait_for(state="visible")
        assert "Password must be at least 6 characters" in message.inner_text()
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
        message.wait_for(state="visible")
        assert "Invalid email or password" in message.inner_text()
        browser.close()
