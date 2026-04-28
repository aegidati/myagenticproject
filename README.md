# 🚀 SaaS Project Template – Platform / Studio / Company

## Obiettivo del template

Questo repository definisce l’**architettura standard e riusabile** per la realizzazione di applicazioni **SaaS B2B multi‑tenant**, basate su tre livelli organizzativi ben definiti:

1. **Piattaforma**
2. **Studio (Tenant)**
3. **Azienda (Sub‑Tenant)**

L’obiettivo è costruire **un’unica infrastruttura solida**, replicabile su più progetti, così da concentrarsi esclusivamente sullo **scope funzionale** dei singoli prodotti.

Il template è **opinionated**: tutte le decisioni architetturali sono esplicite, documentate e non ambigue.

---

## Quick Start

1. apri il repository in VS Code
2. esegui il bootstrap completo (fail-fast + validazione import Python + smoke test backend):
  - `powershell -ExecutionPolicy Bypass -File ./scripts/bootstrap-dev.ps1 -RunBackendSmokeTest`
3. scegli uno dei comandi di avvio:

- `pnpm run start:backend` avvia solo il backend su `http://127.0.0.1:8000`
- `pnpm run start:web` avvia solo il frontend web
- `pnpm run dev:all` avvia backend e web insieme
- `pnpm run typecheck` esegue il typecheck centralizzato di `web + packages/*`
- `pnpm run build:types` compila i package TypeScript condivisi in `packages/*`
- `pnpm run bootstrap:web` esegue bootstrap + avvio immediato del frontend web
- `pnpm run bootstrap:all` esegue bootstrap + avvio backend e web

4. ricarica la finestra di VS Code se Pylance o TypeScript non aggiornano subito i diagnostics

Lo script esegue automaticamente:

- creazione (o riuso validato) di `backend/.venv`
- aggiornamento di `pip`
- installazione di `backend/requirements.txt`
- installazione di `backend` in editable mode con dipendenze `dev`
- `pip check` per verifica consistenza dipendenze
- validazione import dei moduli Python essenziali (`fastapi`, `uvicorn`, `pydantic`, `pydantic_settings`, `pytest`, `pymongo`, `jose`)
- smoke test backend su `tests/test_health.py` (se richiesto con `-RunBackendSmokeTest`)
- installazione delle dipendenze Node del workspace `web + packages/*`

### Comportamento fail-fast

Il bootstrap è **fail-fast**: termina immediatamente con exit code `1` se uno step fallisce (Python, pip install, import validation, smoke test, pnpm install).

Questo evita lo scenario “bootstrap completato ma import rossi in Problems”.

### Opzioni utili

- salta bootstrap Python:
  - `powershell -ExecutionPolicy Bypass -File ./scripts/bootstrap-dev.ps1 -SkipPythonInstall`
- salta bootstrap Node:
  - `powershell -ExecutionPolicy Bypass -File ./scripts/bootstrap-dev.ps1 -SkipNodeInstall`
- includi anche il mobile nel bootstrap Node:
  - `powershell -ExecutionPolicy Bypass -File ./scripts/bootstrap-dev.ps1 -IncludeMobile`
- esegui bootstrap completo + mobile + smoke test:
  - `powershell -ExecutionPolicy Bypass -File ./scripts/bootstrap-dev.ps1 -IncludeMobile -RunBackendSmokeTest`

Il pacchetto `mobile` non e incluso nel bootstrap Node di default per evitare che dipendenze React Native legacy blocchino l'avvio rapido del template.

Se pnpm segnala build scripts bloccati dopo il bootstrap, approvali una volta dalla root del repository con:

- `pnpm approve-builds`

---

## Stack tecnico (invariabile)

### Backend
- Linguaggio: **Python**
- Framework consigliato: **FastAPI**
- Architettura: Domain‑Driven + Service Oriented
- Multi‑tenant nativo

### Frontend Web
- **React**
- SPA enterprise‑grade
- Autenticazione JWT tenant‑aware

### Mobile App
- **React Native**
- Stesso modello di dominio del frontend web
- Stesso backend API

### Database (astratto tramite wrapper)
Il database **non è vincolato**.

Il sistema utilizza un **Database Abstraction Layer (DB Adapter)** che consente di scegliere, per ogni progetto o deployment:

- PostgreSQL
- MongoDB
- SQL Server

Il dominio applicativo **non conosce il database**, ma interagisce solo tramite **repository interface**.

---

## Modello concettuale a 3 livelli (non negoziabile)

### 1️⃣ Piattaforma
- Super‑admin
- Governa:
  - Studi (Tenant)
  - Piani di pricing
  - Billing provider
  - Policy globali
  - Audit e sicurezza

