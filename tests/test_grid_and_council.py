"""Tests for GRID GraphQL client, clean-room loader, and 3-Agent Scouting Council."""

from __future__ import annotations

import json
import threading
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest

from core.fearless_engine import FearlessSeriesState, apply_draft_action, complete_game_and_advance
from core.grid_client import (
    GridApiError,
    GridClientConfig,
    GridGraphQLClient,
    load_series_bundle,
    load_series_with_fallback,
)
from core.models import EvidenceCitation
from core.multi_agent_scout import (
    SkepticVerifierAgent,
    _RawCandidate,
    build_team_macro_profile,
    list_known_teams,
    run_scouting_council,
)

SAMPLE_PATH = Path(__file__).resolve().parent.parent / "data" / "sample_grid_series.json"


def test_clean_room_sample_bundle_and_team_macro_profiles() -> None:
    series = load_series_bundle(SAMPLE_PATH)
    assert len(series) >= 5
    teams = list_known_teams(series)
    assert "Cloud9 Kia" in teams
    assert "Team Liquid" in teams

    c9 = build_team_macro_profile(series, "Cloud9 Kia")
    assert c9.games_played >= 6
    assert c9.wins > 0
    assert c9.avg_voidgrubs > 0
    assert len(c9.top_picks) > 0
    d = c9.to_dict()
    assert 0.0 <= d["win_rate_pct"] <= 100.0


def test_scouting_council_and_zero_trust_hallucination_rejection() -> None:
    series = load_series_bundle(SAMPLE_PATH)
    state = FearlessSeriesState(
        session_id="council-1",
        blue_team="Cloud9 Kia",
        red_team="Team Liquid",
        format_bo=5,
        mode="HARD_FEARLESS",
    )
    # Complete Game 1 so 10 champions become Fearless-locked
    g1_seq = [
        "Aurora", "Yone", "Kalista", "Azir", "K'Sante", "Zyra",
        "Rumble", "Gnar", "Sejuani", "Skarner", "Ahri", "Orianna",
        "Vi", "Ezreal", "Renata Glasc", "Leona",
        "Varus", "Ashe", "Rell", "Nautilus",
    ]
    for champ in g1_seq:
        state = apply_draft_action(state, champ)
    g2 = complete_game_and_advance(state, winner_side="BLUE")

    report = run_scouting_council(g2, series)
    assert report.verifier_passed is True
    assert report.next_action == "BAN"
    assert len(report.recommendations) >= 3
    locked = set(report.locked_champions)
    assert "Rumble" in locked
    # No recommendation may ever suggest a Fearless-locked champion
    for rec in report.recommendations:
        assert rec.champion not in locked
        assert rec.verified_legality is True

    # Zero-Trust adversarial check: feed poisoned candidates with illegal champ + fabricated citation
    verifier = SkepticVerifierAgent()
    poisoned = [
        _RawCandidate(
            champion="Rumble",  # ILLEGAL: locked from Game 1!
            action_type="BAN",
            target_role="TOP",
            base_score=99,
            sample_size=3,
            wilson_lower_pct=65.0,
            flex_opportunity_warning=None,
            pool_note="poisoned illegal champion",
            macro_note="poisoned",
            raw_citations=(),
        ),
        _RawCandidate(
            champion="Sylas",  # LEGAL champion, but with 1 real citation + 1 FAKE citation
            action_type="BAN",
            target_role="MID",
            base_score=85,
            sample_size=2,
            wilson_lower_pct=50.0,
            flex_opportunity_warning=None,
            pool_note="valid candidate",
            macro_note="tempo check",
            raw_citations=(
                EvidenceCitation("GRID-LOL-2026-C9-TL-01", 3, "LCS", "Real citation"),
                EvidenceCitation("FAKE-SERIES-999", 99, "Hallucinated", "Fabricated game"),
            ),
        ),
    ]
    verified, rejected = verifier.verify_candidates(g2, series, "BLUE", "BAN", poisoned, top_k=5)
    assert len(verified) == 1
    assert verified[0].champion == "Sylas"
    assert len(verified[0].verified_citations) == 1
    assert verified[0].verified_citations[0].series_id == "GRID-LOL-2026-C9-TL-01"
    # 1 illegal champion + 1 fabricated citation = 2 rejected hallucinations!
    assert rejected == 2


