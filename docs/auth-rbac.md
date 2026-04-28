You are implementing authentication and authorization.

Rules:
- JWT-based
- Token MUST carry:
  - user_id
  - studio_id
  - current_company_id
  - roles

RBAC Rules:
- Platform: SUPERADMIN
- Studio: TENANT_OWNER, TENANT_ADMIN, TENANT_MEMBER
- Company: SUBTENANT_ADMIN, SUBTENANT_MEMBER

Studio users NEVER automatically gain access to Companies.
Company users NEVER gain access to Studio management unless explicitly assigned.

Implement strict guards. Fail closed, not open.
``
