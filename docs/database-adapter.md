You are implementing the Database Abstraction Layer.

Your task:
- Define repository INTERFACES used by the domain
- Implement adapters for:
  - PostgreSQL
  - MongoDB
  - SQL Server

Rules:
- Domain layer must be DB-agnostic
- Repositories expose identical method signatures
- Transactions must be handled in adapters
- No business logic inside adapters

Adapters MUST:
- support multi-tenant isolation
- support Company transfer between Studios
- support active + invited slot counting
``
