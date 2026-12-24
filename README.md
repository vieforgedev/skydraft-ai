# SkyDraft AI — Calibrated Hextech Fearless Draft War Room (v4.0)

> **Category 2 Submission (League of Legends — Macro Scouting & Draft Management)** for **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026** (+ opt-in **Best AI-Powered Workflow Story**).
>
> - **Live HTTPS Demo:** https://skydraft-ai.onrender.com
> - **Public Demo Video (< 2 min):** https://youtu.be/ZqwDFugSvP4 *(v4.0 Full HD 1080p studio walkthrough, 1:36)*
> - **AI-Powered Workflow Story:** [AI_SHOWCASE.md](AI_SHOWCASE.md)

SkyDraft AI replaces pre-match spreadsheet chaos with an **evidence-locked, zero-hallucination Bo3/Bo5 Fearless Draft War Room** engineered in **100% Python standard library** and vanilla web technologies, built with **JetBrains PyCharm / JetBrains Air / Junie** guardrails and zero third-party runtime dependencies.

## What's New in v4.0

1. **Zero Fabricated Telemetry + Streaming `.jsonl.zst` Reader (`core/zstd_reader.py`, `core/grid_client.py`)**
   - Completely removed all placeholder/derived macro estimates when loading external hackathon CSV metadata.
   - Streams official GRID `.jsonl.zst` event feeds directly in RAM (never decompresses raw files to disk; backend priority: Python 3.14+ `compression.zstd` -> optional `zstandard` -> official `zstd -dc` CLI).
   - Extracts **real bans / 20-step `draftActions`**, **exact `GD@15` (`netWorth` nearest `t=900s`)**, **Voidgrubs**, **Dragons by type**, **Rift Herald / Baron**, **First Tower**, **First Blood**, **real game durations**, and **early jungle position samples** — leaving non-streamed matches strictly as `None / N/A` until opened on demand in the Provenance Inspector.
   - Filters `participation_status == "active"`, separates multi-session feeds (e.g. series `2885343`), normalizes renamed organizations via `team_id` / aliases (e.g. `Team Liquid Alienware`, `DRX`, `Movistar KOI`), and assigns unique roles via exact bipartite search (`5! = 120`).
2. **Complete 173-Champion Catalog (`core/champion_catalog.py`)**
   - Covers **155/155 pro champions** appearing in the 2025–2026 Tier-1 LoL match corpus **plus 18 additional Riot Data Dragon `16.24.1` champions** (100% verified image keys, including `Cho'Gath`, `Kha'Zix`, `Bel'Veth`, `Nunu & Willump`, `Vel'Koz`).
3. **Calibrated Win Probability & Expectimax/Monte Carlo Uncertainty (`core/calibrated_winprob.py`)**
   - Replaces hand-tuned weights with **Empirical Bayes Shrinkage + L2 Logistic Regression (Ridge)** trained purely in Python stdlib on **1,697 verified Tier-1 pro LoL games** using **Leave-One-Out (LOO) training encoding** to prevent target leakage.
   - Only compact, MIT-safe aggregate weights and summary statistics are stored in `core/calibrated_model.json` (**zero raw feeds, zero series IDs, zero game logs**).
   - **Out-of-Sample Validation (1,697 real pro games):**

| Model | 5-Fold Brier ↓ | 5-Fold LogLoss ↓ | 5-Fold ROC-AUC ↑ | 5-Fold Acc ↑ | 5-Fold ECE ↓ | 2026 Time-Split Holdout (340G) |
| :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| 50/50 Coin Flip | `0.2500` | `0.6931` | `0.5000` | `52.68%` | `0.0268` | — |
| Blue Prior Only (`52.68%`) | `0.2501` | `0.6933` | `0.4603` | `52.68%` | `0.0000` | AUC `0.5000` · Acc `56.47%` |
| v3.0 Hand-Tuned Weights | `0.2329` | `0.6586` | `0.7054` | `65.29%` | `0.1052` | AUC `0.6018` · Acc `58.82%` |
| **v4.0 Calibrated (EB + L2 LOO)** | **`0.2182`** | **`0.6264`** | **`0.7036`** | **`65.59%`** | **`0.0202`** | **AUC `0.6250` · Acc `61.47%`** |

   - Runs **Fearless-legal Expectimax/Monte Carlo rollouts** over open slots (evaluating a best-of-3 adversary check on Red R5 counter-pick) to display **`E[P(Blue Win)] ± σ%`**, `P10–P90`, and **R5 counter risk** — collapsing cleanly to `± 0.0%` once all 10 champions lock.
