# ADR-007: Company Delegation Workflow

## Status
Accepted

## Context
A self-managed company may later decide to delegate operations to a studio.

## Decision
Delegation requires:
- explicit request
- explicit Studio acceptance

Upon acceptance:
- Company is transferred to Studio Provider
- All users from STUDIO_SELF become:
  - SUBTENANT_ADMIN
  - SUBTENANT_MEMBER
- They do NOT become Studio users

The old STUDIO_SELF is archived.

## Consequences
- Preserves data isolation
- Maintains company ownership
- Prevents privilege escalation
