# SkyDraft AI — Hextech Fearless Draft War Room & 10-Player Scouting (v3.0)

> **Category 2 Submission (League of Legends — Macro Scouting & Draft Management)** for **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026** (+ opt-in **Best AI-Powered Workflow Story**).
>
> - **Live HTTPS Demo:** https://skydraft-ai.onrender.com
> - **Public Demo Video (< 2 min):** https://youtu.be/9M1hXwO-xdE
> - **AI-Powered Workflow Story:** [AI_SHOWCASE.md](AI_SHOWCASE.md)

SkyDraft AI replaces pre-match spreadsheet chaos with an **evidence-locked, zero-hallucination Bo3/Bo5 Fearless Draft War Room** engineered in 100% Python standard library and vanilla web technologies, built with **JetBrains PyCharm / JetBrains Air / Junie** guardrails and zero third-party runtime dependencies.

## Key Capabilities

1. **Deterministic Bo3 / Bo5 Fearless Draft Engine (`core/fearless_engine.py`)**
   - Enforces the exact 20-step LoL Tournament Draft sequence (`BAN_1 -> PICK_1 -> BAN_2 -> PICK_2`) across a 70-champion pro catalog (verified across full 5-game Hard Fearless Bo5 series).
   - Supports **Hard Fearless**, **Soft Fearless**, and **Standard** rules, Blue/Red **Side Swap**, and a pure side-effect-free **What-If Pool Shrinkage Simulator**.
2. **3-Agent Evidence-Locked Scouting Council (`core/multi_agent_scout.py`)**
   - **Agent 1 (`PoolScoutAgent`):** Uses **Wilson Score Lower Bound** (`z=1.645`) to defeat small-sample win-rate traps (`1-0 = 100%`), solves **Exact Maximum-Weight Bipartite Role Assignment (`5! = 120` permutations)** for **Flex Ambiguity Count**, computes **Remaining Draft Equity**, and warns against **Game 1 Flex Opportunity Cost**.
   - **Agent 2 (`MacroTempoAgent`):** Tracks modern **2026 Pro Meta** metrics (**Feats of Strength Rate** `>= 2/3` of First Blood / First Tower / Early Epics, Voidgrubs, Dragons, Gold Diff @15, Blue/Red side splits) and flags passive comps risking 20m Atakhan control.
   - **Agent 3 (`SkepticVerifierAgent`):** Zero-Trust gatekeeper that rejects any Fearless-illegal candidate and audits every `(series_id, game_number)` citation against an immutable dataset index.
3. **Official Cloud9 × GRID Data Starter (`STL_DATA_DIR`) + Live GraphQL + Verified Offline Fallback (`core/grid_client.py`)**
   - Automatically detects Cloud9's official [`stl-hackathon-2026-grid-starter`](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter) clone placed next to this repository (`STL_DATA_DIR`, loading **728+ real 2025–2026 LCK/LEC/LTA/LCS LoL series including 142 Cloud9 Kia games** while quarantining invalid sessions and NEVER committing raw GRID files into git).
   - Also supports live GRID GraphQL (`Central Data` + `Series State`) via RAM-only SWR single-flight cache when `GRID_API_KEY` is set, plus a 100% synthetic clean-room sample dataset (`data/sample_grid_series.json`) for instant zero-setup web demos.
4. **v3.0 10-Player Conditional Engine & Dynamic Search-Space Pruning (`core/ten_player_engine.py`)**
   - **Active 10-Player Roster Conditioning:** Tracks all 10 starters (5 Blue + 5 Red) live—editable mid-draft—evaluating each locked champion against that specific player's verified comfort pool (`SIGNATURE` / `COMFORT` / `OFF-POOL`).
   - **5-Factor Transparent Logistic Win Probability:** Recomputes live win odds after every pick (e.g., 3 Blue vs 4 Red = 7/10 locked) across Locked Player Mastery, Comp Balance & Synergy, Direct Matchup Counters, Open Roster Pool Equity, and 2026 Feats/Side Prior.
   - **Live Vulnerability Scanner & Search-Space Pruning Funnel:** Exposes real-time enemy flaws (`FULL_AD_RISK`, `NO_FRONTLINE`, `IMMOBILE_CARRY_EXPOSED`, `DASH_HEAVY_EXPOSED`, `ROLE_CHOKEPOINT_PINCH`) and prunes the 70-champion space down to high-leverage exploit picks/bans.
   - **League of Legends Hextech 3-Column Stage UI:** Symmetrical Blue/Center/Red broadcast layout with 30s stage clock, 6-axis SVG Comp Radar, Jungle Pathing & Win Condition Blueprint, AI Enemy Auto-Draft mode, keyboard hotkeys (`/`, `Enter`, `Ctrl+Z`), and runtime Riot Data Dragon portraits with offline Hextech SVG fallbacks.
5. **Cloud9 Next-Level Coaching Outputs (`core/multi_agent_scout.py`, `web/`)**
   - **Live Draft Win-Rate Impact Meter:** Real-time Blue vs Red win probability bar + `+X.X% WR` delta on every recommended pick/ban.
   - **Game 1–2 vs Game 3–5 Fearless Shift & "How to Win" Insights:** Quantifies opponent early-series vs deep-Fearless performance shifts with data-backed counter strategies.
   - **1-Click Provenance Drill-Down & Markdown Briefing Export (`.md`):** Click any `GRID[...]` badge to inspect the verified match ledger, or download a Markdown coaching dossier in 1 click.
   - **Serialized SQLite WAL + SHA-256 Audit Chain:** Thread-safe concurrent writes (`threading.Lock` + `busy_timeout=5000`) with tamper detection.

## Quick Start (Under 15 Seconds)

```bash
# 1. Run the War Room server (100% Python stdlib — zero pip install needed!)
python server.py --host 127.0.0.1 --port 8099

# 2. Open in browser:
# http://127.0.0.1:8099
```

To enable live GRID GraphQL data:

```bash
cp .env.example .env
# Export GRID_API_KEY=<your_grid_open_access_key> in your environment, then click "Sync GRID"
```

## JetBrains Tooling & Best AI-Powered Workflow Story

This repository commits shared JetBrains configurations and agentic workflow evidence:
- **`.run/SkyDraft Server.run.xml`** & **`.run/Pytest Suite.run.xml`** — 1-click PyCharm / JetBrains Air launch targets.
- **`.junie/guidelines.md`** & **`.junie/plans/001-fearless-v2-upgrade.md`** — native Junie rules & structured delivery plan.
- **[`AI_SHOWCASE.md`](AI_SHOWCASE.md)** & **[`docs/JETBRAINS_WORKFLOW_STORY.md`](docs/JETBRAINS_WORKFLOW_STORY.md)** — full workflow story focused on solving the *Reviewer Bottleneck*.

## Verification & Quality Gates

```bash
python scripts/pre_push_check.py
python -m pytest -q -W error
```

## License & Legal Notice

Codebase released under the [MIT License](LICENSE). No Riot Games image assets are bundled or redistributed in this repository; champion portraits load dynamically from Riot Data Dragon CDN at runtime with built-in Hextech SVG fallbacks.

> SkyDraft AI isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
