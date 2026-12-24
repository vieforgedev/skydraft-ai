# SkyDraft AI — LCK Broadcast Fearless Draft Coach Stage (v6.0)

> **Category 2 Submission (League of Legends — Macro Scouting & Draft Management)** for **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026** (+ opt-in **Best AI-Powered Workflow Story**).
>
> - **Live HTTPS Demo:** https://skydraft-ai.onrender.com
> - **Public Demo Video (< 2 min):** https://youtu.be/ic385j-z5sg *(Full HD 1080p v6.0 walkthrough, 1:48, Kokoro-82M Apache 2.0 narration)*
> - **AI-Powered Workflow Story:** [AI_SHOWCASE.md](AI_SHOWCASE.md)

SkyDraft AI replaces pre-match spreadsheet chaos with an **evidence-locked, statistically calibrated, zero-hallucination Bo3/Bo5 Fearless Draft Coach Stage** engineered in **100% Python standard library** and vanilla web technologies, built with **JetBrains PyCharm / JetBrains Air / Junie** guardrails and zero third-party runtime dependencies.

## What's New in v6.0 (Coach-Friendly Broadcast Stage Redesign)

- **LCK 2026 Broadcast Dark Default + 1-Click Light Studio Toggle (`web/`):** Replaced dense gold-framed chrome with a calm, broadcast-studio slate canvas (`#0B1018` / `#121926`, `Plus Jakarta Sans + Inter + JetBrains Mono`, strict `60-30-10` accent discipline) plus a built-in **1-click Light Studio** mode (`#F1F5F9` / `#FFFFFF`) with synchronized SVG chart re-rendering.
- **Bo5 Fearless Timeline & Zero-Clutter Coach Read:** Promoted live `G1..G5` series breadcrumbs and Fearless lockout count to the single-row `58px` header, tucked technical badges (`SHA-256`, `Sync Live GRID`, `Save Session JSON`) into a clean **Data & Tools** popover, added team composition health pills (`AD% / AP% / No Tank`) + ambient 30s stage timer progress bar, and translated algorithmic jargon into plain-English **Coach Read** callouts and 1-line AI recommendation rationales.
- **Fuzzy Pro-Nickname Search, Trait Pills & Clean-Room Architectural Rift SVG:** Supports pro shorthand (`j4`, `tf`, `mf`, `ks`, `lb`, `gp`, `tk`, `ww`) and instant `All / Tank / AP / Engage` filtering, alongside an upgraded **Clean-Room Architectural Summoner's Rift SVG** showing Top/Mid/Bot lanes, River channel, Voidgrubs & Drake pits, and real GRID `{x, y}` early-jungle hotspots (zero Riot map art).

## Core Calibrated Analytics (v5.0 Engine Preserved & Verified)

1. **Murphy 3-Part Brier Proof & Interactive Pure-SVG Calibration Reliability Curve (`core/calibrated_winprob.py`, `web/`)**
   - Validated **Empirical Bayes Shrinkage + L2 Logistic Regression (Ridge, `lambda=25.0`)** with strict **Leave-One-Out (LOO)** training encoding across **1,697 verified Tier-1 pro LoL games** (also benchmarked Exponential Temporal Patch Decay `t1/2 = 270/365/540d` honestly on 2026 Time-Split Holdout).
   - Renders a live **pure-SVG Reliability Curve** comparing **v5.0 Calibrated** (`ECE 0.0151`, **Murphy Reliability `0.0003`**, **Brier Skill Score `+12.4%`**) directly against **v3.0 Hand-Tuned** (`ECE 0.0978`) and the ideal `y = x` diagonal.

| Model | 5-Fold Brier ↓ | 5-Fold LogLoss ↓ | 5-Fold ROC-AUC ↑ | 5-Fold Acc ↑ | 5-Fold ECE ↓ | Murphy Reliability ↓ | 2026 Holdout (340G) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| 50/50 Coin Flip | `0.2500` | `0.6931` | `0.5000` | `52.68%` | `0.0268` | `0.0007` | — |
| Blue Prior Only (`52.68%`) | `0.2501` | `0.6933` | `0.4603` | `52.68%` | `0.0000` | `0.0000` | AUC `0.5000` · Acc `56.47%` |
| v3.0 Hand-Tuned Weights | `0.2332` | `0.6601` | `0.7016` | `65.11%` | `0.0978` | `0.0100` | AUC `0.6055` · Acc `59.12%` |
| **v5.0 Calibrated (EB + L2 LOO)** | **`0.2183`** | **`0.6267`** | **`0.7034`** | **`65.17%`** | **`0.0151`** | **`0.0003`** | **AUC `0.6258` · Acc `61.18%`** |

2. **Summoner's Rift Pure-SVG Spatial Jungle Pathing Heatmaps & Game 1–5 Fearless Pinch Meter (`core/calibrated_model.json`, `web/`)**
   - Streamed all 745 official `.jsonl.zst` LoL feeds offline in RAM to aggregate **3,560 real early-game (`1:15–10:00`) jungler `{x, y}` coordinates** across **37 Tier-1 teams & 12 pro junglers** into MIT-safe aggregate spatial density hotspots (`[0..14870] x [0..14980]`, zero Riot copyright map tiles, zero raw logs or `series_id`s).
   - Displays side-by-side **Topside Voidgrubs vs Botside Drake %, River Contest %, and Invade %** plus a live **Game 1–5 Fearless Pinch Meter** and real empirical Blue-side win rates across Bo5 progression (`G1 53.0% · G2 48.9% · G3 55.7% · G4–5 61.3%`).
   - Surfaces **1,697-Game Pro Corpus Aggregate Macro** (`GD@15`, `Voidgrubs`, `Dragons`, `First Tower%`, `EB WR%`) transparently even on public Render deployments where raw `.zst` feeds cannot legally be hosted.
