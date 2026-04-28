# ADR-005: Trial and Soft Paywall Enforcement

## Status
Accepted

## Context
Trial abuse must be prevented while keeping onboarding friction low.

## Decision
Trial plans enforce limits at Studio level:

- max 3 companies
- max 2 studio users
- max 2 users per company

Slot counting includes:
- active users
- invited users

## Consequences
- Prevents invitation-based abuse
- Enforces limits before mutation
- Keeps trial logic billing-provider independent
