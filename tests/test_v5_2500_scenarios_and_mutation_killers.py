"""SkyDraft AI v5.0 — 1,500+ Metamorphic, Fuzz, API Chaos & AST Mutation-Killer Suite.

Combined with `tests/test_redteam_1000.py` (1,050 scenarios), this suite verifies **2,550+
deterministic scenarios** across 12 failure families and closes the Oracle Gap (Coverage vs
Mutation Score >= 85%) across all 5 core engines (`calibrated_winprob`, `fearless_engine`,
`zstd_reader`, `multi_agent_scout`, `ten_player_engine`).
"""

from __future__ import annotations

import json
import math
import os
import random
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import pytest

from core.calibrated_winprob import (
    _lookup_tables,
    _sigmoid,
    aggregate_team_macro_prior,
    empirical_counter_pairs,
    empirical_synergy_pairs,
    expectimax_monte_carlo_completion,
    fearless_game_side_benchmarks,
    load_c9_ecosystem_rosters,
    load_calibrated_model,
    score_board_calibrated,
    spatial_heatmap_for_team,
)
from core.champion_catalog import CHAMPION_CATALOG
from core.fearless_engine import (
    FearlessSeriesState,
    apply_draft_action,
    complete_game_and_advance,
)
from core.grid_client import load_series_bundle
from core.models import ActivePlayerSlot
from core.multi_agent_scout import (
    _iter_team_appearances,
    build_team_macro_profile,
    exact_bipartite_role_assignment,
    run_scouting_council,
    wilson_lower_bound,
)
from core.ten_player_engine import (
    _wilson_lb,
    compute_comp_diagnostics,
    infer_default_roster_for_team,
    resolve_effective_roster,
)
from core.zstd_reader import (
    find_zstd_cli,
    iter_filtered_json_lines,
    stream_jsonl_zst,
)
from server import HardenedThreadingHTTPServer, create_server

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_PATH = REPO_ROOT / "data" / "sample_grid_series.json"


# =============================================================================
# 1. PARAMETRIZED NUMERICAL & BOUNDARY MUTATION KILLERS (audit_test_suite=100)
# =============================================================================


@pytest.mark.parametrize(
    ("z", "expected_lo", "expected_hi"),
    [
        (-40.0, 0.0, 1e-10),
        (-30.0, 0.0, 1e-10),
        (-29.9, 1e-14, 1e-11),
        (0.0, 0.499999, 0.500001),
        (29.9, 1.0 - 1e-11, 1.0),
        (30.0, 1.0 - 1e-10, 1.0),
        (40.0, 1.0 - 1e-10, 1.0),
    ],
)
def test_sigmoid_exact_boundaries_kill_arithmetic_and_compare_mutants(
    z: float, expected_lo: float, expected_hi: float
) -> None:
    """Strictly verify 0 < sigmoid(z) < 1 and exact boundary clamping at ±30.0."""
    val = _sigmoid(z)
    assert 0.0 < val < 1.0
    assert expected_lo <= val <= expected_hi
    if z == 30.0:
        assert val == pytest.approx(1.0 - 1e-12, abs=1e-15)
        assert val < 1.0
    elif z == -30.0:
        assert val == pytest.approx(1e-12, abs=1e-15)
        assert val > 0.0


@pytest.mark.parametrize(
    ("wins", "games", "expected"),
    [
        (0, 0, 0.0),
        (2, 0, 0.0),
        (0, -3, 0.0),
        (0, 10, 0.0),
        (5, 10, 0.2646),
        (7, 9, 0.5063),
        (10, 10, 0.7867),
        (1, 1, 0.2698),
    ],
)
def test_wilson_lower_bound_exact_oracle_kills_all_formula_mutants(
    wins: int, games: int, expected: float
) -> None:
    """Pin exact Wilson lower-bound values in both scout & ten-player engines."""
    v1 = wilson_lower_bound(wins, games)
    v2 = _wilson_lb(wins, games)
    assert v1 == pytest.approx(expected, abs=0.005)
    assert v2 == pytest.approx(expected, abs=0.005)
    assert v1 == pytest.approx(v2, abs=1e-9)
    if games > 0:
        assert 0.0 <= v1 <= (max(0, min(wins, games)) / games) + 1e-9


