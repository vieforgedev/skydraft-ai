# SkyDraft AI — 1-Page Specification & Pre-Mortem

## 1. Problem Statement
Professional League of Legends coaching staffs preparing for Bo3/Bo5 **Hard Fearless Draft** series struggle with fragmented spreadsheets, shrinking multi-game champion pools, and ungrounded AI tools that hallucinate win rates or suggest champions already locked out in prior games.

## 2. Scope & Explicit Non-Goals
- **In Scope:**
  - Exact 20-step LoL Tournament Draft state machine supporting `HARD_FEARLESS`, `SOFT_FEARLESS`, and `STANDARD` rules across Bo3 and Bo5 series.
  - GRID GraphQL client (`Central Data` + `Series State`) with transparent fallback to a clean-room verified GRID-schema sample dataset.
  - 3-Agent Evidence-Locked Scouting Council (`PoolScoutAgent`, `MacroTempoAgent`, `SkepticVerifierAgent`) with zero-trust citation verification and What-If pool shrinkage simulation.
  - SQLite WAL session persistence with idempotent SHA-256 tamper-evident audit chain.
  - Responsive tactical War Room Web UI (`375px` mobile through `1440px` desktop).
- **Explicit Non-Goals:**
  - No Riot Live Client game memory reading or in-game overlays (strictly pre-match & between-game coaching workflow).
  - No external runtime Python packages or database servers required for local evaluation.

## 3. Pre-Mortem (5 Failure Modes & Day-1 Guardrails)
1. **AI recommends a champion already locked in Game 1:** Blocked unconditionally by `FearlessSeriesState.unavailable_for_slot()` and double-checked by `SkepticVerifierAgent` (`HTTP 409` on illegal mutations).
2. **AI cites non-existent GRID series IDs:** Blocked by `SkepticVerifierAgent`'s immutable `(series_id, game_number)` index audit, which drops unverified citations and tracks `rejected_hallucinations`.
3. **GRID API key missing, rate-limited (`429`), or slow during judging:** Guarded by bounded `8s` timeouts, exponential backoff + jitter (`<= 2` retries), fail-fast `4xx`, and honest fallback to `OFFLINE_VERIFIED_SAMPLE` with clear telemetry badge.
4. **XSS injection via untrusted team/tournament strings from external feeds:** Guarded by zero `innerHTML` in `web/app.js` (strict `createElement` + `textContent`) and strict `Content-Security-Policy` headers, enforced by automated fitness tests.
5. **Accidental double-submission corrupting draft history:** Guarded by SQLite WAL `UNIQUE(session_id, game_number, action_index, event_type)` idempotent audit chain with full SHA-256 chain verification.

## 4. Acceptance Criteria
- `ruff check .` = 0 errors, `mypy core/` = 0 errors.
- `pytest --cov=core --cov-fail-under=80` passes 100% including property-based Fearless invariants, SQLite WAL audit tampering detection, live HTTP integration tests, and architectural fitness tests.
- Server boots in `< 1s` on `http://127.0.0.1:8099` with interactive Game 2 Hard Fearless demo ready in 1 click.
