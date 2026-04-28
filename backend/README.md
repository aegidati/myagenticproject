# Backend Service

FastAPI-based backend for the SaaS Platform.

## Architecture

- **domain/**: Domain model (Platform / Studio / Company)
- **application/**: Application services and use cases
- **infrastructure/**: External service integrations
- **adapters/**: Database adapters (PostgreSQL, MongoDB, SQL Server)
- **auth/**: Authentication and RBAC
- **billing/**: Billing logic and trial enforcement
- **delegation/**: Company delegation workflow
- **repositories/**: Repository interfaces (adapter-agnostic)

## Setup

```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

## Test

```bash
pip install -e .[dev]
pytest -q
```

## Database Adapter

The backend is database-agnostic. Configure via `settings.py`:

- PostgreSQL (default)
- MongoDB
- SQL Server

## Multi-Tenant Model

All endpoints respect the 3-level model:
- Platform (SUPERADMIN only)
- Studio (TENANT_OWNER, TENANT_ADMIN, TENANT_MEMBER)
- Company (SUBTENANT_ADMIN, SUBTENANT_MEMBER)

## Authentication

JWT-based authentication with tenant-aware claims:
- `user_id`
- `studio_id`
- `current_company_id`
- `roles`

## Billing Anchor

Studio is the billing anchor. Company can have `billing_mode`:
- STUDIO_PAYS
- COMPANY_PAYS
