"""Red-Team & Stress Test Suite — 1,050+ Adversarial Scenarios across 7 Failure Families."""

from __future__ import annotations

import json
import random
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from core.champion_catalog import CHAMPION_CATALOG
from core.fearless_engine import (
    DraftRuleViolationError,
    FearlessSeriesState,
    apply_draft_action,
    complete_game_and_advance,
    undo_last_action,
)
from core.grid_client import (
    GridClientConfig,
    GridGraphQLClient,
    load_series_bundle,
    parse_grid_live_series,
)
from core.models import EvidenceCitation
from core.multi_agent_scout import (
    SkepticVerifierAgent,
    _RawCandidate,
    build_anti_strat_briefing_markdown,
    exact_bipartite_role_assignment,
    run_scouting_council,
    wilson_lower_bound,
)
from core.storage import WarRoomStore

SAMPLE_PATH = Path(__file__).resolve().parent.parent / "data" / "sample_grid_series.json"


def test_family1_300_fearless_rule_and_rollback_scenarios() -> None:
    """300 randomized Hard/Soft/Standard Fearless state-machine & lockout violation scenarios."""
    rng = random.Random(202601)  # noqa: S311
    names = [c.name for c in CHAMPION_CATALOG]
    modes = ("HARD_FEARLESS", "SOFT_FEARLESS", "STANDARD")

    for i in range(300):
        mode = modes[i % 3]
        state = FearlessSeriesState(
            session_id=f"rt-f1-{i}",
            blue_team="Cloud9 Kia",
            red_team="Team Liquid",
            format_bo=3 if i % 2 == 0 else 5,
            mode=mode,  # type: ignore[arg-type]
        )
        # Apply 20 legal actions -> complete game 1 -> test Game 2 enforcement
        pool = list(names)
        rng.shuffle(pool)
        for ch in pool[:20]:
            state = apply_draft_action(state, ch)
        g1_blue_picks = state.current_picks("BLUE")
        g1_red_picks = state.current_picks("RED")

        # Undo + re-apply invariance on last slot
        last_champ = state.current_actions[-1].champion
        state = undo_last_action(state)
        state = apply_draft_action(state, last_champ)

        g2 = complete_game_and_advance(state, winner_side="BLUE", swap_sides_next_game=(i % 2 == 1))
        if mode == "HARD_FEARLESS":
            # Both Blue and Red Game 1 picks must be blocked immediately at Game 2 Step 1
            for locked in (g1_blue_picks[0], g1_red_picks[0]):
                with pytest.raises(DraftRuleViolationError):
                    apply_draft_action(g2, locked)
        elif mode == "STANDARD":
            assert len(g2.fearless_lockout_records()) == 0
            # Re-banning a Game 1 pick is legal in Standard mode
            g2_next = apply_draft_action(g2, g1_blue_picks[0])
            assert g2_next.current_actions[0].champion == g1_blue_picks[0]


def test_family2_200_wilson_and_exact_bipartite_role_scenarios() -> None:
    """200 scenarios validating Wilson Score Lower Bound and exact 5! bipartite role solver."""
    rng = random.Random(202602)  # noqa: S311
    # Core statistical invariant: 1-0 (100% fluke) MUST rank strictly below 7-2 (77.8% proven)
    assert wilson_lower_bound(1, 1) < wilson_lower_bound(7, 9)
    assert wilson_lower_bound(0, 0) == 0.0
    assert wilson_lower_bound(10, 5) == wilson_lower_bound(5, 5)  # safe clamping

    for _ in range(100):
        g = rng.randint(1, 50)
        w = rng.randint(0, g)
        lb = wilson_lower_bound(w, g)
        assert 0.0 <= lb <= (w / g) + 1e-9

    # Multi-role flex ambiguity test: Gragas + Rumble + Maokai have multiple distinct legal role mappings
    assigned, amb = exact_bipartite_role_assignment(("Gragas", "Rumble", "Maokai"))
    assert len(assigned) == 3
    assert amb >= 4

    all_names = [c.name for c in CHAMPION_CATALOG]
    for _ in range(100):
        k = rng.randint(1, 5)
        picks = tuple(rng.sample(all_names, k))
        role_map, flex_count = exact_bipartite_role_assignment(picks)
        assert len(role_map) == k
        assert flex_count >= 1


