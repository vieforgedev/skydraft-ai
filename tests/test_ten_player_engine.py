"""Verification suite for v3.0 10-Player Conditional Engine, Comp Diagnostics & Pruning API."""

from __future__ import annotations

import http.client
import json
import threading
from pathlib import Path

from core.champion_catalog import CHAMPION_CATALOG, ddragon_champion_key
from core.fearless_engine import (
    FearlessSeriesState,
    apply_draft_action,
    complete_game_and_advance,
    update_active_rosters,
)
from core.grid_client import load_series_with_fallback
from core.models import ActivePlayerSlot
from core.multi_agent_scout import run_scouting_council
from server import create_server

SAMPLE_PATH = Path(__file__).resolve().parent.parent / "data" / "sample_grid_series.json"


def test_all_70_champions_have_valid_alnum_ddragon_keys() -> None:
    keys = [ddragon_champion_key(c.name) for c in CHAMPION_CATALOG]
    assert len(keys) == len(CHAMPION_CATALOG)
    assert all(k.isalnum() for k in keys)
    assert ddragon_champion_key("K'Sante") == "KSante"
    assert ddragon_champion_key("Kai'Sa") == "Kaisa"
    assert ddragon_champion_key("Wukong") == "MonkeyKing"
    assert ddragon_champion_key("Renata Glasc") == "Renata"
    assert ddragon_champion_key("LeBlanc") == "Leblanc"


def test_mid_draft_3v4_seven_locked_players_exposes_enemy_flaws_and_prunes_space() -> None:
    """Directly validates the 3 Blue vs 4 Red (7/10 locked) scenario and weakness exploitation."""
    series, _, _, _ = load_series_with_fallback(SAMPLE_PATH, prefer_live=False, stl_data_dir=None)
    assert len(series) >= 18

    state = FearlessSeriesState(
        session_id="t-3v4-mid",
        blue_team="Cloud9 Kia",
        red_team="Team Liquid",
        format_bo=5,
        mode="HARD_FEARLESS",
    )
    # 17 actions: 6 bans, 3 Blue picks, 3 Red picks, 4 bans, 4th Red pick -> 7/10 picks locked!
    seq = (
        "Poppy", "Taliyah", "Ambessa", "Corki", "Braum", "Maokai",
        "Jax", "Renekton", "Lee Sin", "Xin Zhao", "Syndra", "Jinx",
        "Nami", "Lulu", "Thresh", "Milio",
        "Jayce",
    )
    for champ in seq:
        state = apply_draft_action(state, champ)

    assert len(state.current_picks("BLUE")) == 3
    assert len(state.current_picks("RED")) == 4
    assert state.next_slot is not None and state.next_slot[0] == 18 and state.next_slot[2] == "BLUE"

    report = run_scouting_council(state, series)
    tp = report.ten_player_analysis
    assert tp["locked_total"] == 7
    assert len(tp["blue_players"]) == 5
    assert len(tp["red_players"]) == 5

    # Red has 4 AD picks (Renekton, Lee Sin, Jayce, Jinx) + 0 frontline + immobile Jinx exposed!
    red_vuln_codes = {v["code"] for v in report.comp_diagnostics["red"]["vulnerabilities"]}
    assert "FULL_AD_RISK" in red_vuln_codes
    assert "NO_FRONTLINE" in red_vuln_codes
    assert "IMMOBILE_CARRY_EXPOSED" in red_vuln_codes

    # Search-space funnel narrows 70 champions strictly down to open Blue roles & exploit targets
    funnel = report.search_space_funnel
    assert funnel["catalog_total"] == len(CHAMPION_CATALOG)
    assert funnel["after_fearless_and_bans"] < funnel["catalog_total"]
    assert funnel["role_legal_candidates"] <= funnel["after_fearless_and_bans"]
    assert funnel["weakness_targeted_candidates"] >= 1
    assert len(funnel["active_exploits"]) >= 2

    # Calibrated v4.0 breakdown (6 L2 Logistic features + calibrated Blue-side prior = 7 rows)
    wb = report.win_probability_breakdown
    assert wb["locked_players_count"] == 7
    assert len(wb["factors"]) == 7
    assert wb["sigma_pct"] >= 0.0
    assert wb["open_slots_remaining"] == 3
    assert round(wb["blue_win_prob_pct"] + wb["red_win_prob_pct"], 1) == 100.0
    assert report.live_winrate_impact["blue_win_prob_pct"] == wb["blue_win_prob_pct"]
    assert report.calibrated_eval["valid_games"] == 1697

    # Top recommendations must carry active exploit reasoning & remain 100% Fearless-legal
    assert report.verifier_passed is True
    assert len(report.recommendations) >= 3
    assert any("[EXPLOIT" in r.macro_tempo_note for r in report.recommendations[:3])


