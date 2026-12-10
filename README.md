# Flask Case Management API

## Setup

This project is a Flask REST API for managing case
records using an application factory, SQLAlchemy,
Flask-Migrate, and modular blueprints.

Clone the repository once it has been published:

    git clone https://github.com/aperez8910-maker/flask-case-management-api.git
    cd flask-case-management-api

Create and activate a virtual environment:

    python3 -m venv .venv
    source .venv/bin/activate

Install the pinned dependencies:

    python -m pip install -r requirements.txt

Verify dependency integrity:

    python -m pip check

Start the development server:

    flask --app wsgi:app run

Verify the registered cases endpoint:

    curl http://127.0.0.1:5000/cases/

Expected response:

    {"message":"Cases blueprint initialized"}

## Environment variables

The current application uses SQLite for local development
with the database URI sqlite:///dev.db.

The following environment variables are planned for
configuration management:

| Variable | Purpose |
| --- | --- |
| FLASK_CONFIG | Select development, testing, or production |
| DATABASE_URL | Override the development database connection |
| SECRET_KEY | Application security key |
| JWT_SECRET_KEY | JWT signing key |

Environment-based configuration is not yet implemented.

Once implemented, .env.example will document the required
variables without exposing real credentials.

Never commit .env files, credentials, or local databases
to version control.

## Migrations

SQLAlchemy and Flask-Migrate are initialized inside
the application factory.

No database models or migration revisions have been
created yet.

Once models are implemented, initialize the migration
repository once:

    flask --app wsgi:app db init

Generate a migration revision:

    flask --app wsgi:app db migrate -m "Create initial database schema"

Review the generated migration before applying it:

    flask --app wsgi:app db upgrade

Migration revisions should be committed to Git.
Local database files should not be tracked.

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