def test_family3_150_grid_remake_null_and_side_quarantine_scenarios() -> None:
    """150 malformed GRID payloads (remakes < 180s, null players, missing/dup side) quarantined safely."""
    rng = random.Random(202603)  # noqa: S311
    central = {"id": "GRID-CHAOS", "tournament": {"name": "Chaos Cup"}, "format": {"name": "Bo3"}}

    for i in range(150):
        kind = i % 5
        if kind == 0:
            # Remake under 180 seconds
            bad_game: dict[str, Any] = {
                "sequenceNumber": 1,
                "finished": True,
                "clock": {"currentSeconds": rng.randint(0, 179)},
                "teams": [
                    {"id": "1", "name": "A", "side": "blue", "won": True, "players": []},
                    {"id": "2", "name": "B", "side": "red", "won": False, "players": []},
                ],
            }
        elif kind == 1:
            # Unfinished live partial game
            bad_game = {
                "sequenceNumber": 1,
                "finished": False,
                "clock": {"currentSeconds": 1200},
                "teams": [
                    {"id": "1", "name": "A", "side": "blue", "won": False, "players": []},
                    {"id": "2", "name": "B", "side": "red", "won": False, "players": []},
                ],
            }
        elif kind == 2:
            # Missing or duplicate side label (side-swap corruption)
            bad_game = {
                "sequenceNumber": 1,
                "finished": True,
                "clock": {"currentSeconds": 1900},
                "teams": [
                    {"id": "1", "name": "A", "side": "blue", "won": True, "players": []},
                    {"id": "2", "name": "B", "side": "blue", "won": False, "players": []},
                ],
            }
        elif kind == 3:
            # Null player object inside roster
            bad_game = {
                "sequenceNumber": 1,
                "finished": True,
                "clock": {"currentSeconds": 2000},
                "teams": [
                    {"id": "1", "name": "A", "side": "blue", "won": True, "players": [None]},
                    {"id": "2", "name": "B", "side": "red", "won": False, "players": []},
                ],
            }
        else:
            # Missing second team
            bad_game = {
                "sequenceNumber": 1,
                "finished": True,
                "clock": {"currentSeconds": 1800},
                "teams": [{"id": "1", "name": "A", "side": "blue", "won": True, "players": []}],
            }

        rec, quarantined = parse_grid_live_series(central, {"id": "GRID-CHAOS", "games": [bad_game]})
        assert rec is None
        assert quarantined == 1


def test_family4_150_zero_trust_hallucination_bombardment() -> None:
    """150 adversarial candidates mixing Fearless-locked champs and fabricated GRID IDs."""
    series = load_series_bundle(SAMPLE_PATH)
    state = FearlessSeriesState(session_id="rt-f4", blue_team="Cloud9 Kia", red_team="Team Liquid")
    for ch in [c.name for c in CHAMPION_CATALOG[:20]]:
        state = apply_draft_action(state, ch)
    g2 = complete_game_and_advance(state, winner_side="BLUE")
    locked = {r.champion for r in g2.fearless_lockout_records()}
    legal_pool = [c.name for c in CHAMPION_CATALOG if c.name not in locked]
    verifier = SkepticVerifierAgent()

    for i in range(150):
        illegal_champ = next(iter(locked)) if i % 2 == 0 else f"FakeChamp_{i}"
        legal_champ = legal_pool[i % len(legal_pool)]
        poisoned = [
            _RawCandidate(
                champion=illegal_champ,
                action_type="BAN",
                target_role="MID",
                base_score=99,
                sample_size=5,
                wilson_lower_pct=80.0,
                flex_opportunity_warning=None,
                pool_note="poison",
                macro_note="poison",
                raw_citations=(),
            ),
            _RawCandidate(
                champion=legal_champ,
                action_type="BAN",
                target_role="MID",
                base_score=80,
                sample_size=2,
                wilson_lower_pct=50.0,
                flex_opportunity_warning=None,
                pool_note="valid",
                macro_note="valid",
                raw_citations=(
                    EvidenceCitation(f"HALLUCINATED-{i}", 99, "Fake", "Fake"),
                    EvidenceCitation("GRID-LOL-2026-C9-TL-01", 1, "LCS", "Verified"),
                ),
            ),
        ]
        recs, rejected = verifier.verify_candidates(g2, series, "BLUE", "BAN", poisoned, top_k=5)
        assert len(recs) == 1
        assert recs[0].champion == legal_champ
        assert recs[0].champion not in locked
        assert len(recs[0].verified_citations) == 1
        assert rejected == 2


def test_family5_100_markdown_briefing_injection_scenarios() -> None:
    """100 adversarial team names testing Markdown / CSV formula injection sanitization."""
    series = load_series_bundle(SAMPLE_PATH)
    payloads = (
        "=HYPERLINK(\"http://evil\",\"click\")",
        "+cmd|' /C calc'!A0",
        "-2+3+cmd|' /C calc'!A0",
        "@SUM(1+1)",
        "Team|Pipe\nInjection",
    )
    for i in range(100):
        evil_name = f"{payloads[i % len(payloads)]}_{i}"
        state = FearlessSeriesState(session_id=f"rt-md-{i}", blue_team=evil_name, red_team="Team Liquid")
        report = run_scouting_council(state, series)
        md = build_anti_strat_briefing_markdown(state, report)
        assert "| **Matchup**" not in md
        assert "\nInjection" not in md
        if payloads[i % len(payloads)][0] in ("=", "+", "-", "@"):
            assert f"'{payloads[i % len(payloads)][0]}" in md