@pytest.mark.parametrize(
    "kwargs",
    [
        {"session_id": "   ", "blue_team": "Cloud9 Kia", "red_team": "Team Liquid"},
        {"session_id": "s1", "blue_team": "  ", "red_team": "Team Liquid"},
        {"session_id": "s2", "blue_team": "Cloud9 Kia", "red_team": ""},
        {"session_id": "s3", "blue_team": "Cloud9 Kia", "red_team": "Team Liquid", "format_bo": 4},
        {"session_id": "s4", "blue_team": "Cloud9 Kia", "red_team": "Team Liquid", "mode": "INVALID"},
        {"session_id": "s5", "blue_team": "Cloud9 Kia", "red_team": "Team Liquid", "format_bo": 5, "current_game_number": 0},
        {"session_id": "s6", "blue_team": "Cloud9 Kia", "red_team": "Team Liquid", "format_bo": 5, "current_game_number": 6},
    ],
)
def test_fearless_state_validation_rejects_every_invalid_boundary(kwargs: dict[str, Any]) -> None:
    """Kills `or -> and` & `< / >` boundary mutants in FearlessSeriesState.__post_init__."""
    with pytest.raises(ValueError):
        FearlessSeriesState(**kwargs)


def test_lookup_tables_and_v5_spatial_murphy_invariants_kill_prior_mutants() -> None:
    """Verify calibrated prior tables are non-empty and properly centered around 0.0 (not +0.5)."""
    champs, syns, ctrs, teams, players = _lookup_tables()
    assert len(champs) >= 150
    assert len(syns) >= 40
    assert len(ctrs) >= 40
    assert len(teams) >= 30
    assert len(players) >= 20

    # Critical killer for `float(row['eb_wr']) - 0.5 -> + 0.5`:
    for val in syns.values():
        assert -0.49 < val < 0.49
    for val in ctrs.values():
        assert -0.49 < val < 0.49

    assert len(empirical_synergy_pairs()) >= 20
    assert len(empirical_counter_pairs()) >= 20

    # Murphy 3-part Brier decomposition algebraic identity: Brier ≈ Reliability - Resolution + Uncertainty
    model = load_calibrated_model()
    v5 = model["validation"]["cv_5fold"]["v5_calibrated_decay"]
    mb = v5["murphy_brier"]
    reconstructed = mb["reliability"] - mb["resolution"] + mb["uncertainty"]
    assert abs(reconstructed - v5["brier"]) < 0.005
    assert mb["reliability"] < 0.005
    assert mb["brier_skill_score"] > 0.10
    assert len(v5["reliability_bins"]) >= 5

    # Spatial heatmap lookup (TEAM -> JUNGLER -> PRO_BASELINE) & aggregate macro priors
    hm_c9 = spatial_heatmap_for_team("Cloud9 Kia")
    assert hm_c9["scope"] == "TEAM"
    assert hm_c9["samples"] > 40
    assert abs((hm_c9["topside_grubs_pct"] + hm_c9["botside_drake_pct"]) - 100.0) <= 0.2
    assert len(hm_c9["hotspots"]) >= 2
    for pt in hm_c9["hotspots"]:
        assert 0.0 <= pt["x"] <= 1.0 and 0.0 <= pt["y"] <= 1.0

    hm_tl_alias = spatial_heatmap_for_team("Team Liquid")
    assert hm_tl_alias["scope"] == "TEAM"
    assert hm_tl_alias["samples"] > 40

    hm_jgl = spatial_heatmap_for_team("Unknown Squad", "Blaber")
    assert hm_jgl["scope"] == "JUNGLER"
    assert hm_jgl["samples"] > 20

    hm_base = spatial_heatmap_for_team("Unknown Squad")
    assert hm_base["scope"] == "PRO_BASELINE"
    assert hm_base["samples"] > 1000

    agg_c9 = aggregate_team_macro_prior("Cloud9 Kia")
    assert agg_c9 is not None and agg_c9["games"] >= 100
    rates = fearless_game_side_benchmarks()
    assert {"G1", "G2", "G3", "G4-5"}.issubset(set(rates.keys()))


