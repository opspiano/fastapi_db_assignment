# FastAPI Calculator & User Management Application (Final Project)

Full-stack FastAPI web application featuring JWT authentication, bcrypt password hashing, user-scoped calculation BREAD (Browse, Read, Edit, Add, Delete) operations, advanced operations (`Power`, `Modulus`), real-time calculation usage statistics, a user profile and password change interface, Alembic database migrations, automated unit/integration/Playwright E2E tests, and CI/CD deployment to Docker Hub.

## Docker Hub Repository

- https://hub.docker.com/r/opspiano/fastapi_calculator

## Architecture & Key Features

- **JWT Authentication & Security (`/register`, `/login`, `/users/me`)**: Stateless Bearer token authentication configured via environment variables (`SECRET_KEY`, `DATABASE_URL`), bcrypt password hashing, Pydantic schema validation, and user-level ownership checks (`403 Forbidden` on cross-user access).
- **Full Calculation BREAD (`/calculations`, `/calculations/{id}`)**: User-owned creation, browsing, single-record inspection, `PUT`/`PATCH` editing, and deletion across `Add`, `Sub`, `Multiply`, `Divide`, `Power`, and `Modulus`.
- **Calculation Usage Statistics (`/calculations/stats`)**: Real-time summary metrics showing total calculations, average operands, average result, and most frequently used operation.
- **User Profile & Password Management (`PUT /users/me`, `POST /users/change-password`)**: Authenticated profile updates with duplicate checks and secure password rotation.
- **Database Migrations (`alembic`)**: Versioned SQLAlchemy schema migrations executed automatically in CI before testing.

## API Endpoints Overview

| Method | Endpoint | Auth Required | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/register` | No | Register a new user and return a signed JWT |
| `POST` | `/login` | No | Authenticate credentials and return a signed JWT |
| `GET` | `/users/me` | Yes | Retrieve current user profile |
| `PUT` | `/users/me` | Yes | Update username and/or email |
| `POST` | `/users/change-password` | Yes | Verify current password and update password hash |
| `GET` | `/calculations` | Yes | Browse all calculations owned by the current user |
| `POST` | `/calculations` | Yes | Create a new calculation (`Add`, `Sub`, `Multiply`, `Divide`, `Power`, `Modulus`) |
| `GET` | `/calculations/stats` | Yes | Retrieve aggregated calculation usage statistics |
| `GET` | `/calculations/{id}` | Yes | Read details of a specific calculation |
| `PUT` / `PATCH` | `/calculations/{id}` | Yes | Update operands or operation type of a calculation |
| `DELETE` | `/calculations/{id}` | Yes | Delete a specific calculation |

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

1. Apply migrations to the database:

    DATABASE_URL=postgresql://user:password@localhost:5432/fastapi_db alembic upgrade head

2. Create a new migration after modifying SQLAlchemy models:

    DATABASE_URL=postgresql://user:password@localhost:5432/fastapi_db alembic revision --autogenerate -m "Describe schema change"

## How to Run Tests & Coverage Locally

1. Install Python dependencies and Playwright Chromium:

    pip install -r requirements.txt
    playwright install chromium

2. Ensure PostgreSQL and the FastAPI server are running (`docker-compose up -d`), then run all unit, integration, and E2E tests:

    DATABASE_URL=postgresql://user:password@localhost:5432/fastapi_db pytest --cov=app --cov-report=term-missing -v
