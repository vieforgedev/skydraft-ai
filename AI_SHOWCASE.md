# AI-Powered Workflow Story — Closing the Reviewer Bottleneck & Oracle Gap with JetBrains

> Opt-in submission for the **Best AI-Powered Workflow Story** bonus award (**Cloud9 x JetBrains: Sky's The Limit Hackathon 2026**).
>
> - **Verified IDE:** JetBrains **PyCharm `2026.3.2`** (`build 263.9005.85`) with bundled **JetBrains Air** (`air-plugin`), `.junie/` guardrails, and committed `.run/` targets.
> - **Live HTTPS Demo:** https://skydraft-ai.onrender.com | **Demo Video (1080p Public, Kokoro-82M Apache 2.0):** https://youtu.be/ENTGEsS-0ZE

## The Problem: Agents Write Code Faster Than Humans Can Verify — And High Coverage Still Hides Bugs
Most hackathon AI demos follow a fragile pattern: paste a giant prompt, accept 4,000 lines of code, see `90%` line coverage pass, and hope nothing silently breaks in front of coaches. In professional League of Legends analytics, silent statistical or state-machine defects are fatal: a single leaked training feature, an illegal Fearless Draft pick, a silent `/remake` game, or a flipped win-probability sign immediately destroys coaching trust.

## Our JetBrains Verification-First Workflow: `Guidelines -> Plan -> Scoped Execution -> Mutation-Hardened Proof`

We structured **SkyDraft AI v5.0** so **PyCharm**, **JetBrains Air**, and **Junie** operate inside hard, machine-checked guardrails:

1. **Machine-Readable Contracts Before Code (`AGENTS.md` + `.junie/guidelines.md`):**
   - Locked our architecture boundary up front: `core/` and `server.py` are **100% Python stdlib** (enforced by AST import checks), `web/app.js` enforces **zero HTML-string XSS sinks**, raw GRID feeds are never committed to Git, and unstreamed macro fields stay strictly `None / N/A` (zero fabricated telemetry).
2. **Plan-First Incremental Slices (`.junie/plans/001-fearless-v2-upgrade.md` & `.junie/plans/002-v5-mutation-and-spatial.md`):**
   - Every architectural leap — from Wilson Score Lower Bound and exact `5!` bipartite matching (v2.0) through 173-champion `.jsonl.zst` streaming and Empirical Bayes + L2 calibration (v4.0) to Murphy Brier reliability curves, Summoner's Rift spatial jungle heatmaps, and 2,550+ scenario mutation hardening (v5.0) — was scoped as an independently verifiable slice before touching source files.
3. **1-Click IDE Parity (`.run/SkyDraft Server.run.xml` & `.run/Pytest Suite.run.xml`):**
   - Shared JetBrains Run Configurations let both human reviewers and agents inside PyCharm / JetBrains Air launch the exact same server and test harness with zero CLI drift.
4. **30-Second Evidence-Backed Review (`scripts/pre_push_check.py` + `factory/PROOF_30S_LATEST.md`):**
   - Every patch clears 6 automated gates before shipping:
     - `ruff check .` (lint + Bandit security rules `S` — **0 issues**)
     - `mypy core/` (strict static typing across all **10 core modules** — **0 errors**)
     - `pytest -W error --cov=core --cov-fail-under=80` (**61/61 tests**, **92.34% coverage**, **2,550+ deterministic adversarial, metamorphic, fuzz & HTTP chaos scenarios**, zero warnings)
     - **AST Mutation Testing** (`core/calibrated_winprob.py`, `core/fearless_engine.py`, `core/zstd_reader.py`, `core/multi_agent_scout.py`, `core/ten_player_engine.py` — **96.1% mutation score, 73/76 mutants killed**) + **100/100 test-suite hygiene**
     - Architectural & clean-room fitness suite (100% stdlib AST verification, zero XSS sinks, zero raw GRID `.zst`/CSV files, zero secret/path leaks)
     - Live 3-viewport headless Playwright verification (`1440x900`, `900x1024`, `390x844` — `0px` horizontal overflow, `0` console/page/HTTP errors, live SVG verification).

## Concrete Real-World Bugs Caught & Killed by This Loop (Before-and-After Proof)

1. **The "91% Coverage / 35% Mutation" Oracle Gap Illusion:**
   - *Before:* At v4.0, all 31 unit/red-team tests passed with `91.16%` line coverage. Running AST mutation testing exposed a shocking blind spot: **only `35.1%` of mutants were killed** in `calibrated_winprob`, `fearless_engine`, and `zstd_reader` (`50.0%` in `multi_agent_scout` and `ten_player_engine`) — flipping synergy/counter centering from `eb_wr - 0.5` to `eb_wr + 0.5`, wiping all prior tables, or flipping `series_score()` across side swaps still passed every test!
   - *After:* Built `tests/test_v5_2500_scenarios_and_mutation_killers.py` (parametrized numerical oracles, metamorphic side-symmetry/monotonicity checks, side-swap series score assertions, and 300 zstd bomb/fuzz payloads). **AST Mutation Score jumped from `42.9%` (`33/77`) to `96.1%` (`73/76`) — `100%` killed on `calibrated_winprob`, `fearless_engine`, and `ten_player_engine`!**
2. **In-Fold Target Leakage in Win-Probability Calibration:**
   - *Before:* Initial 5-Fold CV produced `AUC 0.6521` and overconfident calibration `ECE 0.1771` because training features read each game's own outcome.
   - *After:* Enforced strict **Leave-One-Out (LOO)** subtraction inside training folds and tuned L2 Ridge regularization (`lambda=25.0`) -> **5-Fold Brier `0.2183`**, **AUC `0.7034`**, **ECE `0.0151`** (**6.5x better calibrated** than hand-tuned v3.0), and **Murphy Brier Reliability `0.0003`** (virtually zero calibration error!).
3. **Renamed Organization Alias Drift (`Team Liquid` vs `Team Liquid Alienware`):**
   - *Before:* Normalizing 2025–2026 GRID feeds by `team_id` silently renamed `Team Liquid` to `Team Liquid Alienware`, breaking team lookups in live HTTP verification.
   - *After:* Added canonical alias-group resolution across `multi_agent_scout.py`, `calibrated_winprob.py`, and `ten_player_engine.py`, verified by 300 alias-invariance tests.
4. **Python 3.13 Unclosed Socket & SQLite Resource Leaks + Zstd Bomb Edge Cases:**
   - *Before:* Running `pytest -W error` caught unclosed `sqlite3.Connection` handles and unclosed `HTTPError` sockets; code audit caught missing `JSONDecodeError` parity and missing per-line decompression-bomb caps in `core/zstd_reader.py`.
   - *After:* Refactored `core/storage.py` with `contextlib.closing` + serialized WAL locking, hardened `core/zstd_reader.py` with a unified `16 MiB` line-capped decoder and clean subprocess `terminate()`, and hardened `server.py` with `HardenedThreadingHTTPServer` (`10s` Slowloris socket timeout).
