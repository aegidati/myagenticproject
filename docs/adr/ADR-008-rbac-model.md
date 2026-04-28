# ADR-008: Role-Based Access Control Model

## Status
Accepted

## Context
Strict separation of privileges is required across levels.

## Decision
Roles are defined as:

Platform:
- SUPERADMIN

Studio:
- TENANT_OWNER
- TENANT_ADMIN
- TENANT_MEMBER

Company:
- SUBTENANT_ADMIN
- SUBTENANT_MEMBER

No implicit role inheritance is allowed.

## Consequences
- Predictable authorization behavior
- Security-by-default
- Clean mapping to JWT claims
