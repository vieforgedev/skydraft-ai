# Junie Delivery Plan 002 — SkyDraft AI v5.0 Calibration Proof, Spatial Heatmaps & 2,550+ Mutation-Hardened Verification

## Objective
Close every technical, statistical, and verification gap uncovered after v4.0 by auditing SkyDraft AI with 0-token AST mutation testing (`ast_mutation_runner.py`), test-health auditing (`audit_test_suite.py`), and 6-wave saturated post-v4.0 research.

## Planned Slices
1. **Slice 1 — Zero-Leakage Calibration Proof & Spatial Jungle Heatmaps (`core/calibrated_model.json`, `core/calibrated_winprob.py`):**
   - Benchmark Exponential Temporal Patch Decay (`half_life_days` grid) jointly against 5-Fold Out-of-Sample CV (`1,697` games) and 2026 Time-Split Holdout (`340` latest games); select optimal L2 regularization (`lambda=25.0`, **Brier `0.2183`**, **ECE `0.0151`**, **Murphy Reliability `0.0003`**, **Brier Skill Score `+12.4%`**).
   - Stream all 745 official `.jsonl.zst` LoL feeds offline in RAM (zero disk extraction) to aggregate **3,560 real early-game (`1:15–10:00`) jungler `{x, y}` coordinates** into MIT-safe team/jungler/pro-baseline spatial hotspot maps (`[0..14870] x [0..14980]`) and empirical `G1..G5` Fearless side win rates.
2. **Slice 2 — Pure-SVG Visual Explainability & WCAG 2.1 AA (`core/ten_player_engine.py`, `web/`):**
   - Render an interactive pure-SVG **Calibration Reliability Curve** (`v5.0 Calibrated` vs `v3.0 Hand-Tuned` vs ideal `y = x` diagonal) with Murphy 3-Part Brier Decomposition.
   - Render side-by-side pure-SVG **Summoner's Rift Spatial Jungle Pathing Heatmaps** (zero Riot copyrighted map images) plus **Game 1–5 Fearless Pinch Meter** and 1,697-game aggregate macro banners for public Render deployments.
   - Add WCAG 2.1 AA keyboard accessibility (`Skip to main War Room`, `:focus-visible` Hextech Cyan rings, `aria-live="polite"`).
3. **Slice 3 — Production Hardening (`core/zstd_reader.py`, `server.py`):**
   - Unify JSONL stream decoding across all 3 zstd backends with consistent `JSONDecodeError` recovery, 16 MiB per-line decompression-bomb cap, and clean `proc.terminate()` cleanup on early generator close.
   - Subclass `ThreadingHTTPServer` as `HardenedThreadingHTTPServer` with `10s` client socket timeout (Slowloris defense), `HSTS`, `Permissions-Policy`, and `/api/health` alias.
4. **Slice 4 — 2,550+ Deterministic Scenarios & AST Mutation Closure (`tests/test_v5_2500_scenarios_and_mutation_killers.py`):**
   - Add 1,500+ new metamorphic, Expectimax rollout, zstd fuzzing, C9 28-player What-If swap, and HTTP chaos scenarios (total **`2,550+` scenarios** across 12 families).
   - Add `@pytest.mark.parametrize` boundary & numerical oracles to drive `audit_test_suite` to **`100/100`** and close the Oracle Gap (`Coverage − Mutation Score`) across all 5 core engines (`>= 85%` AST Mutation Score).
5. **Slice 5 — Bonus Story Refresh, Gallery Proof & Live Deployment (`AI_SHOWCASE.md`, `README.md`, `factory/`, GitHub, Render):**
   - Fix broken private video link in `AI_SHOWCASE.md`, document concrete bugs caught (LOO target leakage, renamed-team alias drift, Python 3.13 socket/SQLite warnings, 44 surviving AST mutants), refresh PyCharm IDE screenshot, redeploy Render HTTPS, and verify live endpoints.
