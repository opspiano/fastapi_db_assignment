# FastAPI Calculator Project (Module 13)

FastAPI application featuring JWT-based user registration and login endpoints, front-end HTML/JS pages with client-side validation, Playwright E2E tests, and automated CI/CD deployment to Docker Hub.

## Docker Hub Repository

- https://hub.docker.com/r/opspiano/fastapi_calculator

## How to Run the Application and Front-End Locally

1. Start PostgreSQL and the FastAPI server with Docker Compose:

    docker-compose up --build -d

2. Open the front-end pages in your browser:
   - Registration Page: `http://localhost:8000/register.html`
   - Login Page: `http://localhost:8000/login.html`
   - OpenAPI Docs: `http://localhost:8000/docs`

## How to Run Playwright E2E Tests Locally

1. Install dependencies and Playwright Chromium browser:

    pip install -r requirements.txt
    playwright install chromium

2. Ensure the database and server are running (`docker-compose up -d`), then run:

    DATABASE_URL=postgresql://user:password@localhost:5432/fastapi_db pytest tests/test_e2e.py -v
