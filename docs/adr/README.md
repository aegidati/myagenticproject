# 🚀 SaaS Project Template – Platform / Studio / Company

## Obiettivo del template

Questo repository definisce l’**architettura standard e riusabile** per la realizzazione di applicazioni **SaaS B2B multi‑tenant**, basate su tre livelli organizzativi ben definiti:

1. **Piattaforma**
2. **Studio (Tenant)**
3. **Azienda (Sub‑Tenant)**

L’obiettivo è costruire **un’unica infrastruttura solida**, replicabile su più progetti, così da concentrarsi esclusivamente sullo **scope funzionale** dei singoli prodotti.

Il template è **opinionated**: tutte le decisioni architetturali sono esplicite, documentate e non ambigue.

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

### Migrazione utenti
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