3. **Zero Fabricated Telemetry, Full 173-Champion Catalog & Cloud9 Kia 2025–2027 Ecosystem**
   - **Zero-dependency streaming `.jsonl.zst` reader (`core/zstd_reader.py`)** hardened with unified 3-tier JSON decoding, **16 MiB per-line decompression-bomb cap**, and clean subprocess termination. Unstreamed games strictly display `None / N/A` until inspected on demand in the Provenance Inspector.
   - **173 verified champions** (155/155 pro STL champions + 18 Data Dragon `16.24.1` extras) with 100% verified runtime image keys.
   - **Cloud9 Kia Era Switcher (`core/c9_ecosystem_rosters.json`):** 1-click presets for **2026 Active** (`Thanatos, Blaber, Loki, Tactical, Vulcan`), **2025–26 Split 1 (`APA`, `Zven`)**, and **2027 Rebuild** (`Frog, Blaber, Loki, Yeon, CoreJJ`, noting transparently `Frog` has `0` Tier-1 GRID games in 2025–26 and Cloud9 Challengers has been inactive since mid-2023), plus a **28-player What-If Transfer Swap Pool**.
   - **Expectimax / Monte Carlo Uncertainty Band:** Simulates open draft slots under Fearless lockouts with an R5 counter-pick adversary check, returning **`E[P(Blue Win)] ± σ%`**, `P10–P90`, and **R5 counter risk** (collapsing to `± 0.0%` at 10/10 locked picks).
4. **2,550+ Deterministic Scenarios, 96.1% AST Mutation Score & Production Hardening**
   - Expanded verification to **2,550+ deterministic scenarios across 12 failure families** (Fearless rules, Wilson/5! bipartite, GRID remake quarantine, metamorphic win-prob symmetry/monotonicity, Expectimax rollouts, 300 zstd fuzz/bomb payloads, 300 C9 swap/alias checks, and 250 live HTTP fuzz/chaos requests).
   - Closed the **Oracle Gap**: **92.34% line coverage**, **100/100 test-suite hygiene**, and **96.1% AST Mutation Score (`73/76` mutants killed** across all 5 core engines — up from `42.9%` in v4.0!).
   - Hardened `server.py` (`HardenedThreadingHTTPServer` with `10s` Slowloris socket timeout, `HSTS`, `Permissions-Policy`, `CSP`, `/health` & `/api/health`) and added **WCAG 2.1 AA** keyboard accessibility (`Skip to main War Room`, `:focus-visible` Hextech rings, `aria-live="polite"`).

## Core Architecture

- `core/fearless_engine.py` — Deterministic 20-step Bo3/Bo5 **Hard Fearless**, **Soft Fearless**, and **Standard** rules + Side Swap + non-mutating What-If simulator.
- `core/multi_agent_scout.py` — 3-Agent Evidence-Locked Scouting Council (`PoolScoutAgent` with Wilson lower bound + exact `5! = 120` bipartite role assignment, `MacroTempoAgent` with 2026 Feats of Strength & Atakhan pacing, `SkepticVerifierAgent` zero-trust citation gatekeeper).
- `core/ten_player_engine.py` — Live 10-player conditioning, vulnerability scanner, 6-axis SVG radar, Game 1–5 Pinch Meter, and search-space pruning funnel.
- `core/calibrated_winprob.py` — Empirical Bayes + L2 Logistic Regression, Murphy Brier decomposition, spatial jungle heatmap lookup, and Expectimax/Monte Carlo uncertainty engine.
- `core/zstd_reader.py` & `core/grid_client.py` — Hardened 3-tier stdlib `.jsonl.zst` streaming reader + external `STL_DATA_DIR` loader + live GRID GraphQL client (RAM-only SWR cache).
- `core/storage.py` — Thread-safe SQLite WAL session store + tamper-evident SHA-256 audit chain.
- `server.py` & `web/` — Hardened stdlib HTTP server + Hextech 3-column Draft Stage UI (zero XSS sinks, WCAG 2.1 AA).

## Quick Start (Under 15 Seconds)

```bash
# 1. Run the War Room server (100% Python stdlib — zero pip install needed!)
python server.py --host 127.0.0.1 --port 8099

# 2. Open in browser:
# http://127.0.0.1:8099
```

To stream real 2025–2026 LoL `.jsonl.zst` feeds locally, clone [`stl-hackathon-2026-grid-starter`](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter) **outside** this repository and set `STL_DATA_DIR` (or place it next to this folder). On public hosts without raw GRID data (such as Render), SkyDraft AI runs with its MIT-safe aggregate calibrated weights & spatial heatmaps (`core/calibrated_model.json`) and clean-room sample dataset (`data/sample_grid_series.json`).

## Verification & Quality Gates

```bash
python scripts/pre_push_check.py
python -m pytest -q -W error --cov=core --cov-fail-under=80
python scripts/verify_ui_3viewports.py
```

## License & Legal Notice

Codebase released under the [MIT License](LICENSE). **Zero raw GRID data, `.zst` feeds, or starter CSV files are committed to this repository.** Only MIT-safe aggregate model weights, aggregate spatial jungle density hotspots, and aggregate player summary statistics are included, consistent with the starter repository guidelines. No Riot Games image assets are bundled; champion portraits load dynamically from Riot Data Dragon CDN at runtime with built-in Hextech SVG fallbacks. Demo video voiceover synthesized locally with **Kokoro-82M (`Apache 2.0` open-source TTS, voice `am_michael`)**.

> SkyDraft AI isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
