# Junie & JetBrains Air Guidelines — SkyDraft AI (v5.0)

## 1. Repository Layout
- `core/` — 100% Python standard library functional core (`models.py`, `champion_catalog.py`, `fearless_engine.py`, `grid_client.py`, `zstd_reader.py`, `calibrated_winprob.py`, `multi_agent_scout.py`, `ten_player_engine.py`, `storage.py`). Never introduce third-party runtime imports here.
- `server.py` — Hardened 100% Python stdlib `HardenedThreadingHTTPServer` with Slowloris socket timeout (`10s`), strict CSP/HSTS/Permissions-Policy headers, 64 KiB body cap, `/health` & `/api/health`, and JSON/Markdown APIs.
- `web/` — Vanilla HTML/CSS/JS Hextech War Room with WCAG 2.1 AA keyboard navigation & pure SVG visualizers (`Reliability Curve`, `Summoner's Rift Spatial Jungle Heatmap`, `6-Axis Radar`). Strictly use `document.createElement`, `textContent`, and `createElementNS`; never inject HTML strings.
- `tests/` — Unit, parametrized numerical oracles, metamorphic & fuzz stress suite (`2,550+` deterministic scenarios), live loopback HTTP chaos, and architectural clean-room fitness checks.

## 2. Verification Contract (Mandatory Before Completing Any Task)
Always run the automated quality gate after modifying code:
```bash
python scripts/pre_push_check.py
python -m pytest -q -W error --cov=core --cov-fail-under=80
python scripts/verify_ui_3viewports.py
```
All checks (`ruff`, `mypy core/`, `pytest --cov=core --cov-fail-under=80`, `-W error`, AST Mutation Score `>= 85%`, and 3-viewport `0px` overflow) must pass with zero warnings.

## 3. Domain & Legal Guardrails
- **Hard Fearless Invariant:** Any champion picked in Game `1..k` is permanently illegal in Game `k+1..5` for both sides.
- **GRID Open Access & Starter Repo Compliance:** Never commit raw `.zst`, `.jsonl`, `series.csv`, or `series_id` extracts to this MIT repo. Keep live GRID responses strictly in RAM (TTL SWR cache); only MIT-safe aggregate weights, CV metrics, and aggregate spatial heatmaps belong in `core/calibrated_model.json`.
- **Zero Fabricated Telemetry:** Unstreamed matches must keep missing macro metrics strictly `None / N/A` until streamed on demand via `core/zstd_reader.py`.
- **Remake & Side Quarantine:** Reject games `< 180s`, unfinished games, null players, or missing explicit `side` labels (`BLUE`/`RED`).
- **Zero-Trust Citations:** Every recommendation citation `(series_id, game_number)` must be verified against the immutable loaded dataset index by `SkepticVerifierAgent`.
