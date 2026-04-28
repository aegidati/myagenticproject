# ADR-001: Three-Level Domain Model (Platform / Studio / Company)

## Status
Accepted

## Context
The platform must support SaaS B2B multi-tenant scenarios with:
- professional studios managing multiple companies
- companies that operate autonomously without delegating to a studio
- strict governance and billing control

Previous designs caused ambiguity between "tenant", "organization" and "company" concepts.

## Decision
The system SHALL implement EXACTLY three domain levels:

1. Platform
2. Studio (Tenant)
3. Company (Sub-Tenant)

No additional hierarchy levels are allowed.

Each level has a distinct responsibility:
- Platform: global governance
- Studio: billing and management unit
- Company: operational business entity

## Consequences
- All implementations must respect this hierarchy.
- No orphan companies are allowed.
- All system logic must pass through Studio context.
