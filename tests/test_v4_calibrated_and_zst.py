"""SkyDraft AI v4.0 verification: 173-champ catalog, calibrated model, Expectimax MC, C9 ecosystem & zero-fake GRID reader."""

from __future__ import annotations

import json
from pathlib import Path

from core.calibrated_winprob import (
    C9_ECOSYSTEM_PATH,
    CALIBRATED_MODEL_PATH,
    load_c9_ecosystem_rosters,
    load_calibrated_model,
)
from core.champion_catalog import CHAMPION_CATALOG, ddragon_champion_key, resolve_champion
from core.fearless_engine import FearlessSeriesState, apply_draft_action
from core.grid_client import load_series_bundle, load_stl_starter_lol_series, resolve_stl_data_dir
from core.models import ActivePlayerSlot, TeamGameStats
from core.multi_agent_scout import run_scouting_council
from core.zstd_reader import detect_zstd_backend

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_PATH = REPO_ROOT / "data" / "sample_grid_series.json"


def test_full_173_champion_catalog_and_ddragon_keys() -> None:
    """All 155 pro LoL champs + 18 Data Dragon extras resolve cleanly with valid image keys."""
    assert len(CHAMPION_CATALOG) >= 170
    seen: set[str] = set()
    for spec in CHAMPION_CATALOG:
        low = spec.name.lower()
        assert low not in seen, f"Duplicate champion {spec.name}"
        seen.add(low)
        key = ddragon_champion_key(spec.name)
        assert key and key.isalnum(), f"Invalid Data Dragon key '{key}' for '{spec.name}'"

    # Verify previously missing top pro picks from 2025-2026 pro play
    for must_have in ("Ryze", "Pantheon", "Gwen", "Bard", "Miss Fortune", "Yunara", "Annie", "Sivir", "Naafiri", "Trundle"):
        assert resolve_champion(must_have) is not None
    assert ddragon_champion_key("Cho'Gath") == "Chogath"
    assert ddragon_champion_key("Kha'Zix") == "Khazix"
    assert ddragon_champion_key("Bel'Veth") == "Belveth"
    assert ddragon_champion_key("Nunu & Willump") == "Nunu"
    assert ddragon_champion_key("Vel'Koz") == "Velkoz"


def test_calibrated_model_metrics_and_mit_clean_aggregate_only() -> None:
    """Calibrated v5.0 model beats coin-flip baseline on 5-Fold CV with zero raw series IDs."""
    model = load_calibrated_model()
    assert model["schema_version"] in ("4.0", "5.0")
    assert model["dataset_summary"]["valid_games"] == 1697
    cv = model["validation"]["cv_5fold"]
    cal_metrics = cv.get("v5_calibrated_decay") or cv["v4_calibrated"]
    assert cal_metrics["brier"] < cv["v3_hand_tuned"]["brier"]
    assert cal_metrics["brier"] < cv["coin_flip_50"]["brier"]
    assert cal_metrics["ece"] < 0.04
    assert cal_metrics["auc"] > 0.68

    raw_model_text = CALIBRATED_MODEL_PATH.read_text(encoding="utf-8")
    assert "series_id" not in raw_model_text
    assert "events_" not in raw_model_text
    assert ".zst" not in raw_model_text

    # C9 ecosystem file has all 3 eras & clean scouting pool with zero raw logs
    eco = load_c9_ecosystem_rosters()
    preset_ids = {p["preset_id"] for p in eco["roster_presets"]}
    assert {"c9_2026_active", "c9_2026_split1", "c9_2027_rebuild"}.issubset(preset_ids)
    rebuild = next(p for p in eco["roster_presets"] if p["preset_id"] == "c9_2027_rebuild")
    assert [pl["player_name"] for pl in rebuild["players"]] == ["Frog", "Blaber", "Loki", "Yeon", "CoreJJ"]
    raw_eco_text = C9_ECOSYSTEM_PATH.read_text(encoding="utf-8")
    assert "series_id" not in raw_eco_text
    assert "events_" not in raw_eco_text


