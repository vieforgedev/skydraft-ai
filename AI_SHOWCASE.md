# AI-Powered Workflow Story — Solving the Reviewer Bottleneck with JetBrains

> Opt-in submission for the **Best AI-Powered Workflow Story** bonus award (**Cloud9 x JetBrains: Sky's The Limit Hackathon 2026**).
>
> - **Verified IDE:** JetBrains **PyCharm `2026.3.2`** (`build 263.9005.85`) with bundled **JetBrains Air** (`air-plugin`) & shared `.run/` targets.
> - **Live HTTPS Demo:** https://skydraft-ai.onrender.com | **Demo Video:** https://youtu.be/NjQsjA-EMfg

## The Problem: Agents Write Faster Than Humans Can Review
Most hackathon AI demos follow a fragile pattern: paste a huge prompt into a chat window, dump 4,000 lines of unverified code, and hope the live demo does not crash. In competitive esports analytics, that failure mode is fatal—a single hallucinated win rate, an illegal Fearless Draft pick, or a silent `/remake` game corrupting stats immediately destroys coach trust.

## Our JetBrains Workflow: `Trigger -> Plan -> Scoped Execution -> 30s Verifiable Inspection`

We structured **SkyDraft AI** so **PyCharm**, **JetBrains Air**, and **Junie** operate inside hard, machine-checked guardrails:

1. **Machine-Readable Rules Before Code (`AGENTS.md` + `.junie/guidelines.md`):**
   - Locked our architecture boundary up front: `core/` and `server.py` are **100% Python stdlib** (zero runtime dependency drift), `web/app.js` enforces **zero HTML-string XSS sinks**, and GRID live caching stays strictly **in-memory** to comply with GRID Open Access terms.
2. **Plan-First Delivery (`.junie/plans/001-fearless-v2-upgrade.md`):**
   - Every major upgrade (Wilson Score Lower Bound, exact `5!` bipartite role solver, 2026 Feats of Strength macro checks, remake quarantine, serialized SQLite WAL locking) was scoped as a verifiable slice before touching code.
3. **1-Click IDE Execution (`.run/SkyDraft Server.run.xml` & `.run/Pytest Suite.run.xml`):**
   - Shared JetBrains Run Configurations let both human developers and agents inside JetBrains Air run the exact same local server and test harness without manual CLI drift.
4. **30-Second Human Review Handover (`scripts/pre_push_check.py` + `factory/PROOF_30S_LATEST.md`):**
   - Instead of reading thousands of lines blindly, a reviewer verifies every patch in seconds through 5 automated gates:
     - `ruff check .` (lint + security rules `S`)
     - `mypy core/` (strict static typing)
     - `pytest --cov=core --cov-fail-under=80` + `pytest -W error` (zero warnings, `1,000+` adversarial red-team scenarios)
     - Architectural fitness functions (stdlib-only AST check, zero-XSS sink check, clean-room MIT leak check, anti-cheat test check)
     - Live 3-viewport browser layout verification (`1440x900`, `900x1024`, `390x844` — `0px` horizontal overflow, `0` console errors).

## Concrete Bugs Caught by Our Verification-First Loop
1. **Game 5 Catalog Exhaustion Bug:** Our randomized Bo5 Hard Fearless property test immediately caught that 53 catalog champions cannot sustain a 5-game Hard Fearless series (`40 locked + 20 active = 60` minimum) -> expanded catalog to **70 verified pro champions**.
2. **Python 3.13 SQLite Resource Leaks:** Running `pytest -W error` caught unclosed `sqlite3.Connection` handles -> refactored `core/storage.py` with `contextlib.closing` + serialized `threading.Lock` write safety verified under 16 concurrent threads.
3. **GRID `/remake` & Missing-Side Corruption:** Adversarial parser tests caught how `< 180s` remakes and missing `side` fields could silently poison macro stats -> added explicit **Remake & Side-Integrity Quarantine**.
