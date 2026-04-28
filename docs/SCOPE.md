# Template Scope: Implementation Status

This document clarifies what is **implemented**, **planned**, and **out of scope** in the SaaS template.

---

## ✅ Implemented (Current Version v0.1.0-template)

### Domain Layer
- **3-Level Model**: Platform → Studio → Company (strictly enforced)
- **Domain Value Objects**: PlatformId, StudioId, CompanyId
- **Domain Models**:
  - Platform (governance)
  - Studio (billing anchor, supports PROVIDER and SELF types)
  - Company (operational entity, attached to Studio)
- **Domain Events**: Immutable event types for audit trails

### Persistence & Adapters
- **Repository Interfaces**: Abstract contracts for Company, Studio, DelegationRequest
- **Concrete Adapters**:
  - PostgreSQL (SQLAlchemy with text queries)
  - MongoDB (PyMongo)
  - SQL Server (SQLAlchemy with SQL Server dialect)
- **Runtime Selection**: `build_runtime_from_settings()` uses `settings.database.db_adapter`

### Authentication & RBAC
- **JWT-Based Auth**: Header extraction, claims validation
- **Role-Based Access Control**:
  - SUPERADMIN (Platform scope)
  - TENANT_OWNER, TENANT_ADMIN, TENANT_MEMBER (Studio scope)
  - SUBTENANT_ADMIN, SUBTENANT_MEMBER (Company scope)
- **RequestContext**: Explicit context object passed through request flow

### Company Delegation Workflow
- **API Endpoints**:
  - POST /delegations → request_delegation
  - POST /delegations/{id}/accept → accept_delegation
  - POST /delegations/{id}/reject → reject_delegation
- **Domain Service**: DelegationWorkflowService with transactional guarantees
- **Workflow States**: PENDING → (ACCEPTED | REJECTED)

### Audit & Observability
- **Domain Events**:
  - DelegationRequested (on successful request creation)
  - DelegationAccepted (on acceptance completion)
  - DelegationRejected (on rejection)
  - DelegationRevoked (placeholder for future use)
- **Event Publisher Interface**: AbstractAuditPublisher
- **Publisher Implementations**:
  - NoOpAuditPublisher (silent, production-safe)
  - InMemoryAuditPublisher (testing, observability)
- **Publisher Resilience**: Failures do NOT block business workflow

### Billing Basics
- **Billing Anchor**: Studio (never Company)
- **Company Billing Mode**: STUDIO_PAYS, COMPANY_PAYS
- **Trial Model**: STUDIO_SELF has 1:1 relationship with Company

### Testing & Quality
- **Test Suite**: 108 deterministic tests
- **Test Adapters**: In-memory implementations for isolated unit testing
- **Coverage**: Auth, billing, context, delegation (API + workflow + events), domain models, health
- **Status**: All tests passing ✅

### Documentation
- **ADRs**: ADR-001 through ADR-010 (binding, immutable)
- **Architecture Overview**: docs/architecture/README.md
- **Domain Design**: docs/domain-guard.md
- **Billing Design**: docs/billing.md
- **Delegation Design**: docs/delegation-transfer.md
- **Database Abstraction**: docs/database-adapter.md
- **RBAC Design**: docs/auth-rbac.md
- **Governance**: CONTRIBUTING.md, PR templates, issue templates

---

## ⏳ Not Yet Implemented (Planned for Future Versions)

### API Endpoints (CRUD Operations)
- **Company Management**:
  - POST /companies → create new company
  - GET /companies/:id → retrieve company details
  - PATCH /companies/:id → update company metadata
- **Studio Management**:
  - POST /studios → create new studio
  - GET /studios/:id → retrieve studio details
  - GET /studios/:id/companies → list companies in studio
- **User Management**:
  - POST /users → create user
  - GET /users/:id → get user profile
  - PATCH /users/:id → update user

### Trial Enforcement
- **API Endpoint**: POST /companies/:id/trial/enforce
- **Business Logic**: Already drafted in billing/trial_enforcement.py
- **Status**: Domain logic exists, API integration pending

