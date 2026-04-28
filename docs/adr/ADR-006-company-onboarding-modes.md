# ADR-006: Company Onboarding Modes

## Status
Accepted

## Context
Companies may join the system:
- via invitation
- by self-registration

## Decision
Two onboarding modes are supported:

1. Activation Code
   - issued by Platform or Studio
   - defines scope and role
   - immediate association

2. VAT + Fiscal Code
   - if company exists: approval required
   - if company does not exist:
     - create STUDIO_SELF
     - create Company
     - user becomes TENANT_OWNER and SUBTENANT_ADMIN

## Consequences
- Supports secure self-service onboarding
- Preserves governance and approval workflows
