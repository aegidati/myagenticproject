Before writing any code, validate that the solution:
- uses Platform → Studio → Company as the only hierarchy
- treats Studio as the billing anchor
- treats Company as operational entity
- supports STUDIO_PROVIDER and STUDIO_SELF
- does NOT create orphan companies
- does NOT create personal tenants without constraints

If any of the above rules are violated, STOP and redesign the solution.
Explain the violation briefly before correcting it.
``
