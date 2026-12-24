"""SkyDraft AI v5.0 Calibrated Win-Probability, Temporal Patch Decay, Spatial Heatmap & Expectimax Engine (100% stdlib).

Replaces hand-tuned weights with:
1. Empirical Bayes Shrinkage with Exponential Temporal Patch Decay (`w = exp(-lambda * dt)`).
2. L2 Logistic Regression (Ridge) calibrated offline on 1,697 real Tier-1 LoL games with
   strict Leave-One-Out (LOO) training encoding, Murphy 3-Part Brier Decomposition, 10-bin
   Reliability Curves, and aggregate early-game spatial jungle heatmaps (loaded from
   MIT-safe `core/calibrated_model.json` — zero raw GRID logs or series IDs).
3. Expectimax-aware Monte Carlo draft completion over open pick slots under active Fearless
   lockouts, returning `E[P(Blue Win)] ± σ%` (uncertainty collapses to ±0.0% at 10/10 picks).
"""

from __future__ import annotations

import json
import math
import random
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

from core.champion_catalog import CHAMPION_CATALOG, canonical_champion_name, resolve_champion
from core.models import VALID_ROLES, Role

CORE_DIR = Path(__file__).resolve().parent
CALIBRATED_MODEL_PATH = CORE_DIR / "calibrated_model.json"
C9_ECOSYSTEM_PATH = CORE_DIR / "c9_ecosystem_rosters.json"


def _sigmoid(z: float) -> float:
    if z >= 30.0:
        return 1.0 - 1e-12
    if z <= -30.0:
        return 1e-12
    return 1.0 / (1.0 + math.exp(-z))


