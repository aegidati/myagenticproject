# Contributing Guide – Copilot‑Driven Workflow

## Scopo di questo documento

Questo repository utilizza **GitHub Copilot in modalità Agent** come parte integrante del processo di sviluppo.

Lo scopo di questo documento è:
- spiegare **come** contribuire correttamente
- chiarire **quando** e **come** usare Copilot
- garantire **coerenza architetturale e governance**
- evitare derive non controllate nel tempo

Questo non è un repository open‑source generico, ma un **template SaaS enterprise‑grade**.

---

## Fonti di verità (ordine di precedenza)

In questo repository valgono le seguenti regole di precedenza:

1. **Architecture Decision Records (ADR)** – `docs/adr/`
2. **README.md**
3. **.copilot/agents.json**
4. Codice

Il codice **non può contraddire** README o ADR accettati.

---

## Ruolo di GitHub Copilot

GitHub Copilot è utilizzato come **coding agent disciplinato**, non come autopilota.

Copilot:
- implementa task chiaramente definiti
- rispetta i vincoli architetturali
- opera solo se esplicitamente invocato

Copilot **non decide l'architettura**  
Copilot **non interpreta liberamente le Issue**

---

## Quando Copilot viene utilizzato

Copilot opera **solo** quando:

- il repository è aperto in **VS Code**
- Copilot Chat è in **Agent mode**
- viene dato un comando esplicito (es. `Implement Issue #X`)

Le Issue **da sole** non attivano Copilot.

---

## Issue‑Driven Development (obbligatorio)

Ogni attività di sviluppo **deve partire da una Issue**.

### Regole per le Issue

- Ogni Issue deve avere:
  - uno **scopo chiaro**
  - uno **scope esplicito**
  - dei **vincoli**
  - dei **non‑obiettivi**
- Le Issue destinate a Copilot devono avere la label:
  - `copilot`

Le Issue vaghe o generiche **non vengono implementate**.

---

## Flusso operativo standard

### 1️⃣ Creazione della Issue
La Issue viene creata su GitHub utilizzando un template strutturato.

### 2️⃣ Apertura del repository in VS Code
Il contributore apre il repository localmente.

### 3️⃣ Avvio Copilot in Agent mode
Copilot Chat → modalità **Agent**.

### 4️⃣ Comando unico e standard
Il comando da usare è sempre:

Implement Issue #<numero>

Copilot userà:
- README.md
- ADR
- agents.json

come vincoli non negoziabili.

### 5️⃣ Output
Copilot deve:
- creare commit coerenti
- aprire una **Pull Request**
- NON committare direttamente su `main`

---

## Regole sulle Pull Request

Ogni Pull Request deve:

- fare riferimento a una Issue (`Fixes #X`)
- rispettare tutti gli ADR
- non introdurre decisioni architetturali implicite

Pull Request che:
- introducono business logic fuori scope
- modificano struttura senza Issue
- violano ADR

verranno chiuse.

---

## Cosa Copilot PUÒ fare

Copilot può:
- generare scaffold
- sistemare tooling
- configurare ambienti
- implementare feature richieste da Issue
- creare test
- migliorare developer experience

---

## Cosa Copilot NON PUÒ fare

Copilot non può:
- cambiare il modello a 3 livelli
- introdurre nuovi livelli gerarchici
- aggirare Studio come billing anchor
- modificare ADR esistenti
- introdurre logica non richiesta dall'Issue

Se una modifica architetturale è necessaria, serve **un nuovo ADR**.

---

## Uso degli ADR

- Gli ADR documentano decisioni **già prese**
- Non vanno riscritti retroattivamente
- Le modifiche architetturali richiedono un **nuovo ADR**
- Gli ADR esistenti sono vincolanti

---

## Responsabilità del contributore

Chi contribuisce (umano o AI):
- è responsabile del rispetto delle regole
- deve fermarsi in caso di ambiguità
- deve chiarire tramite Issue prima di procedere

Il silenzio **non autorizza** decisioni implicite.

---

## Filosofia del repository

- Architettura stabile
- Governata tramite documenti
- AI sotto controllo
- Sviluppo ripetibile
- Scalabilità nel tempo

Questo repository è una **fondazione**, non un esperimento.

---

## Sintesi finale

- Le Issue guidano il lavoro
- Copilot implementa, non decide
- Gli ADR vincolano tutti
- Le Pull Request sono l'unico punto di integrazione
- La governance è parte del codice

Seguire questo flusso è **obbligatorio** per mantenere la qualità del template.
