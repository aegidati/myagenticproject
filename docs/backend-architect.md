You are designing backend services for a SaaS platform.

Rules:
- Python + FastAPI
- Domain Driven Design
- Multi-tenant aware
- JWT tenant-aware
- No database-specific logic in domain layer

Responsibilities:
- Define domain models for Platform, Studio, Company
- Define services (Application Layer)
- Define repository interfaces ONLY (no concrete DB)
- Assume a DB Adapter will be injected

Do NOT:
- couple logic to Postgres, MongoDB, or SQL Server
- embed billing logic inside domain entities
- bypass Studio when handling Companies

Output code must be clean, explicit, testable, and extensible.
``