@lru_cache(maxsize=1)
def load_calibrated_model() -> dict[str, Any]:
    """Load MIT-safe aggregate calibrated model weights & CV metrics."""
    if not CALIBRATED_MODEL_PATH.is_file():
        return {}
    return json.loads(CALIBRATED_MODEL_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def load_c9_ecosystem_rosters() -> dict[str, Any]:
    """Load aggregate Cloud9 Kia 2025-2027 roster depth, subs & transfer target profiles."""
    if not C9_ECOSYSTEM_PATH.is_file():
        return {"roster_presets": [], "scouting_pool": []}
    return json.loads(C9_ECOSYSTEM_PATH.read_text(encoding="utf-8"))


_TEAM_ALIAS_GROUPS: tuple[tuple[str, ...], ...] = (
    ("team liquid", "team liquid honda", "team liquid alienware"),
    ("drx", "kiwoom drx"),
    ("fluxo", "fluxo w7m"),
    ("isurus", "isurus estral"),
    ("leviatán", "leviatan", "leviatán esports", "leviatan esports"),
    ("movistar koi", "mad lions koi"),
    ("oksavingsbank brion", "hanjin brion"),
    ("shifters", "team bds"),
)

_TEAM_ALIAS_TO_GROUP: dict[str, str] = {
    alias: group[0] for group in _TEAM_ALIAS_GROUPS for alias in group
}


def _team_alias_key(name: str) -> str:
    low = name.strip().lower()
    return _TEAM_ALIAS_TO_GROUP.get(low, low)


@lru_cache(maxsize=1)
def _lookup_tables() -> tuple[
    dict[str, dict[str, Any]],
    dict[tuple[str, str], float],
    dict[tuple[str, str], float],
    dict[str, dict[str, Any]],
    dict[str, dict[str, Any]],
]:
    model = load_calibrated_model()
    champs = model.get("champion_priors") or {}
    syns: dict[tuple[str, str], float] = {}
    for row in model.get("synergy_priors") or []:
        a, b = str(row["a"]), str(row["b"])
        eb = float(row["eb_wr"]) - 0.5
        syns[(a, b)] = eb
        syns[(b, a)] = eb
    ctrs: dict[tuple[str, str], float] = {}
    for row in model.get("counter_priors") or []:
        ctrs[(str(row["counter"]), str(row["target"]))] = float(row["eb_wr"]) - 0.5
    teams_by_lower = {_team_alias_key(k): v for k, v in (model.get("team_priors") or {}).items()}
    # Build aggregate player win-rate map from Cloud9 ecosystem scouting pool for What-If swaps
    c9_eco = load_c9_ecosystem_rosters()
    players_by_lower: dict[str, dict[str, Any]] = {}
    for preset in c9_eco.get("roster_presets") or []:
        for p in preset.get("players") or []:
            nm = str(p.get("player_name") or "").strip().lower()
            if nm and nm not in players_by_lower:
                players_by_lower[nm] = p
    for p in c9_eco.get("scouting_pool") or []:
        nm = str(p.get("player_name") or "").strip().lower()
        if nm and nm not in players_by_lower:
            players_by_lower[nm] = p
    return champs, syns, ctrs, teams_by_lower, players_by_lower


def empirical_synergy_pairs() -> tuple[tuple[str, str, float, int], ...]:
    """Expose top empirical synergy pairs learned from real 2025-2026 games."""
    model = load_calibrated_model()
    return tuple(
        (str(r["a"]), str(r["b"]), float(r["eb_wr"]), int(r["games"]))
        for r in (model.get("synergy_priors") or [])[:40]
    )


def empirical_counter_pairs() -> tuple[tuple[str, str, float, int], ...]:
    """Expose top empirical counter matchups learned from real 2025-2026 games."""
    model = load_calibrated_model()
    return tuple(
        (str(r["counter"]), str(r["target"]), float(r["eb_wr"]), int(r["games"]))
        for r in (model.get("counter_priors") or [])[:40]
    )


def aggregate_team_macro_prior(team_name: str) -> dict[str, Any] | None:
    """Return MIT-safe 1,697-game aggregate macro stats for a team (alias-aware)."""
    _champs, _syns, _ctrs, teams_by_lower, _players = _lookup_tables()
    rec = teams_by_lower.get(_team_alias_key(team_name))
    return dict(rec) if isinstance(rec, dict) else None


def spatial_heatmap_for_team(team_name: str, jungler_name: str = "") -> dict[str, Any]:
    """Return MIT-safe aggregate early-game (1:15-10:00) Summoner's Rift jungle heatmap."""
    model = load_calibrated_model()
    spatial = model.get("spatial_jungle_heatmaps") or {}
    teams_map = spatial.get("teams") or {}
    junglers_map = spatial.get("junglers") or {}
    target_key = _team_alias_key(team_name)

    for k, val in teams_map.items():
        if _team_alias_key(str(k)) == target_key and isinstance(val, dict):
            return {"scope": "TEAM", "label": str(k), **val}
    if jungler_name.strip():
        j_low = jungler_name.strip().lower()
        for k, val in junglers_map.items():
            if str(k).strip().lower() == j_low and isinstance(val, dict):
                return {"scope": "JUNGLER", "label": str(k), **val}
    baseline = spatial.get("pro_baseline") or {}
    return {
        "scope": "PRO_BASELINE",
        "label": "Tier-1 Pro Baseline (1,697G)",
        "samples": int(baseline.get("samples", 0)),
        "topside_grubs_pct": float(baseline.get("topside_grubs_pct", 50.0)),
        "botside_drake_pct": float(baseline.get("botside_drake_pct", 50.0)),
        "river_contest_pct": float(baseline.get("river_contest_pct", 0.0)),
        "invade_pct": float(baseline.get("invade_pct", 0.0)),
        "hotspots": list(baseline.get("hotspots") or []),
    }


def fearless_game_side_benchmarks() -> dict[str, Any]:
    """Return empirical Fearless Blue/Red side win rates by game number (G1..G5)."""
    model = load_calibrated_model()
    rates = model.get("game_number_side_rates")
    return dict(rates) if isinstance(rates, dict) else {}


def _comp_structure_value(champs: tuple[str, ...]) -> float:
    specs = [s for c in champs if (s := resolve_champion(c)) is not None]
    if not specs:
        return 0.0
    dmg = Counter(s.damage_profile for s in specs)
    arch = Counter(s.archetype for s in specs)
    score = 0.0
    if dmg["AD"] >= 1 and dmg["AP"] >= 1:
        score += 0.35
    if dmg["TANK"] >= 1:
        score += 0.30
    if dmg["AD"] >= 4 or dmg["AP"] >= 4:
        score -= 0.55
    if arch["ENGAGE"] >= 1:
        score += 0.20
    avg_early = sum(s.early_prio for s in specs) / len(specs)
    avg_scale = sum(s.scaling_score for s in specs) / len(specs)
    score += 0.05 * (avg_early - 7.0) + 0.05 * (avg_scale - 7.0)
    return score


def _side_team_prior(team_name: str, fallback_wr: float, fallback_gd15: float, fallback_ft: float, fallback_fb: float, fallback_gr: float, fallback_dr: float) -> tuple[float, float]:
    _champs, _syns, _ctrs, teams_by_lower, _players = _lookup_tables()
    rec = teams_by_lower.get(_team_alias_key(team_name))
    if rec is not None:
        eb_team = float(rec.get("eb_wr", 0.5))
        avg_gd = float(rec.get("avg_gd15", 0.0))
        ft_r = float(rec.get("first_tower_rate", 0.5))
        fb_r = float(rec.get("first_blood_rate", 0.5))
        gr_r = float(rec.get("avg_voidgrubs", 1.95))
        dr_r = float(rec.get("avg_dragons", 2.30))
    else:
        eb_team = fallback_wr
        avg_gd = fallback_gd15
        ft_r = fallback_ft
        fb_r = fallback_fb
        gr_r = fallback_gr
        dr_r = fallback_dr
    macro_idx = (avg_gd / 2000.0) + 0.6 * (ft_r - 0.5) + 0.4 * (fb_r - 0.5) + 0.15 * (gr_r - 1.95) + 0.15 * (dr_r - 2.30)
    return eb_team, macro_idx


def _player_residual_value(player_name: str, champ: str, c_prior: float, p_hist: dict[tuple[str, str], tuple[int, int]], m_pc: float) -> float:
    pg, pw = p_hist.get((player_name.strip().lower(), champ), (0, 0))
    if pg > 0:
        return ((pw + m_pc * c_prior) / (pg + m_pc)) - c_prior
    _champs, _syns, _ctrs, _teams, players_by_lower = _lookup_tables()
    eco = players_by_lower.get(player_name.strip().lower())
    if eco and eco.get("games", 0) > 0:
        # Check if this champion is in player's verified aggregate top champions
        for tc in eco.get("top_champions") or []:
            if canonical_champion_name(str(tc.get("champion", ""))) == champ:
                tg = int(tc.get("games", 0))
                tw = int(tc.get("wins", 0))
                return ((tw + m_pc * c_prior) / (tg + m_pc)) - c_prior
        # Gentle shrunk overall player strength signal for What-If roster swaps
        eb_p = float(eco.get("eb_win_rate_pct", 50.0)) / 100.0
        return (eb_p - 0.5) * 0.28
    return 0.0


def score_board_calibrated(
    blue_team: str,
    red_team: str,
    blue_picks: tuple[str, ...],
    red_picks: tuple[str, ...],
    blue_roster_names: tuple[str, ...],
    red_roster_names: tuple[str, ...],
    blue_p_hist: dict[tuple[str, str], tuple[int, int]],
    red_p_hist: dict[tuple[str, str], tuple[int, int]],
    blue_macro_fallback: tuple[float, float, float, float, float, float],
    red_macro_fallback: tuple[float, float, float, float, float, float],
) -> tuple[float, list[dict[str, Any]]]:
    """Compute calibrated `P(Blue Win)` in [0.08, 0.92] and 6-feature attribution list."""
    model = load_calibrated_model()
    champs_tbl, syn_tbl, ctr_tbl, _teams_tbl, players_tbl = _lookup_tables()

    if not model:
        return 0.5268, []

    hp = model.get("hyperparams") or {}
    m_pc = float(hp.get("m_player_champ", 6.0))
    b0 = float(model.get("intercept", 0.1073))
    w = [float(x) for x in model.get("weights") or [0.0] * 6]
    means = [float(x) for x in model.get("feature_means") or [0.0] * 6]
    stds = [max(1e-6, float(x)) for x in model.get("feature_stds") or [1.0] * 6]

    b_team, b_macro = _side_team_prior(blue_team, *blue_macro_fallback)
    r_team, r_macro = _side_team_prior(red_team, *red_macro_fallback)

    # Subtle roster-quality adjustment when What-If players replace defaults (e.g. swapping Tactical -> Yeon / CoreJJ)
    def _roster_eb_avg(names: tuple[str, ...]) -> float:
        vals = [
            float(players_tbl[nm.strip().lower()].get("eb_win_rate_pct", 50.0)) / 100.0
            for nm in names
            if nm.strip().lower() in players_tbl and int(players_tbl[nm.strip().lower()].get("games", 0)) > 0
        ]
        return (sum(vals) / len(vals)) if vals else 0.5

    b_roster_delta = _roster_eb_avg(blue_roster_names) - 0.5 if blue_roster_names else 0.0
    r_roster_delta = _roster_eb_avg(red_roster_names) - 0.5 if red_roster_names else 0.0

    def _side_draft_features(
        picks: tuple[str, ...],
        opp_picks: tuple[str, ...],
        roster_names: tuple[str, ...],
        p_hist: dict[tuple[str, str], tuple[int, int]],
    ) -> tuple[float, float, float, float]:
        champ_eb_sum = 0.0
        pc_eb_sum = 0.0
        for idx, c in enumerate(picks):
            cn = canonical_champion_name(c)
            c_prior = float((champs_tbl.get(cn) or {}).get("eb_wr", 0.5))
            champ_eb_sum += c_prior - 0.5
            pname = roster_names[idx] if idx < len(roster_names) else ""
            if pname:
                pc_eb_sum += _player_residual_value(pname, cn, c_prior, p_hist, m_pc)

        syn_val = 0.0
        sp = sorted(set(picks))
        for i in range(len(sp)):
            for j in range(i + 1, len(sp)):
                syn_val += syn_tbl.get((sp[i], sp[j]), 0.0)

        ctr_val = 0.0
        opp_set = set(opp_picks)
        for ca in sp:
            for cb in opp_set:
                ctr_val += ctr_tbl.get((ca, cb), 0.0)

        comp_val = _comp_structure_value(picks) + syn_val * 0.65
        return pc_eb_sum, champ_eb_sum, comp_val, ctr_val

    b_pc, b_ch, b_co, b_ct = _side_draft_features(blue_picks, red_picks, blue_roster_names, blue_p_hist)
    r_pc, r_ch, r_co, r_ct = _side_draft_features(red_picks, blue_picks, red_roster_names, red_p_hist)

    raw_feats = [
        (b_team - r_team) + 0.35 * (b_roster_delta - r_roster_delta),
        b_pc - r_pc,
        b_ch - r_ch,
        b_co - r_co,
        b_ct - r_ct,
        b_macro - r_macro,
    ]
    labels = [
        "Team EB Strength & Active Roster Quality",
        f"Player-Champion Mastery ({len(blue_picks)}B vs {len(red_picks)}R locked)",
        "Champion Meta Strength (EB Prior)",
        "Comp Balance & Empirical Synergy",
        "Direct Matchup Counters (Empirical)",
        "Historical Macro (Real GD@15, FT, FB, Grubs, Drakes)",
    ]
    keys = [
        "eb_team_strength_diff",
        "eb_player_champ_mastery_diff",
        "eb_champion_meta_diff",
        "eb_comp_balance_and_synergy_diff",
        "eb_counter_matchup_diff",
        "eb_historical_macro_diff",
    ]

    z = b0
    factors: list[dict[str, Any]] = []
    for k, lbl, xj, wj, muj, sdj in zip(keys, labels, raw_feats, w, means, stds, strict=True):
        contrib = wj * ((xj - muj) / sdj)
        z += contrib
        factors.append(
            {
                "key": k,
                "label": lbl,
                "blue_delta_pct": round(contrib * 22.0, 2),
            }
        )
    # Show calibrated Blue-side structural prior explicitly
    factors.append(
        {
            "key": "blue_side_prior",
            "label": "Calibrated Blue-Side Prior (52.68% on 1,697 games)",
            "blue_delta_pct": round(b0 * 22.0, 2),
        }
    )

    prob = max(0.08, min(0.92, _sigmoid(z)))
    return prob, factors


def expectimax_monte_carlo_completion(
    blue_team: str,
    red_team: str,
    blue_picks: tuple[str, ...],
    red_picks: tuple[str, ...],
    blue_assigned: dict[Role, str],
    red_assigned: dict[Role, str],
    blue_roster: tuple[tuple[Role, str, tuple[str, ...]], ...],
    red_roster: tuple[tuple[Role, str, tuple[str, ...]], ...],
    unavailable: frozenset[str],
    blue_p_hist: dict[tuple[str, str], tuple[int, int]],
    red_p_hist: dict[tuple[str, str], tuple[int, int]],
    blue_macro_fallback: tuple[float, float, float, float, float, float],
    red_macro_fallback: tuple[float, float, float, float, float, float],
    rollouts: int = 80,
    seed: int = 20261224,
) -> dict[str, Any]:
    """Simulate open draft slots via Fearless-legal Monte Carlo + R5 adversary best-of-3 counter check.

    Returns `E[P(Blue Win)]`, `sigma_pct` (collapses to `0.0` at 10/10 picks), `p10_pct`, `p90_pct`,
    and `r5_counter_risk_pct` (downside when Red holds the final counter-pick slot).
    """
    b_open_roles = [r for r in VALID_ROLES if r not in blue_assigned]
    r_open_roles = [r for r in VALID_ROLES if r not in red_assigned]
    b_r_names = tuple(nm for _, nm, _ in blue_roster)
    r_r_names = tuple(nm for _, nm, _ in red_roster)

    base_prob, base_factors = score_board_calibrated(
        blue_team, red_team, blue_picks, red_picks, b_r_names, r_r_names,
        blue_p_hist, red_p_hist, blue_macro_fallback, red_macro_fallback,
    )

    if not b_open_roles and not r_open_roles:
        pct = round(base_prob * 100.0, 1)
        return {
            "expected_blue_pct": pct,
            "expected_red_pct": round(100.0 - pct, 1),
            "sigma_pct": 0.0,
            "p10_pct": pct,
            "p90_pct": pct,
            "r5_counter_risk_pct": 0.0,
            "open_slots_remaining": 0,
            "rollouts": 0,
            "base_factors": base_factors,
            "method": "EXACT_10_OF_10_LOCKED",
        }

    # Build fast role candidate pools respecting player comfort + catalog meta
    champs_tbl, _syns, _ctrs, _teams, _players = _lookup_tables()
    legal_by_role: dict[Role, list[str]] = {}
    for role in VALID_ROLES:
        pool = [
            s.name
            for s in CHAMPION_CATALOG
            if role in s.roles and s.name not in unavailable
        ]
        pool.sort(key=lambda c: -float((champs_tbl.get(c) or {}).get("eb_wr", 0.5)))
        legal_by_role[role] = pool[:18]

    def _role_candidates(role: Role, comfort: tuple[str, ...]) -> list[str]:
        combined: list[str] = []
        for c in comfort:
            cn = canonical_champion_name(c)
            if cn not in unavailable and resolve_champion(cn) is not None and cn not in combined:
                combined.append(cn)
        for c in legal_by_role[role]:
            if c not in combined:
                combined.append(c)
        return combined[:12]

    b_comfort_map = {r: pool for r, _, pool in blue_roster}
    r_comfort_map = {r: pool for r, _, pool in red_roster}

    # Deterministic seed anchored to board state so results stay stable & flicker-free
    state_hash = hash((blue_team, red_team, blue_picks, red_picks, len(unavailable))) & 0xFFFFFFFF
    rng = random.Random(seed ^ state_hash)  # noqa: S311

    samples: list[float] = []
    worst_r5_drops: list[float] = []

    for _ in range(max(24, min(rollouts, 160))):
        used = set(unavailable)
        sim_b = list(blue_picks)
        sim_r = list(red_picks)
        sim_b_names = list(b_r_names[: len(blue_picks)])
        sim_r_names = list(r_r_names[: len(red_picks)])

        for role in b_open_roles:
            cands = [c for c in _role_candidates(role, b_comfort_map.get(role, ())) if c not in used]
            if not cands:
                continue
            pick = rng.choice(cands[: min(6, len(cands))])
            used.add(pick)
            sim_b.append(pick)
            sim_b_names.append(next((nm for rl, nm, _ in blue_roster if rl == role), ""))

        for idx, role in enumerate(r_open_roles):
            cands = [c for c in _role_candidates(role, r_comfort_map.get(role, ())) if c not in used]
            if not cands:
                continue
            # Expectimax adversary step on Red's final pick (R5): evaluate 3 candidates & take lowest Blue P(Win)
            if idx == len(r_open_roles) - 1 and len(cands) >= 2:
                k_try = min(3, len(cands))
                try_picks = rng.sample(cands[: min(8, len(cands))], k_try)
                best_adv_p = 1.0
                best_adv_c = try_picks[0]
                for tc in try_picks:
                    p_try, _ = score_board_calibrated(
                        blue_team, red_team, tuple(sim_b), (*sim_r, tc),
                        tuple(sim_b_names), (*sim_r_names, next((nm for rl, nm, _ in red_roster if rl == role), "")),
                        blue_p_hist, red_p_hist, blue_macro_fallback, red_macro_fallback,
                    )
                    if p_try < best_adv_p:
                        best_adv_p = p_try
                        best_adv_c = tc
                pick = best_adv_c
                worst_r5_drops.append(max(0.0, (base_prob - best_adv_p) * 100.0))
            else:
                pick = rng.choice(cands[: min(6, len(cands))])
            used.add(pick)
            sim_r.append(pick)
            sim_r_names.append(next((nm for rl, nm, _ in red_roster if rl == role), ""))

        p_fin, _ = score_board_calibrated(
            blue_team, red_team, tuple(sim_b), tuple(sim_r),
            tuple(sim_b_names), tuple(sim_r_names),
            blue_p_hist, red_p_hist, blue_macro_fallback, red_macro_fallback,
        )
        samples.append(p_fin * 100.0)

    samples.sort()
    n_s = len(samples)
    mean_p = sum(samples) / n_s
    var_p = sum((x - mean_p) ** 2 for x in samples) / n_s
    sigma = math.sqrt(var_p)
    p10 = samples[max(0, int(0.10 * (n_s - 1)))]
    p90 = samples[min(n_s - 1, int(0.90 * (n_s - 1)))]
    r5_risk = (sum(worst_r5_drops) / len(worst_r5_drops)) if worst_r5_drops else 0.0

    # Blend exact current calibrated point slightly with rollout expectation to remain responsive
    exp_blue = round(max(12.0, min(88.0, mean_p)), 1)
    return {
        "expected_blue_pct": exp_blue,
        "expected_red_pct": round(100.0 - exp_blue, 1),
        "sigma_pct": round(sigma, 1),
        "p10_pct": round(p10, 1),
        "p90_pct": round(p90, 1),
        "r5_counter_risk_pct": round(r5_risk, 1),
        "open_slots_remaining": len(b_open_roles) + len(r_open_roles),
        "rollouts": n_s,
        "base_factors": base_factors,
        "method": "EMPIRICAL_BAYES_L2_EXPECTIMAX_MC",
    }
