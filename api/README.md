# HUEY API

University Workforce & Community Service Platform — Backend

## Stack

- **Framework:** FastAPI (Python 3.12)
- **Database:** PostgreSQL 16
- **Cache/Queue:** Redis 7
- **File Storage:** MinIO (S3-compatible)
- **Proxy:** Nginx
- **Background Tasks:** Celery
- **Containerization:** Docker Compose

## Quick Start

### 1. Clone and configure

```bash
cd C:\Projects\huey\huey-api
copy .env.example .env
```

### 2. Start all services

```bash
docker compose up --build
```

This starts 7 containers: Nginx (port 80), FastAPI, PostgreSQL, Redis, MinIO (console on port 9001), Celery worker, and Celery beat.

### 3. Run database migrations

```bash
docker compose exec api alembic upgrade head
```

### 4. Verify

- **API Health:** http://localhost/api/v1/health
- **API Docs:** http://localhost/docs
- **MinIO Console:** http://localhost:9001

### 5. Stop

```bash
docker compose down          # Stop containers (keep data)
docker compose down -v       # Stop and delete data volumes
```

## Common Commands

```bash
# Create a new migration after model changes
docker compose exec api alembic revision --autogenerate -m "description"

# Apply migrations
docker compose exec api alembic upgrade head

# Roll back one migration
docker compose exec api alembic downgrade -1

# View logs
docker compose logs -f api

# Run tests
docker compose exec api pytest

# Lint
docker compose exec api ruff check .
```

## Environment Variables

See `.env.example` for all configuration options with descriptions.
