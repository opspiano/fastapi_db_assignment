# FastAPI Calculator & User Management Application (Final Project)

Full-stack FastAPI web application featuring JWT authentication, bcrypt password hashing, user-scoped calculation BREAD (Browse, Read, Edit, Add, Delete) operations, advanced operations (`Power`, `Modulus`), real-time calculation usage statistics, a user profile and password change interface, Alembic database migrations, automated unit/integration/Playwright E2E tests, and CI/CD deployment to Docker Hub.

## Docker Hub Repository

- https://hub.docker.com/r/opspiano/fastapi_calculator

## Key Features

- **JWT Authentication (`/register`, `/login`, `/users/me`)**: Stateless Bearer token authentication with Pydantic validation and bcrypt password hashing.
- **Full Calculation BREAD (`/calculations`, `/calculations/{id}`)**: User-owned creation, browsing, single-record inspection, editing, and deletion across `Add`, `Sub`, `Multiply`, `Divide`, `Power`, and `Modulus`.
- **Calculation Usage Statistics (`/calculations/stats`)**: Live metrics showing total calculations, average operands, average result, and most frequently used operation.
- **User Profile & Password Management (`PUT /users/me`, `POST /users/change-password`)**: Authenticated profile updates with uniqueness checks and secure password rotation.
- **Database Migrations (`alembic`)**: Versioned SQLAlchemy schema management.

## How to Run the Application Locally

1. Start PostgreSQL and the FastAPI container using Docker Compose:

    docker-compose up --build -d

2. Open the web interfaces in your browser:
   - Registration Page: `http://localhost:8000/register.html`
   - Login Page: `http://localhost:8000/login.html`
   - Calculations BREAD & Stats Page: `http://localhost:8000/calculations.html`
   - User Profile & Password Change Page: `http://localhost:8000/profile.html`
   - OpenAPI Documentation: `http://localhost:8000/docs`

## How to Run Database Migrations (Alembic)

1. Apply existing migrations to the database:

    DATABASE_URL=postgresql://user:password@localhost:5432/fastapi_db alembic upgrade head

2. Generate a new migration after modifying SQLAlchemy models:

    DATABASE_URL=postgresql://user:password@localhost:5432/fastapi_db alembic revision --autogenerate -m "Describe schema change"

## How to Run Tests Locally

1. Install Python dependencies and Playwright Chromium:

    pip install -r requirements.txt
    playwright install chromium

2. Ensure PostgreSQL and the FastAPI server are running (`docker-compose up -d`), then execute the full unit, integration, and E2E test suite:

    DATABASE_URL=postgresql://user:password@localhost:5432/fastapi_db pytest -v
