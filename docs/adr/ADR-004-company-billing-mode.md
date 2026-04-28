# ADR-004: Company Billing Mode

## Status
Accepted

## Context
Studios may want flexibility:
- paying on behalf of companies
- leaving companies financially autonomous

## Decision
Each Company defines a `billing_mode`:

- STUDIO_PAYS
- COMPANY_PAYS

Regardless of billing_mode:
- the Studio remains the technical and contractual root

## Consequences
- Supports reseller and service-provider models
- Supports autonomous companies
- Keeps billing logic centralized
