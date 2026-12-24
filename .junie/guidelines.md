# Junie & JetBrains Air Guidelines — SkyDraft AI

## 1. Repository Layout
- `core/` — 100% Python standard library functional core (`models.py`, `champion_catalog.py`, `fearless_engine.py`, `grid_client.py`, `multi_agent_scout.py`, `storage.py`). Never introduce third-party runtime imports here.
- `server.py` — 100% Python stdlib `ThreadingHTTPServer` with strict CSP, 64 KiB body cap, and JSON/Markdown APIs.
- `web/` — Vanilla HTML/CSS/JS coaching War Room. Strictly use `document.createElement` + `textContent`; never inject HTML strings.
- `tests/` — Unit, property/red-team (`1,000+` scenarios), live loopback HTTP, and architectural fitness suites.

## 2. Verification Contract (Mandatory Before Completing Any Task)
Always run the automated quality gate after modifying code:
```bash
python scripts/pre_push_check.py
python -m pytest -q -W error
```
All checks (`ruff`, `mypy core/`, `pytest --cov=core --cov-fail-under=80`, `-W error`) must pass with zero warnings.

## 3. Domain & Legal Guardrails
- **Hard Fearless Invariant:** Any champion picked in Game `1..k` is permanently illegal in Game `k+1..5` for both sides.
- **GRID Open Access Compliance:** Keep live GRID responses strictly in RAM (`InMemoryGridCache`, TTL only); never build a persistent disk shadow database of raw GRID feeds and never log or commit `GRID_API_KEY`.
- **Remake & Side Quarantine:** Reject games `< 180s`, unfinished games, null players, or missing explicit `side` labels (`BLUE`/`RED`).
- **Zero-Trust Citations:** Every recommendation citation `(series_id, game_number)` must be verified against the immutable loaded dataset index by `SkepticVerifierAgent`.
