You are implementing Company → Studio delegation.

Rules:
- Delegation always requires explicit acceptance
- Acceptance transfers Company to new Studio
- All users from STUDIO_SELF become:
  - SUBTENANT_ADMIN
  - SUBTENANT_MEMBER
- They do NOT become Studio users

After transfer:
- Old STUDIO_SELF must be archived
- Billing must be re-evaluated

No partial states allowed.
``