### 2️⃣ Studio (Tenant)
- Unità **fatturabile**
- Centro di gestione
- Può essere di due tipi:
  - `STUDIO_PROVIDER`: studio/consulente che gestisce più aziende
  - `STUDIO_SELF`: studio che coincide con una singola azienda (autogestione)

### 3️⃣ Azienda (Sub‑Tenant)
- Entità operativa reale
- Identificata **sempre** da:
  - Partita IVA
  - Codice Fiscale
- Contiene i dati di dominio del business

---

## Studio Self vs Studio Provider

### STUDIO_SELF
- Creato automaticamente quando un’azienda non esiste e non delega a uno studio
- **Vincolo 1:1**: uno STUDIO_SELF può avere **una sola azienda**
- Utilizzato per aziende che si autogestiscono

### STUDIO_PROVIDER
- Studio professionale / consulente / operatore
- Può gestire **più aziende**
- È il modello multi‑azienda standard

Questo meccanismo evita la proliferazione incontrollata di tenant personali.

---

## Regole di Billing (decisione definitiva)

### Regola base
**Il billing è sempre ancorato allo STUDIO (TENANT).**

Anche quando:
- lo studio coincide con l’azienda (`STUDIO_SELF`)

### Billing Mode per Azienda (Sub‑Tenant)

Ogni azienda espone un `billing_mode`:

- `STUDIO_PAYS`
- `COMPANY_PAYS`

#### STUDIO_PAYS
- Lo studio paga per conto dell’azienda
- Il costo è incluso nel piano studio
- Modello tipico degli studi professionali

#### COMPANY_PAYS
- L’azienda paga direttamente
- Lo studio resta gestore tecnico
- Il contratto tecnico resta **comunque sullo studio**

Nel caso di STUDIO_SELF, lo studio e l’azienda coincidono.

---

## Pricing Model dello Studio

Il pricing è **sempre definito a livello di STUDIO**.

### Modello consigliato

- Canone studio
- Numero di aziende incluse
- Costo per azienda aggiuntiva

Esempi:
- Studio base con 3 aziende incluse
- Aziende extra a costo incrementale
- Limiti utenti configurabili per piano

---

## Piano Trial e Soft Paywall

### Trial
- Durata: 15 / 30 giorni
- Limiti:
  - max 3 aziende
  - max 2 utenti studio
  - max 2 utenti per azienda

### Regola fondamentale
Gli slot contano **`active + invited`**.

Questo evita abusi tramite inviti pendenti.

---

## Onboarding Azienda

### Modalità 1 – Codice di Attivazione
- Codice inviato da:
  - Superadmin piattaforma
  - Admin studio
- Il codice definisce:
  - Ambito (studio / azienda)
  - Ruolo
- Associazione immediata

### Modalità 2 – Partita IVA + Codice Fiscale

#### Azienda esistente
- Creazione richiesta di abbinamento
- Notifica agli admin
- Approvazione o rifiuto esplicito

#### Azienda non esistente
- Creazione automatica di:
  - STUDIO_SELF
  - AZIENDA (sub‑tenant)
- L’utente diventa:
  - TENANT_OWNER
  - SUBTENANT_ADMIN

---

## Delega da Azienda a Studio Provider

Un’azienda può delegare la gestione a uno studio provider.

### Flusso
1. Richiesta di delega
2. Accettazione esplicita dallo studio
3. Trasferimento dell’azienda sotto il nuovo studio

### Migrazione utenti (decisione definitiva)
Tutti gli utenti dello STUDIO_SELF diventano automaticamente:
- `SUBTENANT_ADMIN`
- `SUBTENANT_MEMBER`

Non diventano utenti studio del provider.

### Cleanup
Lo STUDIO_SELF senza aziende viene:
- archiviato automaticamente
- eventuale subscription chiusa

---

## RBAC – Ruoli

### Piattaforma
- SUPERADMIN

### Studio
- TENANT_OWNER
- TENANT_ADMIN
- TENANT_MEMBER

### Azienda
- SUBTENANT_ADMIN
- SUBTENANT_MEMBER

---

## Linee guida architetturali

- Il dominio non conosce il database
- Il billing non influenza il dominio
- L’infrastruttura è riusabile
- Ogni progetto modifica solo lo scope funzionale
- Tutte le decisioni sono esplicite e versionabili

---

## Scopo finale del template

Questo template consente di:
- avviare nuovi progetti SaaS in poche ore
- eliminare ambiguità architetturali
- usare Copilot e agenti AI in modo coerente
- scalare su più prodotti mantenendo governance e qualità

Questo repository rappresenta la **fondazione tecnica e di dominio** per tutti i progetti futuri.
``