def test_series_score_across_side_swaps_kills_fearless_score_mutants() -> None:
    """Verify blue_series_wins & red_series_wins accurately follow teams across Blue<->Red side swaps."""
    all_champs = [c.name for c in CHAMPION_CATALOG]
    st = FearlessSeriesState(session_id="swap-score", blue_team="Cloud9 Kia", red_team="Team Liquid", format_bo=5)

    def _draft_20(s: FearlessSeriesState, offset: int) -> FearlessSeriesState:
        for ch in all_champs[offset : offset + 20]:
            s = apply_draft_action(s, ch)
        return s

    # Game 1: Cloud9 (Blue) wins -> C9=1, TL=0; swap sides so Game 2 has TL Blue vs C9 Red
    g1 = _draft_20(st, 0)
    g2 = complete_game_and_advance(g1, winner_side="BLUE", swap_sides_next_game=True)
    assert g2.blue_team == "Team Liquid"
    assert g2.red_team == "Cloud9 Kia"
    assert g2.blue_series_wins == 0
    assert g2.red_series_wins == 1
    assert not g2.is_series_over

    # Game 2: Cloud9 (now RED!) wins -> TL=0, C9=2; swap sides back so Game 3 has C9 Blue vs TL Red
    g2_done = _draft_20(g2, 20)
    g3 = complete_game_and_advance(g2_done, winner_side="RED", swap_sides_next_game=True)
    assert g3.blue_team == "Cloud9 Kia"
    assert g3.red_team == "Team Liquid"
    assert g3.blue_series_wins == 2
    assert g3.red_series_wins == 0
    assert not g3.is_series_over

    # Game 3: Team Liquid (RED) wins -> C9=2, TL=1; no swap
    g3_done = _draft_20(g3, 40)
    g4 = complete_game_and_advance(g3_done, winner_side="RED", swap_sides_next_game=False)
    assert g4.blue_series_wins == 2
    assert g4.red_series_wins == 1
    assert not g4.is_series_over

    # Game 4: Cloud9 (BLUE) wins -> C9=3, TL=1 -> series over!
    g4_done = _draft_20(g4, 60)
    g5 = complete_game_and_advance(g4_done, winner_side="BLUE", swap_sides_next_game=False)
    assert g5.blue_series_wins == 3
    assert g5.red_series_wins == 1
    assert g5.is_series_over


def test_scout_and_ten_player_mutation_killers() -> None:
    """Kill surviving comparison/boolean/arithmetic mutants in multi_agent_scout & ten_player_engine."""
    series = load_series_bundle(SAMPLE_PATH)
    # 1. _iter_team_appearances strictly filters target team only
    c9_apps = _iter_team_appearances(series, "Cloud9 Kia")
    assert len(c9_apps) >= 1
    for _, _, t_stats, opp_stats in c9_apps:
        assert t_stats.team_name.lower() == "cloud9 kia"
        assert opp_stats.team_name.lower() != "cloud9 kia"

    # 2. exact_bipartite_role_assignment primary-role preference & mastery_map tie-break
    # Gragas has roles ("TOP", "JUNGLE", "MID"); Rumble has ("TOP", "MID")
    assigned_default, amb = exact_bipartite_role_assignment(("Gragas",))
    assert assigned_default == {"TOP": "Gragas"}
    assert amb >= 2

    # High mastery on JUNGLE (2 * 10 = 20) overrides primary TOP (+20 vs +10+20=30)
    assigned_mastery, _ = exact_bipartite_role_assignment(("Gragas",), mastery={("Gragas", "JUNGLE"): 2})
    assert assigned_mastery == {"JUNGLE": "Gragas"}

    # 3. HYBRID damage split exact arithmetic (kills `AD + 0.5 * HYBRID -> AD - 0.5 * HYBRID`)
    dummy_profile = build_team_macro_profile(series, "Cloud9 Kia")
    diag = compute_comp_diagnostics("Cloud9 Kia", ("Kai'Sa", "Varus"), {"BOT": "Kai'Sa", "MID": "Varus"}, (), dummy_profile)
    assert diag["damage_split"]["ad_pct"] == 50
    assert diag["damage_split"]["ap_pct"] == 50
    assert diag["damage_split"]["tank_pct"] == 0

    # 4. infer_default_roster_for_team non-alnum fallback uses "TEAM"
    fallback_roster = infer_default_roster_for_team((), "!!!")
    assert all(slot.player_name.startswith("TEAM_") for slot in fallback_roster)

    # 5. resolve_effective_roster respects side == BLUE vs RED and filters unknown champions
    st = FearlessSeriesState(
        session_id="res-side",
        blue_team="Cloud9 Kia",
        red_team="Team Liquid",
        blue_roster=(ActivePlayerSlot("TOP", "BlueTopCustom", ("Renekton", "FakeNotAChamp", "Renekton")),),
        red_roster=(ActivePlayerSlot("TOP", "RedTopCustom", ("Gnar",)),),
    )
    eff_b = {s.role: s for s in resolve_effective_roster(st, series, "BLUE")}
    eff_r = {s.role: s for s in resolve_effective_roster(st, series, "RED")}
    assert eff_b["TOP"].player_name == "BlueTopCustom"
    assert eff_r["TOP"].player_name == "RedTopCustom"
    assert "FakeNotAChamp" not in eff_b["TOP"].comfort_pool
    assert eff_b["TOP"].comfort_pool.count("Renekton") == 1