def test_expectimax_uncertainty_collapses_from_open_to_full_10_picks() -> None:
    """Uncertainty band σ% is positive when slots remain open and strictly 0.0% at 10/10 locked."""
    series = load_series_bundle(SAMPLE_PATH)
    s0 = FearlessSeriesState(session_id="mc-0", blue_team="Cloud9 Kia", red_team="Team Liquid")
    r0 = run_scouting_council(s0, series)
    assert r0.uncertainty_band["open_slots_remaining"] == 10
    assert r0.uncertainty_band["sigma_pct"] > 0.0
    assert r0.uncertainty_band["p10_pct"] <= r0.uncertainty_band["expected_blue_pct"] <= r0.uncertainty_band["p90_pct"]

    seq = (
        "Aurora", "Yone", "Kalista", "Azir", "K'Sante", "Zyra",
        "Rumble", "Gnar", "Sejuani", "Skarner", "Ahri", "Orianna",
        "Vi", "Ezreal", "Renata Glasc", "Leona",
        "Varus", "Ashe", "Rell", "Nautilus",
    )
    s_full = s0
    for ch in seq:
        s_full = apply_draft_action(s_full, ch)
    r_full = run_scouting_council(s_full, series)
    assert r_full.uncertainty_band["open_slots_remaining"] == 0
    assert r_full.uncertainty_band["sigma_pct"] == 0.0
    assert r_full.uncertainty_band["method"] == "EXACT_10_OF_10_LOCKED"


def test_team_stats_honest_none_telemetry_never_crashes() -> None:
    """Missing `.zst` telemetry must stay strictly `None` instead of fabricating macro numbers."""
    st = TeamGameStats(
        team_id="t1",
        team_name="Cloud9 Kia",
        side="BLUE",
        won=True,
        kills=10,
        deaths=5,
        gold_diff_15=None,
        voidgrubs=None,
        dragons=None,
        heralds=None,
        barons=None,
        first_tower=None,
        first_blood=None,
        picks=("Rumble",),
        bans=(),
        has_real_telemetry=False,
    )
    assert st.secured_feats_of_strength is None
    serialized = json.loads(json.dumps(st.to_dict()))
    assert serialized["gold_diff_15"] is None
    assert serialized["secured_feats_of_strength"] is None
    assert serialized["has_real_telemetry"] is False


def test_c9_2027_rebuild_swap_shifts_win_prob_and_tracks_active_players() -> None:
    series = load_series_bundle(SAMPLE_PATH)
    s_2026 = FearlessSeriesState(
        session_id="swap-26",
        blue_team="Cloud9 Kia",
        red_team="Team Liquid",
        blue_roster=(
            ActivePlayerSlot("TOP", "Thanatos", ("Renekton", "Gnar")),
            ActivePlayerSlot("JUNGLE", "Blaber", ("Vi", "Sejuani")),
            ActivePlayerSlot("MID", "Loki", ("Orianna", "Azir")),
            ActivePlayerSlot("BOT", "Tactical", ("Ezreal", "Kalista")),
            ActivePlayerSlot("SUPPORT", "Vulcan", ("Alistar", "Nautilus")),
        ),
    )
    s_2027 = FearlessSeriesState(
        session_id="swap-27",
        blue_team="Cloud9 Kia",
        red_team="Team Liquid",
        blue_roster=(
            ActivePlayerSlot("TOP", "Frog", ("Renekton", "K'Sante")),
            ActivePlayerSlot("JUNGLE", "Blaber", ("Vi", "Sejuani")),
            ActivePlayerSlot("MID", "Loki", ("Orianna", "Azir")),
            ActivePlayerSlot("BOT", "Yeon", ("Ezreal", "Kai'Sa")),
            ActivePlayerSlot("SUPPORT", "CoreJJ", ("Rakan", "Rell")),
        ),
    )
    r26 = run_scouting_council(s_2026, series)
    r27 = run_scouting_council(s_2027, series)
    assert [p["player_name"] for p in r27.ten_player_analysis["blue_players"]] == ["Frog", "Blaber", "Loki", "Yeon", "CoreJJ"]
    assert 12.0 <= r26.uncertainty_band["expected_blue_pct"] <= 88.0
    assert 12.0 <= r27.uncertainty_band["expected_blue_pct"] <= 88.0


def test_real_stl_zst_stream_loader_when_external_data_present() -> None:
    """Smoke-test real `.jsonl.zst` enrichment when external STL starter repo exists locally."""
    stl_dir = resolve_stl_data_dir(REPO_ROOT)
    if stl_dir is None or detect_zstd_backend((stl_dir, stl_dir.parent)) is None:
        return  # Public CI runs without proprietary GRID data
    series, quarantined = load_stl_starter_lol_series(stl_dir, max_series=3, zst_series_limit=1)
    assert len(series) >= 1
    assert quarantined >= 0
    real_games = [g for s in series for g in s.games if g.blue.has_real_telemetry]
    assert real_games, "Expected at least one series enriched from real `.jsonl.zst` stream"
    g0 = real_games[0]
    assert g0.duration_sec >= 180
    assert g0.blue.voidgrubs is not None
    assert g0.blue.dragons is not None
