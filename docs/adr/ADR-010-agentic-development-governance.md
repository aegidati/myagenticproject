# ADR-010: Agentic Development Governance

## Status
Accepted

## Context
AI-assisted development requires strong constraints to prevent architectural drift.

## Decision
GitHub Copilot MUST be guided by:
- README.md as source of truth
- .copilot/agents.json as enforcement layer

Agents are not allowed to redesign the system.

## Consequences
- Reproducible architecture
- Consistent AI output
- Long-term maintainability