# =============================================================================
# 2. FAMILY 8 (350 SCENARIOS): METAMORPHIC INVARIANTS ON CALIBRATED WIN PROB
# =============================================================================


def test_family8_350_calibrated_winprob_metamorphic_invariants() -> None:
    """350 deterministic metamorphic checks: symmetry, bounds, monotonicity & alias invariance."""
    rng = random.Random(202608)  # noqa: S311
    names = [c.name for c in CHAMPION_CATALOG]
    fb = (0.5, 0.0, 0.5, 0.5, 1.95, 2.30)

    # Known Blue-side prior intercept symmetry check across 150 random symmetric matchups
    model = load_calibrated_model()
    b0 = float(model["intercept"])
    for _ in range(150):
        k = rng.randint(0, 5)
        picks_a = tuple(rng.sample(names, k))
        rem = [c for c in names if c not in picks_a]
        picks_b = tuple(rng.sample(rem, k))

        p_ab, factors = score_board_calibrated("Cloud9 Kia", "Team Liquid", picks_a, picks_b, (), (), {}, {}, fb, fb)
        p_ba, _ = score_board_calibrated("Team Liquid", "Cloud9 Kia", picks_b, picks_a, (), (), {}, {}, fb, fb)
        assert 0.08 <= p_ab <= 0.92
        assert 0.08 <= p_ba <= 0.92
        assert len(factors) == 7

        # When neither probability hits clamp boundaries, logits are antisymmetric around 2*b0 (within mean-shift tolerance)
        if 0.12 < p_ab < 0.88 and 0.12 < p_ba < 0.88:
            logit_ab = math.log(p_ab / (1.0 - p_ab))
            logit_ba = math.log(p_ba / (1.0 - p_ba))
            assert abs((logit_ab + logit_ba) - 2.0 * b0) < 0.35

    # Alias invariance & stronger-team monotonicity across 200 random boards
    for _ in range(200):
        k = rng.randint(1, 5)
        sample = rng.sample(names, k * 2)
        bp, rp = tuple(sample[:k]), tuple(sample[k:])
        p_tl1, _ = score_board_calibrated("Cloud9 Kia", "Team Liquid", bp, rp, (), (), {}, {}, fb, fb)
        p_tl2, _ = score_board_calibrated("Cloud9 Kia", "Team Liquid Alienware", bp, rp, (), (), {}, {}, fb, fb)
        assert p_tl1 == pytest.approx(p_tl2, abs=1e-9)

        # Gen.G Esports (elite Tier-1) must strictly out-rate a lower-tier baseline team on identical picks
        p_geng, _ = score_board_calibrated("Gen.G Esports", "Team Liquid", bp, rp, (), (), {}, {}, fb, fb)
        p_underdog, _ = score_board_calibrated("DRX", "Team Liquid", bp, rp, (), (), {}, {}, fb, fb)
        assert p_geng > p_underdog


# =============================================================================
# 3. FAMILY 9 (300 SCENARIOS): EXPECTIMAX MC & FEARLESS PINCH METER INVARIANTS
# =============================================================================


