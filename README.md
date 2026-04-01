# AP Invoice Processing

Automated Accounts Payable invoice processing: email ingestion → OCR → AI extraction → matching → validation → approval → ERP posting.

## Quick Start

```bash
# 1. Copy env file and configure
cp .env.example .env

# 2. Start all services
docker compose up -d

# 3. Run database migrations
docker compose exec api alembic upgrade head

# 4. Seed development data
docker compose exec api python -m scripts.seed_dev_data

# 5. Open API docs
open http://localhost:8000/docs
```

## Services

| Service   | URL                        | Purpose                        |
|-----------|----------------------------|--------------------------------|
| API       | http://localhost:8000      | FastAPI REST API + Swagger UI  |
| Flower    | http://localhost:5555      | Celery task monitoring         |
| Mailhog   | http://localhost:8025      | Local email capture (dev)      |
| Postgres  | localhost:5432             | Primary database               |
| Redis     | localhost:6379             | Celery broker + result backend |

## Dev Login Credentials (after seeding)

| Email                | Password    | Role             |
|----------------------|-------------|------------------|
| admin@ap.local       | password123 | ADMIN            |
| clerk@ap.local       | password123 | AP_CLERK         |
| manager@ap.local     | password123 | FINANCE_MANAGER  |
| approver@ap.local    | password123 | APPROVER         |

## Architecture

```
Email / Upload / API
        │
        ▼
  [Celery Worker]
  email_ingestion ──► ocr_processing ──► ai_matching ──► validation
                                                              │
                                           ┌──────────────────┘
                                           ▼
                                   approval_workflow ──► erp_sync
```

### Invoice Status Machine

```
RECEIVED → OCR_PROCESSING → PENDING_MATCH → PENDING_VALIDATION
                                                    │
                             ┌──────────────────────┤
                             ▼                      ▼
                       PENDING_REVIEW        PENDING_APPROVAL
                             │                      │
                             └──────────┬───────────┘
                                        ▼
                               APPROVED / REJECTED
                                        │
                                        ▼
                                  SYNCED_TO_ERP
```

## Running Tests

```bash
pip install -e ".[dev]" aiosqlite
pytest tests/ -v
```

## Project Structure

```
app/
├── core/          # Config, DB, security, dependencies, exceptions
├── models/        # SQLAlchemy ORM models
├── schemas/       # Pydantic request/response schemas
├── api/           # FastAPI routers (thin — delegate to services)
├── services/      # Business logic (invoice, vendor, approval, ERP sync)
├── workers/       # Celery tasks (pipeline steps)
└── integrations/  # External clients (IMAP, OCR, AI, S3, ERP)
migrations/        # Alembic migration files
scripts/           # Dev utilities (seed data)
tests/             # pytest test suite
```

## Key Configuration

| Variable                    | Default      | Description                          |
|-----------------------------|--------------|--------------------------------------|
| `OCR_PROVIDER`              | `tesseract`  | `tesseract` or `textract`            |
| `AI_PROVIDER`               | `anthropic`  | `anthropic` or `openai`              |
| `STORAGE_BACKEND`           | `local`      | `local` or `s3`                      |
| `ERP_SYNC_ENABLED`          | `false`      | Enable live ERP posting              |
| `APPROVAL_TOLERANCE_PCT`    | `5.0`        | PO match tolerance percentage        |
| `HIGH_VALUE_THRESHOLD`      | `10000.0`    | Amount requiring escalated approval  |
| `STP_CONFIDENCE_THRESHOLD`  | `0.95`       | Straight-through processing cutoff   |
| `APPROVAL_SLA_HOURS`        | `48`         | Hours before approval escalates      |
