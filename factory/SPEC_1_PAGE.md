# SPEC_1_PAGE — SkyDraft AI v2.0 (Category 2: LoL Fearless Draft & GRID Macro Scouting)

- **Target Track:** Cloud9 x JetBrains Sky's The Limit Hackathon 2026 — Category 2 (League of Legends) + Best AI-Powered Workflow Story.
- **Core Stack:** 100% Python stdlib (`core/`, `server.py`, SQLite WAL) + Vanilla HTML/CSS/JS (`web/`, zero XSS sinks, zero third-party runtime packages).
- **Hard Invariants:**
  1. Exact 20-step LoL Tournament Draft order across Bo3/Bo5 (`HARD_FEARLESS`, `SOFT_FEARLESS`, `STANDARD`).
  2. GRID Open Access GraphQL (`Central Data` + `Series State`) with `nickname` support, remake (`< 180s`) & missing-side quarantine, RAM-only SWR single-flight cache (zero disk shadow DB), and honest fallback to verified clean-room sample data.
  3. Zero-Trust 3-Agent Council (`PoolScout` with Wilson Lower Bound + `MacroTempo` with 2026 Feats of Strength + `SkepticVerifier` rejecting illegal champions and fabricated `(series_id, game_number)` citations).
  4. Exact `5! = 120` maximum-weight bipartite role assignment + Flex Ambiguity Count + Remaining Draft Equity + Side-Selection Advisor + 1-click Markdown Anti-Strat Briefing + clickable Provenance Drill-Down.
  5. Serialized SQLite WAL writes (`threading.Lock` + `busy_timeout=5000`) + SHA-256 tamper-evident audit chain.
