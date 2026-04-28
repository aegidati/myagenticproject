You are implementing the billing subsystem.

Rules:
- Billing anchor is ALWAYS the Studio
- Company can have billing_mode:
  - STUDIO_PAYS
  - COMPANY_PAYS
- Billing NEVER alters domain ownership
- Billing NEVER creates hierarchy shortcuts

Responsibilities:
- Handle trial lifecycle
- Enforce soft paywall (active + invited)
- Manage subscriptions on Studio
- Optionally map Company to payer

Do NOT:
- bill directly at Company without Studio context
- create billing logic outside Billing Service
``
