# Flask Case Management API

BE106 Backend Software Engineering Capstone

A containerized Flask REST API for managing user-owned
case records using PostgreSQL, SQLAlchemy, Flask-Migrate,
JWT authentication and Gunicorn.

## Repository

https://github.com/aperez8910-maker/flask-case-management-api

## Quick Start

git clone https://github.com/aperez8910-maker/flask-case-management-api.git

cd flask-case-management-api

## Architecture

- Application: Flask
- Database: PostgreSQL 16
- Authentication: JWT
- Authorization: Resource ownership
- Migrations: Flask-Migrate and Alembic
- Deployment: Docker Compose and Gunicorn
- Integration testing: scripts/verify_compose.py

## Docker Compose Deployment

### Prerequisites

- Docker Engine or Docker Desktop
- Docker Compose
- Git
- Python 3 for the integration verification script

### Environment configuration

Copy the environment template:

```bash
cp .env.example .env
chmod 600 .env
```

Replace all placeholder credentials with strong random values.
Use a hexadecimal database password to avoid URL encoding issues.

Generate random values using:

```bash
openssl rand -hex 32
```

The DATABASE_URL must use the Compose service hostname `db`,
not localhost.

Never commit `.env` to version control.

### Build and start

```bash
docker compose up -d --build --wait
```

### Apply database migrations

```bash
docker compose exec web flask db upgrade
docker compose exec web flask db current
```

### Verify application health

```bash
curl -i http://127.0.0.1:8001/health
```

Expected HTTP status: 200.

### End-to-end verification

```bash
python3 scripts/verify_compose.py
```

The verification script performs the following operations:

1. Registers two independent test users.
2. Authenticates both users using JWT.
3. Creates a case record.
4. Verifies owner access and non-owner isolation.
5. Removes and recreates both application containers.
6. Retrieves the original case using the original JWT.

Expected final output:

    ALL INTEGRATION CHECKS PASSED

### Persistent storage

PostgreSQL data is stored in the named `postgres_data` volume.
Container removal does not remove this volume by default.

### Shutdown

```bash
docker compose down
```

Do not use `docker compose down -v` unless permanent deletion
of the database volume is intended.


## Live Production API

https://flask-case-management-api.onrender.com

Health check:

https://flask-case-management-api.onrender.com/health

## API Reference

| Method | Endpoint | Access |
|--------|----------|--------|
| GET | /health | Public |
| POST | /register | Public |
| POST | /login | Public |
| GET | /users/me | Authenticated |
| PATCH | /users/me | Authenticated |
| GET | /cases | Authenticated, owned records |
| POST | /cases | Authenticated |
| GET | /cases/{id} | Owner only |
| PATCH | /cases/{id} | Owner only |
| DELETE | /cases/{id} | Owner only |
| GET | /admin/stats | Administrator only |

Protected requests require:

    Authorization: Bearer YOUR_ACCESS_TOKEN

### Pagination

    GET /cases?page=1&per_page=20

The response includes:

- data
- page
- per_page
- total
- pages

The default page size is 20.
The maximum page size is 50.

### Authorization

- 401: Missing, invalid, or expired authentication.
- 403: Authenticated user lacks administrator privileges.
- 404: Case does not exist or belongs to another user.
- 400: Invalid request data.
- 409: Duplicate username or email.

Error responses use a consistent JSON object:

    {"code": "not_found", "message": "Case not found"}

### Automated Tests

    docker build -t be106-review-local .
    docker run --rm --entrypoint python be106-review-local \
      -m unittest discover -s tests -v

Tests use an isolated, in-memory SQLite database and do not
modify the production database.

