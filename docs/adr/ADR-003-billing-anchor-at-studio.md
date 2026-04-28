# ADR-003: Billing Anchor at Studio Level

## Status
Accepted

## Context
Billing must remain predictable, auditable and scalable.
Billing at company level only causes fragmentation.

## Decision
Billing SHALL always be anchored to the Studio (Tenant).

Even when:
- Studio is STUDIO_SELF
- Studio coincides with a single company

The Studio remains the billing contract holder.

## Consequences
- Simplified billing logic
- Unified subscription management
- No billing logic leaks into domain entities