def test_custom_10_player_roster_override_and_side_swap() -> None:
    series, _, _, _ = load_series_with_fallback(SAMPLE_PATH, prefer_live=False, stl_data_dir=None)
    blue_r = (
        ActivePlayerSlot("TOP", "Thanatos", ("Jax", "Rumble", "K'Sante")),
        ActivePlayerSlot("JUNGLE", "Blaber", ("Vi", "Skarner", "Xin Zhao")),
        ActivePlayerSlot("MID", "Loki", ("Ahri", "Syndra", "Orianna")),
        ActivePlayerSlot("BOT", "Zven", ("Ezreal", "Ashe", "Kai'Sa")),
        ActivePlayerSlot("SUPPORT", "Vulcan", ("Rell", "Nautilus", "Rakan")),
    )
    red_r = (
        ActivePlayerSlot("TOP", "Impact", ("Renekton", "K'Sante", "Gnar")),
        ActivePlayerSlot("JUNGLE", "UmTi", ("Sejuani", "Maokai", "Vi")),
        ActivePlayerSlot("MID", "APA", ("Taliyah", "Corki", "Ziggs" if False else "Orianna")),
        ActivePlayerSlot("BOT", "Yeon", ("Varus", "Kai'Sa", "Kalista")),
        ActivePlayerSlot("SUPPORT", "CoreJJ", ("Rakan", "Nautilus", "Braum")),
    )
    state = FearlessSeriesState(session_id="t-roster", blue_team="Cloud9 Kia", red_team="Team Liquid")
    state = update_active_rosters(state, blue_r, red_r)
    report = run_scouting_council(state, series)
    names = [p["player_name"] for p in report.ten_player_analysis["blue_players"]]
    assert names == ["Thanatos", "Blaber", "Loki", "Zven", "Vulcan"]

    # Complete a full 20-step game and verify rosters swap when swap_sides_next_game=True
    g1_seq = (
        "Aurora", "Yone", "Kalista", "Azir", "K'Sante", "Zyra",
        "Rumble", "Gnar", "Sejuani", "Skarner", "Ahri", "Orianna",
        "Vi", "Ezreal", "Renata Glasc", "Leona",
        "Varus", "Ashe", "Rell", "Nautilus",
    )
    for c in g1_seq:
        state = apply_draft_action(state, c)
    swapped = complete_game_and_advance(state, winner_side="BLUE", swap_sides_next_game=True)
    assert swapped.blue_team == "Team Liquid"
    assert swapped.blue_roster[0].player_name == "Impact"
    assert swapped.red_roster[0].player_name == "Thanatos"


def test_http_v3_endpoints_mid_draft_roster_autostep_and_import(tmp_path: Path) -> None:
    srv, _ctx = create_server(host="127.0.0.1", port=0, db_path=tmp_path / "v3.db", sample_data_path=SAMPLE_PATH)
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        def post(path: str, body: dict) -> dict:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            try:
                conn.request(
                    "POST",
                    path,
                    body=json.dumps(body).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                )
                resp = conn.getresponse()
                return json.loads(resp.read().decode("utf-8"))
            finally:
                conn.close()

        # 1. Create 3v4 mid-draft preset
        created = post("/api/sessions", {"blue_team": "Cloud9 Kia", "red_team": "Team Liquid", "preset_mid_draft_7picks": True})
        sid = created["session"]["session_id"]
        assert created["council"]["ten_player_analysis"]["locked_total"] == 7

        # 2. Update 10-player roster live
        updated = post(
            f"/api/sessions/{sid}/roster",
            {
                "blue_roster": [{"role": "TOP", "player_name": "Thanatos", "comfort_pool": "Jax, Rumble"}],
                "red_roster": [{"role": "BOT", "player_name": "Yeon", "comfort_pool": "Jinx, Varus"}],
            },
        )
        assert updated["council"]["ten_player_analysis"]["blue_players"][0]["player_name"] == "Thanatos"

        # 3. Auto-step advances draft from Step 18 -> Step 19
        stepped = post(f"/api/sessions/{sid}/auto-step", {})
        assert len(stepped["session"]["current_actions"]) == 18

        # 4. Import snapshot creates a clean clone session
        imported = post("/api/sessions/import", {"session": stepped["session"]})
        assert imported["session"]["session_id"] != sid
        assert len(imported["session"]["current_actions"]) == 18
    finally:
        srv.shutdown()
        srv.server_close()
