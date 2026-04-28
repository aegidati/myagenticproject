# ADR-002: Studio Types (Provider vs Self)

## Status
Accepted

## Context
The system must support:
- studios managing several companies
- companies that do not delegate and self-manage

Creating personal tenants without constraints leads to uncontrolled proliferation.

## Decision
Two types of Studio (Tenant) are defined:

- STUDIO_PROVIDER: manages multiple companies
- STUDIO_SELF: represents a self-managed company

STUDIO_SELF has a strict 1:1 constraint:
- exactly one active company
- no additional companies allowed

## Consequences
- Prevents uncontrolled tenant creation
- Allows autonomous companies without special cases
- Enables clean migration to provider studios