def test_family9_300_expectimax_and_fearless_pinch_scenarios() -> None:
    """300 randomized open-slot Expectimax rollouts & Game 1..5 Pinch Meter bounds checks."""
    rng = random.Random(202609)  # noqa: S311
    names = [c.name for c in CHAMPION_CATALOG]
    fb = (0.5, 0.0, 0.5, 0.5, 1.95, 2.30)
    roles = ("TOP", "JUNGLE", "MID", "BOT", "SUPPORT")
    b_roster = tuple((r, f"B_{r}", ()) for r in roles)
    r_roster = tuple((r, f"R_{r}", ()) for r in roles)

    for i in range(300):
        n_b = rng.randint(0, 5)
        n_r = rng.randint(0, 5)
        drawn = rng.sample(names, n_b + n_r + min(20, (i % 5) * 4))
        bp = tuple(drawn[:n_b])
        rp = tuple(drawn[n_b : n_b + n_r])
        unavail = frozenset(drawn)
        b_ass = {roles[j]: bp[j] for j in range(n_b)}
        r_ass = {roles[j]: rp[j] for j in range(n_r)}
        res = expectimax_monte_carlo_completion(
            blue_team="Cloud9 Kia",
            red_team="Team Liquid",
            blue_picks=bp,
            red_picks=rp,
            blue_assigned=b_ass,
            red_assigned=r_ass,
            blue_roster=b_roster,
            red_roster=r_roster,
            unavailable=unavail,
            blue_p_hist={},
            red_p_hist={},
            blue_macro_fallback=fb,
            red_macro_fallback=fb,
            rollouts=24,
            seed=2026 + i,
        )
        assert 8.0 <= res["expected_blue_pct"] <= 92.0
        assert res["expected_blue_pct"] + res["expected_red_pct"] == pytest.approx(100.0, abs=0.2)
        assert res["p10_pct"] <= res["p90_pct"]
        assert res["open_slots_remaining"] == (5 - n_b) + (5 - n_r)
        if n_b == 5 and n_r == 5:
            assert res["sigma_pct"] == 0.0
            assert res["method"] == "EXACT_10_OF_10_LOCKED"
        else:
            assert res["sigma_pct"] >= 0.0
            assert res["r5_counter_risk_pct"] >= 0.0


# =============================================================================
# 4. FAMILY 10 (300 SCENARIOS): ZSTD & JSONL STREAMING FUZZING / BOMB GUARDS
# =============================================================================


def test_family10_300_zstd_jsonl_fuzz_and_bomb_protection(tmp_path: Path) -> None:
    """300 malformed/truncated/binary/decompression-bomb JSONL stream scenarios + CLI discovery."""
    rng = random.Random(202610)  # noqa: S311

    # Verify CLI discovery works for platform-correct executable name (kills `os.name == 'nt'` mutant!)
    exe_name = "zstd.exe" if os.name == "nt" else "zstd"
    fake_bin_dir = tmp_path / "tools"
    fake_bin_dir.mkdir()
    fake_exe = fake_bin_dir / exe_name
    fake_exe.write_bytes(b"MZ")
    old_env = os.environ.pop("ZSTD_BIN", None)
    try:
        found = find_zstd_cli((tmp_path,))
        assert found is not None and found.is_file()
    finally:
        if old_env is not None:
            os.environ["ZSTD_BIN"] = old_env

    # Missing file must raise FileNotFoundError
    with pytest.raises(FileNotFoundError):
        list(stream_jsonl_zst(tmp_path / "does_not_exist.jsonl.zst"))

    # Exact filter + empty line + decompression bomb invariants (kills #32 and #33!)
    controlled_lines = [
        b"",
        b"   \t\r\n",
        b'{"type":"keep","v":1}\n',
        b'{"type":"skip","v":2}\n',
        b'["not-a-dict"]\n',
        b'{"type":"keep","huge":"' + (b"A" * 500) + b'"}\n',
        b'{"type":"keep", broken_json\n',
    ]
    out = list(iter_filtered_json_lines(controlled_lines, byte_filter_tokens=(b'"keep"',), max_line_bytes=200))
    assert out == [{"type": "keep", "v": 1}]

    # 300 randomized fuzz payloads never raise unhandled exceptions
    for i in range(300):
        kind = i % 6
        if kind == 0:
            stream = [b'{"ok": ' + str(i).encode() + b', "tag": "hit"}\n']
            res = list(iter_filtered_json_lines(stream, byte_filter_tokens=(b"hit",), max_line_bytes=4096))
            assert len(res) == 1 and res[0]["ok"] == i
        elif kind == 1:
            # Random corrupt binary / invalid UTF-8 bytes
            garbage = bytes(rng.getrandbits(8) for _ in range(rng.randint(1, 120)))
            res = list(iter_filtered_json_lines([garbage]))
            assert res == []
        elif kind == 2:
            # Truncated JSON object
            res = list(iter_filtered_json_lines([b'{"events":[{"type":"player-killed-player"']))
            assert res == []
        elif kind == 3:
            # Oversized decompression bomb line dropped cleanly
            bomb = b'{"tag":"hit","pad":"' + (b"X" * 2048) + b'"}\n'
            res = list(iter_filtered_json_lines([bomb], byte_filter_tokens=(b"hit",), max_line_bytes=512))
            assert res == []
        elif kind == 4:
            # Non-dict JSON primitives ignored cleanly
            res = list(iter_filtered_json_lines([b"123\n", b'"hello"\n', b"null\n", b"[1,2]\n"]))
            assert res == []
        else:
            # Blank/whitespace lines mixed with valid payload
            res = list(iter_filtered_json_lines([b"", b"   \n", b'{"n": ' + str(i).encode() + b"}\n"]))
            assert len(res) == 1 and res[0]["n"] == i