def test_grid_live_graphql_client_auth_retry_and_fallback() -> None:
    seen_headers: list[str] = []
    attempts = {"central": 0}

    class MockGridHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def do_POST(self) -> None:
            body_len = int(self.headers.get("Content-Length", "0") or 0)
            raw_req = self.rfile.read(body_len).decode("utf-8", "ignore")
            api_key = self.headers.get("x-api-key", "")
            seen_headers.append(api_key)
            if api_key == "BAD_KEY":
                self.send_response(HTTPStatus.UNAUTHORIZED)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return

            if self.path == "/central":
                if "DiscoverTitles" in raw_req:
                    payload = {"data": {"titles": [{"id": "3", "name": "League of Legends"}]}}
                else:
                    attempts["central"] += 1
                    if attempts["central"] == 1:
                        # Simulate transient 503 on first attempt to verify bounded retry
                        self.send_response(HTTPStatus.SERVICE_UNAVAILABLE)
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                        return
                    payload = {
                        "data": {
                            "allSeries": {
                                "edges": [
                                    {
                                        "node": {
                                            "id": "LIVE-9001",
                                            "startTimeScheduled": "2026-12-20T18:00:00Z",
                                            "format": {"name": "Bo3"},
                                            "tournament": {"name": "GRID Live Test Cup"},
                                        }
                                    }
                                ],
                                "pageInfo": {"endCursor": None, "hasNextPage": False},
                            }
                        }
                    }
            else:
                payload = {
                    "data": {
                        "seriesState": {
                            "id": "LIVE-9001",
                            "finished": True,
                            "games": [
                                {
                                    "sequenceNumber": 1,
                                    "finished": True,
                                    "clock": {"currentSeconds": 1820},
                                    "draftActions": [
                                        {"sequenceNumber": 1, "type": "ban", "drafter": {"id": "t1"}, "draftable": {"name": "Aurora"}},
                                        {"sequenceNumber": 7, "type": "pick", "drafter": {"id": "t1"}, "draftable": {"name": "Rumble"}},
                                    ],
                                    "teams": [
                                        {
                                            "id": "t1",
                                            "name": "Cloud9 Kia",
                                            "side": "blue",
                                            "won": True,
                                            "kills": 15,
                                            "deaths": 6,
                                            "damageDealt": 84500,
                                            "visionScore": 212.5,
                                            "objectives": [{"type": "voidgrub", "completionCount": 5}],
                                            "players": [{"nickname": "C9_Top_Nick", "character": {"name": "Rumble"}}],
                                        },
                                        {
                                            "id": "t2",
                                            "name": "Team Liquid",
                                            "side": "red",
                                            "won": False,
                                            "kills": 6,
                                            "deaths": 15,
                                            "objectives": [{"type": "dragon", "completionCount": 2}],
                                            "players": [{"nickname": "TL_Top_Nick", "character": {"name": "Gnar"}}],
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
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), MockGridHandler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        # 1) Valid key retries transient 503 and returns live series
        good_client = GridGraphQLClient(
            GridClientConfig(
                api_key="TEST_LIVE_KEY",
                central_url=f"http://127.0.0.1:{port}/central",
                series_state_url=f"http://127.0.0.1:{port}/state",
                timeout_sec=3.0,
                max_retries=2,
                base_backoff_sec=0.02,
            )
        )
        live_series, src, msg, q_count = load_series_with_fallback(SAMPLE_PATH, client=good_client, prefer_live=True)
        assert src == "GRID_LIVE"
        assert q_count == 0
        assert len(live_series) == 1
        assert live_series[0].series_id == "LIVE-9001"
        assert live_series[0].games[0].blue.voidgrubs == 5
        assert live_series[0].games[0].blue.player_picks[0].player_name == "C9_Top_Nick"
        assert "TEST_LIVE_KEY" in seen_headers
        assert "Live GRID GraphQL" in msg

        # 2) Unauthorized key fails fast (401) and transparently falls back to offline sample
        bad_client = GridGraphQLClient(
            GridClientConfig(
                api_key="BAD_KEY",
                central_url=f"http://127.0.0.1:{port}/central",
                series_state_url=f"http://127.0.0.1:{port}/state",
                timeout_sec=3.0,
                max_retries=2,
                base_backoff_sec=0.01,
            )
        )
        with pytest.raises(GridApiError, match="401"):
            bad_client.fetch_recent_lol_series(limit=2)

        fallback_series, fb_src, fb_msg, _ = load_series_with_fallback(SAMPLE_PATH, client=bad_client, prefer_live=True)
        assert fb_src == "OFFLINE_VERIFIED_SAMPLE"
        assert len(fallback_series) >= 5
        assert "unavailable" in fb_msg.lower()
    finally:
        srv.shutdown()
        srv.server_close()
