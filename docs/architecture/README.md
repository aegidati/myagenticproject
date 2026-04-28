# Architecture Overview

## Monorepo Structure

The SaaS Platform is organized as a monorepo with clear separation of concerns:

### Backend (`backend/`)
- **Language**: Python
- **Framework**: FastAPI
- **Architecture**: Domain-Driven Design
- **Layers**:
  - `domain/`: Pure business logic (Platform / Studio / Company)
  - `application/`: Use cases and orchestration
  - `infrastructure/`: External integrations
  - `adapters/`: Database implementations (PostgreSQL, MongoDB, SQL Server)
  - `auth/`: JWT and RBAC
  - `billing/`: Studio-anchored billing and trial
  - `delegation/`: Company transfer workflow
  - `repositories/`: Repository interfaces (DB-agnostic)

### Web Frontend (`web/`)
- **Framework**: React
- **Type**: SPA
- **Features**: Multi-tenant context, JWT auth, Studio/Company switching

### Mobile App (`mobile/`)
- **Framework**: React Native
- **Same domain model**: Platform / Studio / Company
- **Same authentication**: JWT with tenant awareness

### Shared Packages (`packages/`)
- `shared-types/`: TypeScript types (Platform, Studio, Company, RBAC, etc.)
- `api-client/`: HTTP client with multi-tenant headers
- `ui-kit/`: Shared React components
- `auth-shared/`: JWT parsing and validation utilities

## Three-Level Domain Model

All code MUST respect this hierarchy:

```
Platform (SUPERADMIN)
  └── Studio (TENANT_OWNER, TENANT_ADMIN, TENANT_MEMBER)
        └── Company (SUBTENANT_ADMIN, SUBTENANT_MEMBER)
```

### Key Rules (from ADRs)

1. **ADR-001**: Exactly 3 levels, no additions
2. **ADR-002**: Studio types are STUDIO_PROVIDER (multi-company) or STUDIO_SELF (1:1 with company)
3. **ADR-003**: Billing anchor is ALWAYS Studio
4. **ADR-004**: Company billing_mode can be STUDIO_PAYS or COMPANY_PAYS
5. **ADR-005**: Trial limits: 3 companies, 2 studio users, 2 company users (active + invited)
6. **ADR-006**: Company onboarding via Activation Code or VAT + Fiscal Code
7. **ADR-007**: Company delegation requires explicit request and acceptance
8. **ADR-008**: RBAC with no implicit inheritance
9. **ADR-009**: Database adapters provide abstraction (PostgreSQL, MongoDB, SQL Server)
10. **ADR-010**: Copilot agents are guided by README.md and .copilot/agents.json

## Authentication & Authorization

- **JWT Token Structure**:
  - `user_id`: User identifier
  - `studio_id`: Current Studio context
  - `current_company_id`: Optional current Company context
  - `roles`: Array of assigned roles

- **RBAC Levels**:
  - **Platform**: SUPERADMIN
  - **Studio**: TENANT_OWNER, TENANT_ADMIN, TENANT_MEMBER
  - **Company**: SUBTENANT_ADMIN, SUBTENANT_MEMBER

- **No Implicit Access**: Studio users do NOT automatically access Company resources

## Database Abstraction

- **Repository Interfaces**: Defined in `backend/repositories/`
- **Adapters**: Implemented in `backend/adapters/`
- **Supported Backends**:
  - PostgreSQL (default)
  - MongoDB
  - SQL Server

The domain layer is completely DB-agnostic.

## Billing Architecture

- **Anchor**: Studio is the billing contract holder
- **Company Mode**: Each company can be STUDIO_PAYS or COMPANY_PAYS
- **Trial Enforcement**: Soft paywall with explicit slot counting

## Next Steps

See individual READMEs:
- [Backend](../backend/README.md)
- [Web](../web/README.md)
- [Mobile](../mobile/README.md)