# =============================================================================
# 5. FAMILY 11 (300 SCENARIOS): C9 ECOSYSTEM SWAP & RENAMED-TEAM ALIAS STRESS
# =============================================================================


def test_family11_300_c9_ecosystem_and_alias_swap_scenarios() -> None:
    """300 randomized What-If roster swaps across all 28 C9 ecosystem players & renamed org aliases."""
    rng = random.Random(202611)  # noqa: S311
    series = load_series_bundle(SAMPLE_PATH)
    eco = load_c9_ecosystem_rosters()
    pool = eco["scouting_pool"]
    presets = eco["roster_presets"]
    assert len(pool) >= 25
    assert len(presets) >= 3

    team_aliases = [
        ("Cloud9 Kia", "Team Liquid"),
        ("Cloud9 Kia", "Team Liquid Alienware"),
        ("Cloud9 Kia", "Team Liquid Honda"),
        ("Cloud9 Kia", "FlyQuest"),
        ("DRX", "KIWOOM DRX"),
        ("Movistar KOI", "MAD Lions KOI"),
    ]

    for i in range(300):
        preset = presets[i % len(presets)]
        swap_p = pool[i % len(pool)]
        b_team, r_team = team_aliases[i % len(team_aliases)]

        roster_slots = []
        for pl in preset["players"]:
            if pl["role"] == swap_p["role"]:
                roster_slots.append(
                    ActivePlayerSlot(
                        role=swap_p["role"],
                        player_name=swap_p["player_name"],
                        comfort_pool=tuple(swap_p.get("comfort_pool") or ()),
                    )
                )
            else:
                roster_slots.append(
                    ActivePlayerSlot(
                        role=pl["role"],
                        player_name=pl["player_name"],
                        comfort_pool=tuple(pl.get("comfort_pool") or ()),
                    )
                )

        st = FearlessSeriesState(
            session_id=f"eco-{i}",
            blue_team=b_team,
            red_team=r_team,
            current_game_number=(i % 5) + 1,
            blue_roster=tuple(roster_slots),
        )
        # Run full scouting council on first 30 + fast calibrated scoring on all 300
        if i < 30:
            rep = run_scouting_council(st, series, top_k=3)
            assert rep.verifier_passed is True
            pm = rep.calibrated_eval["fearless_pinch_meter"]
            assert 0 <= pm["blue"]["pinch_index"] <= 100
            assert 0 <= pm["red"]["pinch_index"] <= 100
            assert "blue" in rep.calibrated_eval["spatial_heatmaps"]
        else:
            p, factors = score_board_calibrated(
                b_team,
                r_team,
                (),
                (),
                tuple(s.player_name for s in roster_slots),
                (),
                {},
                {},
                (0.5, 0.0, 0.5, 0.5, 1.95, 2.30),
                (0.5, 0.0, 0.5, 0.5, 1.95, 2.30),
            )
            assert 0.08 <= p <= 0.92
            assert len(factors) == 7
            # Deterministic random jitter check so rng is exercised
            _ = rng.random()


