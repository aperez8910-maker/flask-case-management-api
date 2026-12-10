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

