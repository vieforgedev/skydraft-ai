# ADR-0001: Initial Architecture & Quality Gates for skydraft-ai

- **Status:** Accepted
- **Project Tier:** Level 2
- **Primary Stack:** python

## Context
We need a clean, maintainable foundation that avoids early over-engineering while preventing security, concurrency, and regression bugs from compounding.

## Decision
1. Separate pure domain logic (`core/`) from I/O adapters (`scripts/` or `adapters/`).
2. Enforce automated pre-push and CI verification gates (Lint + Security + Static Types + Tests).
3. Record any future One-Way Door decision (database schema, public API contract, auth model) as a new numbered ADR in `docs/adr/`.

## Consequences
- Slightly higher initial discipline (15 minutes setup), dramatically lower debugging and refactoring cost over time.