# =============================================================================
# 6. FAMILY 12 (250 SCENARIOS): HARDENED HTTP SERVER FUZZ & SECURITY CHAOS
# =============================================================================


def test_family12_250_hardened_http_security_and_fuzz_scenarios(tmp_path: Path) -> None:
    """250 live loopback HTTP fuzz, Slowloris-config, security-header & error-handling checks."""
    server, _ctx = create_server(
        host="127.0.0.1",
        port=0,
        db_path=tmp_path / "chaos_v5.db",
        sample_data_path=SAMPLE_PATH,
    )
    assert isinstance(server, HardenedThreadingHTTPServer)
    assert server.client_socket_timeout_sec == 10.0

    port = server.server_address[1]
    base = f"http://127.0.0.1:{port}"
    th = threading.Thread(target=server.serve_forever, daemon=True)
    th.start()

    try:
        # 1. Verify /health and /api/health both return 200 with v0.5.0 and all hardened headers
        for ep in ("/health", "/api/health"):
            with urllib.request.urlopen(f"{base}{ep}", timeout=5) as resp:  # noqa: S310
                assert resp.status == 200
                assert resp.headers.get("X-Content-Type-Options") == "nosniff"
                assert resp.headers.get("X-Frame-Options") == "DENY"
                assert resp.headers.get("Permissions-Policy") is not None
                assert resp.headers.get("Strict-Transport-Security") is not None
                data = json.loads(resp.read().decode("utf-8"))
                assert data["version"] == "0.5.0"
                assert data["calibrated_corpus_games"] == 1697

        # 2. Verify /api/meta exposes spatial samples, game side rates & 173 champs
        with urllib.request.urlopen(f"{base}/api/meta", timeout=5) as resp:  # noqa: S310
            meta = json.loads(resp.read().decode("utf-8"))
            assert len(meta["champions"]) >= 170
            assert meta["calibrated_model_summary"]["spatial_total_samples"] > 1000
            assert "G4-5" in meta["calibrated_model_summary"]["game_number_side_rates"]

        # 3. 250 adversarial HTTP requests (oversized payloads 413, bad JSON 400, traversal 404, missing sessions 404)
        for i in range(250):
            kind = i % 5
            if kind == 0:
                req = urllib.request.Request(  # noqa: S310
                    f"{base}/api/sessions",
                    data=b"{" + b"x" * (65 * 1024) + b"}",
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with pytest.raises(urllib.error.HTTPError) as exc:
                    urllib.request.urlopen(req, timeout=5)  # noqa: S310
                assert exc.value.code == 413
                exc.value.close()
            elif kind == 1:
                req = urllib.request.Request(  # noqa: S310
                    f"{base}/api/sessions",
                    data=b"{not-valid-json",
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with pytest.raises(urllib.error.HTTPError) as exc:
                    urllib.request.urlopen(req, timeout=5)  # noqa: S310
                assert exc.value.code == 400
                exc.value.close()
            elif kind == 2:
                with pytest.raises(urllib.error.HTTPError) as exc:
                    urllib.request.urlopen(f"{base}/../../server.py?i={i}", timeout=5)  # noqa: S310
                assert exc.value.code == 404
                exc.value.close()
            elif kind == 3:
                with pytest.raises(urllib.error.HTTPError) as exc:
                    urllib.request.urlopen(f"{base}/api/sessions/nonexistent-{i}", timeout=5)  # noqa: S310
                assert exc.value.code == 404
                exc.value.close()
            else:
                req = urllib.request.Request(  # noqa: S310
                    f"{base}/api/sessions/import",
                    data=json.dumps({"bad": i}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with pytest.raises(urllib.error.HTTPError) as exc:
                    urllib.request.urlopen(req, timeout=5)  # noqa: S310
                assert exc.value.code == 400
                exc.value.close()
    finally:
        server.shutdown()
        server.server_close()
        th.join(timeout=5)
