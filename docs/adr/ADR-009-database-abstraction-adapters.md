# ADR-009: Database Abstraction via Adapters

## Status
Accepted

## Context
Different projects require different databases.

## Decision
The domain MUST be database-agnostic.

Repositories are defined as interfaces.
Concrete adapters implement:
- PostgreSQL
- MongoDB
- SQL Server

## Consequences
- Domain isolation from persistence
- Easier project reuse
- Infrastructure flexibility
