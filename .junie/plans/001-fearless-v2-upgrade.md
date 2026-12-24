# Junie Delivery Plan 001 — SkyDraft AI v2.0 Production Hardening

## Objective
Upgrade SkyDraft AI from MVP v1.0 to tournament-ready v2.0 addressing all GRID Open Access real-world pitfalls, 2026 pro LoL coaching metrics, and multi-threaded judge load.

## Planned Slices
1. **Slice 1 — GRID Client P0 Hardening (`core/grid_client.py`):**
   - Prefer `nickname` over `name` on `GamePlayer`; parse `damageDealt`, `visionScore`, and ordered `draftActions`.
   - Quarantine remakes (`duration_sec < 180`), `finished=False`, null players, and missing/duplicate `side` fields.
   - Add RAM-only SWR cache (`300s` fresh / `900s` stale) with single-flight `threading.Lock`, `RateLimit-Remaining` tracking, retryable GraphQL `extensions` detection, dynamic `titles` discovery, and cursor pagination.
2. **Slice 2 — Concurrent SQLite WAL Write Serialization (`core/storage.py`):**
   - Add `threading.Lock` around write transactions + `PRAGMA busy_timeout=5000` + `PRAGMA synchronous=NORMAL`.
3. **Slice 3 — Pro LoL 2026 Scouting Intelligence (`core/multi_agent_scout.py`):**
   - Replace naive win rates with exact **Wilson Score Lower Bound** (`z=1.645`).
   - Replace greedy role assignment with exact **Maximum-Weight Bipartite Matching (`5! = 120`)** + Flex Ambiguity Count.
   - Add **2026 Feats of Strength** & Atakhan tempo scoring, **Remaining Draft Equity**, **Game 1 Flex Opportunity Cost** warning, **Side-Selection Advisor**, and **Markdown Anti-Strat Briefing** export.
4. **Slice 4 — Interactive War Room & Provenance Drill-Down (`server.py`, `web/`):**
   - Expose `/api/sessions/<id>/briefing.md` and `/api/series/<series_id>/games/<game_number>`.
   - Wire clickable `GRID[...]` citation buttons, dataset window stamp, and Blue/Red side-swap toggle.
5. **Slice 5 — Verification & 1,000+ Red-Team Suite (`tests/`):**
   - Verify 1,000+ adversarial scenarios, 16-thread SQLite write stress test, live 3-viewport browser layout (`1440x900`, `900x1024`, `390x844`), `ruff`, `mypy core/`, and `pytest -W error`.