def test_family6_100_concurrent_sqlite_wal_write_stress(tmp_path: Path) -> None:
    """100 concurrent writes across 16 threads proving zero SQLite lock errors & valid SHA-256 chain."""
    store = WarRoomStore(tmp_path / "stress.db")
    base = FearlessSeriesState(session_id="stress-sess", blue_team="Cloud9 Kia", red_team="Team Liquid")
    store.save_session(base)
    errors: list[Exception] = []

    def worker(start_idx: int, count: int) -> None:
        try:
            for offset in range(count):
                idx = start_idx + offset
                store.save_session(base)
                store.append_audit_event("stress-sess", 1, idx, "STRESS_EVT", {"idx": idx})
                # Intentional duplicate write to verify concurrent idempotency
                store.append_audit_event("stress-sess", 1, idx, "STRESS_EVT", {"idx": idx})
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(t * 7, 7)) for t in range(16)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors, f"Concurrent SQLite errors: {errors}"
    ok, total_entries = store.verify_audit_chain("stress-sess")
    assert ok is True
    assert total_entries == 16 * 7


def test_family7_50_grid_swr_single_flight_and_gql_extension_retry() -> None:
    """50 concurrent SWR cache lookups fire only 1 single-flight upstream batch & retry GraphQL rate limits."""
    counters = {"central": 0, "state": 0}

    class RetryAndCacheHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def do_POST(self) -> None:
            body_len = int(self.headers.get("Content-Length", "0") or 0)
            req_text = self.rfile.read(body_len).decode("utf-8", "ignore")
            if self.path == "/central":
                if "DiscoverTitles" in req_text:
                    payload: dict[str, Any] = {"data": {"titles": [{"id": "3", "name": "League of Legends"}]}}
                else:
                    counters["central"] += 1
                    if counters["central"] == 1:
                        # Simulate HTTP 200 with transient GraphQL RATE_LIMIT extensions error (M03)
                        payload = {
                            "errors": [
                                {"message": "Rate limit hit", "extensions": {"errorType": "ENHANCE_YOUR_CALM"}}
                            ]
                        }
                    else:
                        payload = {
                            "data": {
                                "allSeries": {
                                    "edges": [
                                        {
                                            "node": {
                                                "id": "SWR-1",
                                                "startTimeScheduled": "2026-12-24T00:00:00Z",
                                                "format": {"name": "Bo5"},
                                                "tournament": {"name": "SWR Test"},
                                            }
                                        }
                                    ],
                                    "pageInfo": {"endCursor": None, "hasNextPage": False},
                                }
                            }
                        }
            else:
                counters["state"] += 1
                payload = {
                    "data": {
                        "seriesState": {
                            "id": "SWR-1",
                            "finished": True,
                            "games": [
                                {
                                    "sequenceNumber": 1,
                                    "finished": True,
                                    "clock": {"currentSeconds": 1900},
                                    "draftActions": [],
                                    "teams": [
                                        {
                                            "id": "b1",
                                            "name": "Cloud9 Kia",
                                            "side": "blue",
                                            "won": True,
                                            "kills": 12,
                                            "deaths": 4,
                                            "objectives": [],
                                            "players": [{"nickname": "C9_One", "character": {"name": "Ahri"}}],
                                        },
                                        {
                                            "id": "r1",
                                            "name": "Team Liquid",
                                            "side": "red",
                                            "won": False,
                                            "kills": 4,
                                            "deaths": 12,
                                            "objectives": [],
                                            "players": [{"nickname": "TL_One", "character": {"name": "Azir"}}],
                                        },
                                    ],
                                }
                            ],
                        }
                    }
                }

            raw = json.dumps(payload).encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "application/json")
            self.send_header("RateLimit-Remaining", "18")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), RetryAndCacheHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        client = GridGraphQLClient(
            GridClientConfig(
                api_key="KEY_OK",
                central_url=f"http://127.0.0.1:{port}/central",
                series_state_url=f"http://127.0.0.1:{port}/state",
                timeout_sec=3.0,
                max_retries=2,
                base_backoff_sec=0.01,
                cache_fresh_ttl_sec=60.0,
            )
        )
        results: list[int] = []
        errs: list[Exception] = []

        def fetch_worker() -> None:
            try:
                recs, _ = client.fetch_recent_lol_series(limit=4)
                results.append(len(recs))
            except Exception as exc:  # noqa: BLE001
                errs.append(exc)

        workers = [threading.Thread(target=fetch_worker) for _ in range(50)]
        for w in workers:
            w.start()
        for w in workers:
            w.join()

        assert not errs
        assert len(results) == 50
        assert all(n == 1 for n in results)
        # Single-flight + RAM SWR cache guaranteed only 1 seriesState fetch despite 50 concurrent callers!
        assert counters["state"] == 1
        assert client.last_rate_limit_remaining == 18
    finally:
        srv.shutdown()
        srv.server_close()
