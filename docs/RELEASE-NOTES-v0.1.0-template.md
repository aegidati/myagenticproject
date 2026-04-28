# Release Notes - v0.1.0-template

Data: 27 aprile 2026  
Repository: saas-project-template

## Stato rilascio

Versione template consolidata e pronta all'uso.

- Stato: READY
- Branch: main
- Test backend: 108/108 passati
- Startup app: OK (8 route, 1 middleware)

## Contenuto della release

### Delegation Workflow (Issue 10-11)
- Workflow dominio completo: request, accept, reject.
- API FastAPI per deleghe:
  - POST /delegations
  - POST /delegations/{id}/accept
  - POST /delegations/{id}/reject
- Mapping errori HTTP deterministico.

### Persistence Adapters (Issue 12)
- Adapter concreti introdotti per:
  - PostgreSQL
  - MongoDB
  - SQL Server
- Selezione adapter runtime via configurazione (`settings.database.db_adapter`).

### Audit & Observability Boundaries (Issue 13)
- Eventi dominio immutabili:
  - DelegationRequested
  - DelegationAccepted
  - DelegationRejected
  - DelegationRevoked (placeholder)
- Publisher astratto (`AbstractAuditPublisher`) e implementazioni:
  - `NoOpAuditPublisher`
  - `InMemoryAuditPublisher`
- Emissione eventi non bloccante (fallimenti publisher non interrompono il workflow).

## Documentazione di consolidamento

Aggiunti i seguenti artefatti:
- `docs/TEMPLATE-READY-REVIEW.md`
- `docs/SCOPE.md`
- `docs/DEPLOYMENT.md`
- `docs/RELEASE-NOTES-v0.1.0-template.md`

## Compatibilita e governance

- Nessuna modifica a README.md o ADR (vincoli rispettati).
- Allineamento al modello a 3 livelli: Platform -> Studio -> Company.
- Governance repository conforme a CONTRIBUTING.md e template PR/Issue.

## Note operative

- Il file non tracciato `backend/pytest_results.txt` non fa parte della release.
- Tag previsto per questa release: `v0.1.0-template`.
