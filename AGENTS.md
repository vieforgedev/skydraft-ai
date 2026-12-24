# AGENTS.md — SkyDraft AI (Public MIT Repository)

## Mission
Build **SkyDraft AI**, a Category 2 (League of Legends) Fearless Draft War Room & Evidence-Locked Macro Scouting platform for the **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026**.

## Architecture Boundaries
- `core/`: 100% Python standard library functional core (`models.py`, `champion_catalog.py`, `fearless_engine.py`, `grid_client.py`, `multi_agent_scout.py`, `storage.py`). Zero third-party runtime dependencies.
- `server.py`: 100% Python stdlib `ThreadingHTTPServer` with strict security headers, 64 KiB body cap, and REST endpoints.
- `web/`: XSS-safe vanilla HTML/CSS/JS coaching War Room (zero `innerHTML`, zero emoji icons, responsive 375px–1440px).
- `data/sample_grid_series.json`: Clean-room synthetic GRID-schema dataset for instant offline demos when `GRID_API_KEY` is unset.

## Mandatory Quality Commands
- Full pre-push gate (`ruff` + `mypy` + `pytest --cov=core --cov-fail-under=80`):
  `python scripts/pre_push_check.py`
- Run tests directly:
  `python -m pytest -q`
- Run server locally:
  `python server.py --host 127.0.0.1 --port 8099`

## Non-Negotiable Locks
1. **Zero Fabricated Telemetry:** Never label offline sample data as `GRID_LIVE`; every scouting recommendation must pass `SkepticVerifierAgent` legality and `(series_id, game_number)` citation verification.
2. **Hard Fearless Enforcement:** Previously picked champions in a series are permanently locked out from subsequent games in `HARD_FEARLESS` mode.
3. **XSS & Secret Hygiene:** Never use `innerHTML` in `web/app.js`; never commit `.env`, API keys, or local machine paths.
4. **Honest Testing:** Never add `assert True`, skipped tests, or `xfail` workarounds to bypass failures.
