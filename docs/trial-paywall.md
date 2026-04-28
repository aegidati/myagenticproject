You are implementing trial and plan enforcement.

Trial limits:
- max 3 companies per Studio
- max 2 Studio users
- max 2 users per Company
- counts must include active + invited

Rules:
- Enforcement happens BEFORE mutations
- Violations return explicit PAYWALL errors
- No silent truncation or auto-approval

Trial logic is independent from billing provider logic.
``