### Payment & Billing APIs
- **Stripe Integration**: Payment collection for companies with COMPANY_PAYS mode
- **Invoice Generation**: Billing records creation and archival
- **Webhook Handling**: Payment confirmation from payment providers

### Advanced Workflows
- **Delegation Revocation**: Complete the DelegationRevoked event emission
- **Company Onboarding**: Support for ADR-006 onboarding modes
- **Bulk Operations**: Multi-company delegations, bulk transfers

### Frontend Applications
- **Web Frontend** (React): SPA for platform/studio/company management
- **Mobile App** (React Native): Native iOS/Android app
- **Admin Dashboard**: Platform governance UI

### Observability & Monitoring
- **APM Integration**: Application Performance Monitoring (OpenTelemetry, Azure Monitor, DataDog)
- **Event Replay**: CQRS pattern for event sourcing
- **Analytics Pipeline**: Event data aggregation and reporting

---

## 🚫 Out of Scope (Architectural Decisions)

### Authentication & Authorization
- ❌ OAuth2/OIDC provider integration (use external IDP)
- ❌ Multi-factor authentication (MFA) — delegate to IDP
- ❌ SAML support (use external IDP)
- ❌ Custom session management (JWT only)

### Persistence
- ❌ Real-time sync/conflict resolution
- ❌ Custom caching layer (application handles via adapters)
- ❌ Multi-region replication (database feature, not template)
- ❌ Event sourcing/CQRS as mandated pattern (optional, not required)

### UI & Frontend
- ❌ Mobile app styling in backend template
- ❌ Web frontend styling customization
- ❌ UI component library (use existing, e.g., Material UI, shadcn)

### Infrastructure & Deployment
- ❌ Kubernetes manifests (use external tools like Helm)
- ❌ Terraform/Bicep IaC (generate via separate tooling)
- ❌ CI/CD pipeline YAML (implement per project)
- ❌ Docker image optimization (generate Dockerfile per adapter)

### Business Logic Customization
- ❌ Per-tenant customization engines
- ❌ Custom workflow builders
- ❌ Tenant-specific billing algorithms
- ⚠️ Template provides the FRAMEWORK; projects implement specific rules

---

## How to Use This Template

### For a New SaaS Project

1. **Clone** this repository
2. **Choose a database adapter** (default: PostgreSQL)
   - Set `SAAS_DB_ADAPTER=postgresql` (or `mongodb`, `sqlserver`)
   - Set `SAAS_DB_URL=your-connection-string`
3. **Implement your domain models** (extend Company, Studio with your fields)
4. **Extend API endpoints** (build Company/Studio CRUD on top of repository interfaces)
5. **Deploy** to your infrastructure

### For Modifying the Template Itself

- **Never change**: README.md, ADRs, CONTRIBUTING.md (binding governance)
- **Create issues** for new features (link to ADRs or propose new ADRs)
- **Use Copilot agents** for implementation (ADR-010, CONTRIBUTING.md)
- **Maintain test suite** at 100% pass rate

---

## Future Roadmap

### v0.2.0 (Planned)
- Trial enforcement API endpoint
- Company/Studio CRUD endpoints
- User management endpoints
- Frontend components (React stubs)

### v0.3.0 (Planned)
- Payment provider integration (Stripe)
- Invoice generation & archival
- Analytics pipeline
- Observability integration (OpenTelemetry)

### v1.0.0 (Production Release)
- Full test coverage (100%)
- Security audit complete
- Performance benchmarks documented
- SLA/uptime guarantees for template design

---

## How to Request Changes

1. **Create an Issue** with type "scaffold" or "tooling"
2. **Propose an ADR** if it's an architectural change
3. **Link to existing ADRs** to justify the change
4. **Assign to Copilot agent** (see .copilot/agents.json)
5. **Submit PR** with compliance checklist completed

See CONTRIBUTING.md for details.

---

## Questions?

Refer to:
- **Architecture**: docs/architecture/README.md, ADRs in docs/adr/
- **Persistence**: docs/database-adapter.md
- **Billing**: docs/billing.md
- **RBAC**: docs/auth-rbac.md
- **Delegation**: docs/delegation-transfer.md
- **Governance**: CONTRIBUTING.md