4. **Cloud9 Kia Ecosystem: 2026 Active, 2025–26 Split 1, 2027 Rebuild & What-If Transfer Switcher (`core/c9_ecosystem_rosters.json`)**
   - 1-click era presets: **C9 Kia 2026 (Split 2–3 / Worlds)** (`Thanatos, Blaber, Loki, Tactical, Vulcan`), **C9 Kia 2025–26 (APA / Zven)**, and **C9 Kia 2027 Rebuild** (`Frog, Blaber, Loki, Yeon, CoreJJ` — noting transparently that `Frog` has `0` Tier-1 GRID games in the 2025–26 pack and Cloud9 Challengers has been inactive since mid-2023).
   - **28-player What-If Scouting & Swap Pool** spanning rotating 2026 subs, former C9 stars (`Jojopyun`, `Berserker`, `Fudge`, `Contractz`, `Impact`, `Zeyzal`), and LCS/LEC/LCK transfer targets (`Inspired`, `Busio`, `Massu`, `Quad`, `Quid`, `Bwipo`, `Dhokla`, `Clear`, etc.) with 1-click Blue-side role swapping.

## Core Architecture

- `core/fearless_engine.py` — Deterministic 20-step Bo3/Bo5 **Hard Fearless**, **Soft Fearless**, and **Standard** rules + Side Swap + non-mutating What-If simulator.
- `core/multi_agent_scout.py` — 3-Agent Evidence-Locked Scouting Council (`PoolScoutAgent` with Wilson lower bound + exact `5! = 120` bipartite role assignment, `MacroTempoAgent` with 2026 Feats of Strength & Atakhan pacing, `SkepticVerifierAgent` zero-trust citation gatekeeper).
- `core/ten_player_engine.py` — Live 10-player conditioning, vulnerability scanner (`FULL_AD_RISK`, `NO_FRONTLINE`, `IMMOBILE_CARRY_EXPOSED`, `DASH_HEAVY_EXPOSED`, `ROLE_CHOKEPOINT_PINCH`), 6-axis SVG radar, and search-space pruning funnel.
- `core/calibrated_winprob.py` — Empirical Bayes + L2 Logistic Regression + Expectimax/Monte Carlo uncertainty engine.
- `core/zstd_reader.py` & `core/grid_client.py` — 3-tier stdlib `.jsonl.zst` streaming reader + external `STL_DATA_DIR` loader + live GRID GraphQL client (RAM-only SWR cache).
- `core/storage.py` — Thread-safe SQLite WAL session store + tamper-evident SHA-256 audit chain.
- `server.py` & `web/` — Zero-dependency HTTP server (`Content-Security-Policy`, `X-Frame-Options: DENY`) + Hextech 3-column Draft Stage UI (zero XSS sinks).

## Quick Start (Under 15 Seconds)

```bash
# 1. Run the War Room server (100% Python stdlib — zero pip install needed!)
python server.py --host 127.0.0.1 --port 8099

# 2. Open in browser:
# http://127.0.0.1:8099
```

To stream real 2025–2026 LoL `.jsonl.zst` feeds locally, clone [`stl-hackathon-2026-grid-starter`](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter) **outside** this repository and set `STL_DATA_DIR` (or place it next to this folder). On public hosts without raw GRID data (such as Render), SkyDraft AI runs with its MIT-safe aggregate calibrated weights (`core/calibrated_model.json`) and clean-room sample dataset (`data/sample_grid_series.json`).

## Verification & Quality Gates

```bash
python scripts/pre_push_check.py
python -m pytest -q -W error
python scripts/verify_ui_3viewports.py
```

## License & Legal Notice

Codebase released under the [MIT License](LICENSE). **Zero raw GRID data, `.zst` feeds, or starter CSV files are committed to this repository.** Only aggregate model weights and aggregate player summary statistics are included, consistent with the starter repository guidelines. No Riot Games image assets are bundled; champion portraits load dynamically from Riot Data Dragon CDN at runtime with built-in Hextech SVG fallbacks.

> SkyDraft AI isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
