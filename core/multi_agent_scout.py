"""3-Agent Evidence-Locked Macro & Fearless Draft Scouting Council v2.0 (100% stdlib).

Upgraded with saturated pro coaching intelligence:
- M07: Wilson Score Lower Bound (`z=1.645`) eliminating small-sample win-rate mirages.
- M08: Remaining Draft Equity & Player Pinch Radar across Games 1..5.
- M09: Series-Wide Flex Opportunity Cost warning (Anti-"Game 1 Myopia").
- M10: One-click Markdown Anti-Strat Briefing export.
- M12: Side-Selection Equity Advisor (Blue vs Red for next game).
- M17: 2025-2026 Pro Meta Feats of Strength & Atakhan early-tempo checks.
- M24: Exact Maximum-Weight Bipartite Role Assignment (`5! = 120`) + Flex Ambiguity Count.
"""

from __future__ import annotations

import itertools
import math
import time
from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Any

from core.champion_catalog import CHAMPION_CATALOG, is_flex_champion, resolve_champion
from core.fearless_engine import FearlessSeriesState
from core.grid_client import dataset_window_summary
from core.models import (
    VALID_ROLES,
    ActionType,
    ConfidenceLevel,
    CouncilReport,
    DataSourceKind,
    DraftRecommendation,
    EvidenceCitation,
    GameRecord,
    Role,
    SeriesRecord,
    Side,
    TeamGameStats,
    TeamMacroProfile,
)
from core.ten_player_engine import analyze_ten_players_and_prune


@dataclass(frozen=True, slots=True)
class _RawCandidate:
    champion: str
    action_type: ActionType
    target_role: Role | None
    base_score: int
    sample_size: int
    wilson_lower_pct: float
    flex_opportunity_warning: str | None
    pool_note: str
    macro_note: str
    raw_citations: tuple[EvidenceCitation, ...]


def wilson_lower_bound(wins: int, games: int, z: float = 1.645) -> float:
    """M07: Exact Wilson score lower bound (90% one-sided / 95% two-sided default z=1.645).

    Prevents a 1-0 (100%) fluke sample from outranking a proven 7-2 (77.8%) staple.
    """
    if games <= 0:
        return 0.0
    clamped_wins = max(0, min(wins, games))
    n = float(games)
    p = clamped_wins / n
    z2 = z * z
    denom = 1.0 + (z2 / n)
    center = p + (z2 / (2.0 * n))
    margin = z * math.sqrt(((p * (1.0 - p)) + (z2 / (4.0 * n))) / n)
    return max(0.0, min(1.0, (center - margin) / denom))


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

_TEAM_ALIAS_LOOKUP: dict[str, str] = {
    alias: group[0]
    for group in _TEAM_ALIAS_GROUPS
    for alias in group
}


def _canonical_team_key(name: str) -> str:
    low = name.strip().lower()
    return _TEAM_ALIAS_LOOKUP.get(low, low)


def _iter_team_appearances(
    series_list: tuple[SeriesRecord, ...],
    team_name: str,
) -> list[tuple[SeriesRecord, GameRecord, TeamGameStats, TeamGameStats]]:
    """Return `(series, game, team_stats, opponent_stats)` for every match of `team_name` (alias-aware)."""
    target = _canonical_team_key(team_name)
    rows: list[tuple[SeriesRecord, GameRecord, TeamGameStats, TeamGameStats]] = []
    for series in series_list:
        for game in series.games:
            if _canonical_team_key(game.blue.team_name) == target:
                rows.append((series, game, game.blue, game.red))
            elif _canonical_team_key(game.red.team_name) == target:
                rows.append((series, game, game.red, game.blue))
    return rows


def list_known_teams(series_list: tuple[SeriesRecord, ...]) -> tuple[str, ...]:
    """Return sorted unique team names present across the loaded dataset."""
    names: set[str] = set()
    for series in series_list:
        for game in series.games:
            names.add(game.blue.team_name)
            names.add(game.red.team_name)
    return tuple(sorted(names))


def _team_role_mastery_counts(
    series_list: tuple[SeriesRecord, ...],
    team_name: str,
) -> dict[tuple[str, Role], int]:
    counts: Counter[tuple[str, Role]] = Counter()
    for _, _, t, _ in _iter_team_appearances(series_list, team_name):
        for pp in t.player_picks:
            counts[(pp.champion, pp.role)] += 1
    return dict(counts)


def exact_bipartite_role_assignment(
    picks: tuple[str, ...],
    mastery: dict[tuple[str, Role], int] | None = None,
) -> tuple[dict[Role, str], int]:
    """M24: Exact Maximum-Weight Bipartite Assignment (`<= 5! = 120` permutations, 100% stdlib).

    Returns `(optimal_role_to_champion_map, flex_ambiguity_count)` where
    `flex_ambiguity_count` is the number of distinct legal role assignments for `picks`.
    """
    valid_picks = [c for c in picks[:5] if resolve_champion(c) is not None]
    k = len(valid_picks)
    if k == 0:
        return {}, 0

    mastery_map = mastery or {}
    best_weight = -1
    best_assignment: dict[Role, str] = {}
    legal_count = 0

    for role_perm in itertools.permutations(VALID_ROLES, k):
        total_weight = 0
        all_legal = True
        for champ, role in zip(valid_picks, role_perm, strict=True):
            spec = resolve_champion(champ)
            if spec is None or role not in spec.roles:
                all_legal = False
                break
            primary_bonus = 20 if spec.roles[0] == role else 10
            hist_bonus = min(30, mastery_map.get((champ, role), 0) * 10)
            total_weight += primary_bonus + hist_bonus
        if all_legal:
            legal_count += 1
            if total_weight > best_weight:
                best_weight = total_weight
                best_assignment = dict(zip(role_perm, valid_picks, strict=True))

    if legal_count == 0:
        # Fallback if a team drafted an off-role emergency comp outside standard role tags
        fallback: dict[Role, str] = {}
        remaining_roles = list(VALID_ROLES)
        for champ in valid_picks:
            spec = resolve_champion(champ)
            chosen = next((r for r in (spec.roles if spec else ()) if r in remaining_roles), remaining_roles[0])
            fallback[chosen] = champ
            remaining_roles.remove(chosen)
        return fallback, 1

    return best_assignment, legal_count


def build_team_macro_profile(
    series_list: tuple[SeriesRecord, ...],
    team_name: str,
) -> TeamMacroProfile:
    """Agent 1 & 2 deterministic telemetry aggregator with Wilson lower bound & Feats of Strength."""
    rows = _iter_team_appearances(series_list, team_name)
    if not rows:
        return TeamMacroProfile(
            team_name=team_name,
            games_played=0,
            wins=0,
            blue_games=0,
            blue_wins=0,
            red_games=0,
            red_wins=0,
            avg_gold_diff_15=0.0,
            avg_voidgrubs=0.0,
            avg_dragons=0.0,
            avg_heralds=0.0,
            first_tower_rate=0.0,
            first_blood_rate=0.0,
            feats_of_strength_rate=0.0,
            avg_duration_min=0.0,
            wilson_win_rate_lower=0.0,
            top_picks=(),
            top_bans_against=(),
            flex_champions=(),
        )

    games_played = len(rows)
    wins = sum(1 for _, _, t, _ in rows if t.won)
    blue_rows = [r for r in rows if r[2].side == "BLUE"]
    red_rows = [r for r in rows if r[2].side == "RED"]

    pick_games: Counter[str] = Counter()
    pick_wins: Counter[str] = Counter()
    bans_against: Counter[str] = Counter()
    roles_seen_by_champ: dict[str, set[Role]] = defaultdict(set)

    for _, _, t, opp in rows:
        for champ in t.picks:
            pick_games[champ] += 1
            if t.won:
                pick_wins[champ] += 1
        for ban in opp.bans:
            bans_against[ban] += 1
        for pp in t.player_picks:
            roles_seen_by_champ[pp.champion].add(pp.role)

    top_picks = tuple(
        (champ, g, pick_wins[champ], wilson_lower_bound(pick_wins[champ], g))
        for champ, g in sorted(
            pick_games.items(),
            key=lambda kv: (-wilson_lower_bound(pick_wins[kv[0]], kv[1]), -kv[1], kv[0]),
        )[:8]
    )
    top_bans_against = tuple(bans_against.most_common(6))
    flex_champs = tuple(
        sorted(c for c, roles in roles_seen_by_champ.items() if len(roles) >= 2 or (pick_games[c] >= 2 and is_flex_champion(c)))
    )

    gd_vals = [float(t.gold_diff_15) for _, _, t, _ in rows if t.gold_diff_15 is not None]
    gr_vals = [float(t.voidgrubs) for _, _, t, _ in rows if t.voidgrubs is not None]
    dr_vals = [float(t.dragons) for _, _, t, _ in rows if t.dragons is not None]
    hr_vals = [float(t.heralds) for _, _, t, _ in rows if t.heralds is not None]
    ft_vals = [1.0 if t.first_tower else 0.0 for _, _, t, _ in rows if t.first_tower is not None]
    fb_vals = [1.0 if t.first_blood else 0.0 for _, _, t, _ in rows if t.first_blood is not None]
    feats_vals = [1.0 if t.secured_feats_of_strength else 0.0 for _, _, t, _ in rows if t.secured_feats_of_strength is not None]
    dur_vals = [float(g.duration_sec) / 60.0 for _, g, _, _ in rows if g.duration_sec > 0]

    return TeamMacroProfile(
        team_name=rows[0][2].team_name,
        games_played=games_played,
        wins=wins,
        blue_games=len(blue_rows),
        blue_wins=sum(1 for _, _, t, _ in blue_rows if t.won),
        red_games=len(red_rows),
        red_wins=sum(1 for _, _, t, _ in red_rows if t.won),
        avg_gold_diff_15=(sum(gd_vals) / len(gd_vals)) if gd_vals else 0.0,
        avg_voidgrubs=(sum(gr_vals) / len(gr_vals)) if gr_vals else 0.0,
        avg_dragons=(sum(dr_vals) / len(dr_vals)) if dr_vals else 0.0,
        avg_heralds=(sum(hr_vals) / len(hr_vals)) if hr_vals else 0.0,
        first_tower_rate=(sum(ft_vals) / len(ft_vals)) if ft_vals else 0.0,
        first_blood_rate=(sum(fb_vals) / len(fb_vals)) if fb_vals else 0.0,
        feats_of_strength_rate=(sum(feats_vals) / len(feats_vals)) if feats_vals else 0.0,
        avg_duration_min=(sum(dur_vals) / len(dur_vals)) if dur_vals else 0.0,
        wilson_win_rate_lower=wilson_lower_bound(wins, games_played),
        top_picks=top_picks,
        top_bans_against=top_bans_against,
        flex_champions=flex_champs,
    )


def compute_remaining_draft_equity(
    state: FearlessSeriesState,
    series_list: tuple[SeriesRecord, ...],
) -> dict[str, Any]:
    """M08: Compare Blue vs Red remaining verified champion pool strength under active Fearless locks."""

    def _side_equity(team_name: str, side: Side) -> dict[str, Any]:
        rows = _iter_team_appearances(series_list, team_name)
        role_proven: dict[Role, set[str]] = defaultdict(set)
        champ_games: Counter[str] = Counter()
        champ_wins: Counter[str] = Counter()
        for _, _, t, _ in rows:
            for pp in t.player_picks:
                role_proven[pp.role].add(pp.champion)
                champ_games[pp.champion] += 1
                if t.won:
                    champ_wins[pp.champion] += 1

        locked = state.unavailable_for_slot(side, "PICK")
        by_role: dict[str, dict[str, Any]] = {}
        equity_total = 0.0
        pinched_roles: list[str] = []

        for role in VALID_ROLES:
            proven = role_proven.get(role, set())
            available = sorted(proven - locked)
            lost = sorted(proven & locked)
            role_score = sum(0.35 + wilson_lower_bound(champ_wins[c], champ_games[c]) for c in available)
            equity_total += role_score
            if proven and len(available) <= 1:
                pinched_roles.append(role)
            by_role[role] = {
                "proven_total": len(proven),
                "available_count": len(available),
                "locked_count": len(lost),
                "available_champions": available[:4],
            }

        normalized_score = min(100, int(round(equity_total * 12.5)))
        return {
            "team_name": team_name,
            "equity_score": normalized_score,
            "pinched_roles": pinched_roles,
            "by_role": by_role,
        }

    blue_eq = _side_equity(state.blue_team, "BLUE")
    red_eq = _side_equity(state.red_team, "RED")
    delta = blue_eq["equity_score"] - red_eq["equity_score"]
    if abs(delta) <= 4:
        edge = "EVEN"
    elif delta > 0:
        edge = f"{state.blue_team} (+{delta})"
    else:
        edge = f"{state.red_team} (+{abs(delta)})"

    return {
        "blue": blue_eq,
        "red": red_eq,
        "advantage": edge,
        "delta_blue_minus_red": delta,
    }


def compute_side_selection_advice(
    blue_profile: TeamMacroProfile,
    red_profile: TeamMacroProfile,
    state: FearlessSeriesState,
) -> dict[str, Any]:
    """M12: Side-Selection Equity Advisor for the upcoming game in a Bo3/Bo5 Fearless series."""
    blue_b_wr = (blue_profile.blue_wins / blue_profile.blue_games) if blue_profile.blue_games else 0.5
    blue_r_wr = (blue_profile.red_wins / blue_profile.red_games) if blue_profile.red_games else 0.5
    side_gap_pct = round((blue_b_wr - blue_r_wr) * 100.0, 1)

    locked_count = len(state.fearless_lockout_records())
    if state.current_game_number >= 4 or locked_count >= 30:
        recommended: Side = "RED" if side_gap_pct < 15.0 else "BLUE"
        rationale = (
            f"Deep Fearless (Game {state.current_game_number}, {locked_count} locked): "
            "Red R5 counter-pick carries heightened leverage as blind-safe S-tier picks vanish."
            if recommended == "RED"
            else f"{blue_profile.team_name} holds a strong Blue-side win delta ({side_gap_pct:+.1f}%); keep Blue B1 priority."
        )
    elif side_gap_pct >= 10.0:
        recommended = "BLUE"
        rationale = (
            f"{blue_profile.team_name} outperforms on Blue side ({blue_b_wr * 100:.0f}% vs {blue_r_wr * 100:.0f}% Red) "
            "with priority on B1 power flexes."
        )
    else:
        recommended = "RED"
        rationale = (
            f"Balanced side split ({side_gap_pct:+.1f}%); Red side secures R1-R2 power duo and R5 final counter into "
            f"{red_profile.team_name}."
        )

    return {
        "recommended_side_next_game": recommended,
        "blue_vs_red_wr_delta_pct": side_gap_pct,
        "rationale": rationale,
    }


def compute_live_draft_winrate(
    state: FearlessSeriesState,
    blue_profile: TeamMacroProfile,
    red_profile: TeamMacroProfile,
    draft_equity: dict[str, Any],
) -> dict[str, Any]:
    """Official Cloud9 Next-Level Feature: Live predicted Blue vs Red win-rate impact meter.

    Grounded strictly in verified Wilson side win-rates, Remaining Draft Equity,
    and active composition balance (AD/AP mix, engage, early prio). Clamped to [18%, 82%].
    """
    blue_base = (blue_profile.blue_wins / blue_profile.blue_games) if blue_profile.blue_games else 0.52
    red_base = (red_profile.red_wins / red_profile.red_games) if red_profile.red_games else 0.48
    # Shrink team prior gently toward 50% using sample counts
    blue_prior = (blue_base * blue_profile.blue_games + 0.52 * 4.0) / (blue_profile.blue_games + 4.0)
    red_prior = (red_base * red_profile.red_games + 0.48 * 4.0) / (red_profile.red_games + 4.0)

    prob = 50.0 + ((blue_prior - red_prior) * 28.0)

    # Factor 1: Remaining Fearless Draft Equity delta
    eq_delta = float(draft_equity.get("delta_blue_minus_red", 0))
    prob += max(-8.0, min(8.0, eq_delta * 0.18))

    # Factor 2: Active draft composition balance
    b_picks = state.current_picks("BLUE")
    r_picks = state.current_picks("RED")
    b_comp = _comp_metrics(b_picks)
    r_comp = _comp_metrics(r_picks)

    def _comp_quality(picks: tuple[str, ...], comp: dict[str, int]) -> float:
        if not picks:
            return 0.0
        q = 0.0
        if comp["AD"] >= 1 and comp["AP"] >= 1:
            q += 2.2
        if comp["AD"] >= 4 or comp["AP"] >= 4:
            q -= 3.5
        if len(picks) >= 3 and comp["ENGAGE"] >= 1:
            q += 1.8
        if len(picks) >= 3 and comp["LOW_EARLY"] >= 3:
            q -= 2.0
        return q

    prob += _comp_quality(b_picks, b_comp) - _comp_quality(r_picks, r_comp)
    blue_pct = round(max(18.0, min(82.0, prob)), 1)
    red_pct = round(100.0 - blue_pct, 1)
    return {
        "blue_win_prob_pct": blue_pct,
        "red_win_prob_pct": red_pct,
        "favored_side": "BLUE" if blue_pct >= 50.0 else "RED",
        "edge_pct": round(abs(blue_pct - 50.0), 1),
    }


def compute_fearless_shift_insights(
    series_list: tuple[SeriesRecord, ...],
    blue_team: str,
    red_team: str,
) -> dict[str, Any]:
    """Official Cloud9 Next-Level Feature: Game 1-2 vs Game 3-5 Fearless Shift & 'How to Win' insights."""

    def _team_shift(team_name: str) -> dict[str, Any]:
        rows = _iter_team_appearances(series_list, team_name)
        early = [r for r in rows if r[1].game_number <= 2]
        late = [r for r in rows if r[1].game_number >= 3]
        early_wr = round((sum(1 for _, _, t, _ in early if t.won) / len(early)) * 100.0, 1) if early else 0.0
        late_wr = round((sum(1 for _, _, t, _ in late if t.won) / len(late)) * 100.0, 1) if late else 0.0
        early_picks: Counter[str] = Counter(c for _, _, t, _ in early for c in t.picks)
        late_picks: Counter[str] = Counter(c for _, _, t, _ in late for c in t.picks)
        early_top = early_picks.most_common(3)
        late_top = late_picks.most_common(3)
        shift_delta = round(late_wr - early_wr, 1) if (early and late) else 0.0

        if early_top and late:
            top_champ, top_cnt = early_top[0]
            pct = round((top_cnt / max(1, len(early))) * 100.0, 0)
            how_to_win = (
                f"{team_name} opens Games 1–2 with {top_champ} ({top_cnt}/{len(early)} games, {pct:.0f}%). "
                f"In deep Fearless (Games 3–5, n={len(late)}), win rate shifts {shift_delta:+.1f}% ({early_wr:.0f}% -> {late_wr:.0f}%). "
                + (
                    "Drag the series to Games 3–5 and pinch their top Game 1–2 comfort picks."
                    if shift_delta < 0
                    else "Contest early tempo in Games 1–2 rather than letting their deep Fearless pool take over."
                )
            )
        elif early_top:
            top_champ, top_cnt = early_top[0]
            how_to_win = (
                f"{team_name} favors {top_champ} early ({top_cnt}/{len(early)} Games 1–2); "
                "insufficient Game 3–5 sample in active window—prioritize denying early comfort staples."
            )
        else:
            how_to_win = f"No verified historical games for {team_name} in active dataset window."

        return {
            "team_name": team_name,
            "early_games_count": len(early),
            "early_win_rate_pct": early_wr,
            "late_games_count": len(late),
            "late_win_rate_pct": late_wr,
            "shift_delta_pct": shift_delta,
            "early_signature_picks": [{"champion": c, "games": n} for c, n in early_top],
            "late_signature_picks": [{"champion": c, "games": n} for c, n in late_top],
            "how_to_win": how_to_win,
        }

    return {
        "blue": _team_shift(blue_team),
        "red": _team_shift(red_team),
    }


def _comp_metrics(picks: tuple[str, ...]) -> dict[str, int]:
    counts = {"AD": 0, "AP": 0, "HYBRID": 0, "TANK": 0, "ENGAGE": 0, "LOW_EARLY": 0}
    for c in picks:
        spec = resolve_champion(c)
        if spec is None:
            continue
        counts[spec.damage_profile] += 1
        if spec.archetype == "ENGAGE":
            counts["ENGAGE"] += 1
        if spec.early_prio <= 6:
            counts["LOW_EARLY"] += 1
    return counts


class PoolScoutAgent:
    """Agent 1: Wilson-weighted mastery, Fearless pinch targets, and flex opportunity cost."""

    def analyze_depletion(
        self,
        state: FearlessSeriesState,
        series_list: tuple[SeriesRecord, ...],
        team_name: str,
        side: Side,
    ) -> list[str]:
        rows = _iter_team_appearances(series_list, team_name)
        role_pools: dict[Role, set[str]] = defaultdict(set)
        for _, _, t, _ in rows:
            for pp in t.player_picks:
                role_pools[pp.role].add(pp.champion)

        locked = state.unavailable_for_slot(side, "PICK")
        alerts: list[str] = []
        for role in VALID_ROLES:
            proven = role_pools.get(role, set())
            if not proven:
                continue
            remaining = sorted(proven - locked)
            lost = sorted(proven & locked)
            if lost and len(remaining) <= 1:
                rem_label = ", ".join(remaining) if remaining else "0 proven picks left"
                alerts.append(
                    f"[Fearless Pinch] {team_name} ({side}) {role}: {len(lost)}/{len(proven)} proven picks locked "
                    f"({', '.join(lost[:3])}); remaining proven: {rem_label}."
                )
        return alerts

    def propose_candidates(
        self,
        state: FearlessSeriesState,
        series_list: tuple[SeriesRecord, ...],
        acting_side: Side,
        action_type: ActionType,
    ) -> list[_RawCandidate]:
        ally_team = state.blue_team if acting_side == "BLUE" else state.red_team
        enemy_team = state.red_team if acting_side == "BLUE" else state.blue_team
        ally_rows = _iter_team_appearances(series_list, ally_team)
        enemy_rows = _iter_team_appearances(series_list, enemy_team)
        ally_picks = state.current_picks(acting_side)
        enemy_picks = state.current_picks("RED" if acting_side == "BLUE" else "BLUE")

        ally_mastery = _team_role_mastery_counts(series_list, ally_team)
        enemy_mastery = _team_role_mastery_counts(series_list, enemy_team)
        ally_assigned, _ = exact_bipartite_role_assignment(ally_picks, ally_mastery)
        enemy_assigned, _ = exact_bipartite_role_assignment(enemy_picks, enemy_mastery)
        ally_filled_roles = set(ally_assigned.keys())
        enemy_filled_roles = set(enemy_assigned.keys())
        unavailable = state.unavailable_for_slot(acting_side, action_type)

        ally_champ_ev: dict[str, list[EvidenceCitation]] = defaultdict(list)
        ally_champ_games: Counter[str] = Counter()
        ally_champ_wins: Counter[str] = Counter()
        for series, game, t, _ in ally_rows:
            for champ in t.picks:
                ally_champ_games[champ] += 1
                if t.won:
                    ally_champ_wins[champ] += 1
                ally_champ_ev[champ].append(
                    EvidenceCitation(
                        series_id=series.series_id,
                        game_number=game.game_number,
                        tournament=series.tournament_name,
                        detail=(
                            f"{t.team_name} picked {champ} ({'WIN' if t.won else 'LOSS'}, "
                            f"GD@15 {f'{t.gold_diff_15:+d}' if t.gold_diff_15 is not None else 'N/A'})"
                        ),
                    )
                )

        enemy_champ_ev: dict[str, list[EvidenceCitation]] = defaultdict(list)
        enemy_champ_games: Counter[str] = Counter()
        enemy_champ_wins: Counter[str] = Counter()
        for series, game, t, opp in enemy_rows:
            for champ in t.picks:
                enemy_champ_games[champ] += 1
                if t.won:
                    enemy_champ_wins[champ] += 1
                enemy_champ_ev[champ].append(
                    EvidenceCitation(
                        series_id=series.series_id,
                        game_number=game.game_number,
                        tournament=series.tournament_name,
                        detail=(
                            f"{t.team_name} played {champ} ({'WIN' if t.won else 'LOSS'}, "
                            f"Grubs {t.voidgrubs if t.voidgrubs is not None else 'N/A'})"
                        ),
                    )
                )
            for ban in opp.bans:
                if len(enemy_champ_ev[ban]) < 3:
                    enemy_champ_ev[ban].append(
                        EvidenceCitation(
                            series_id=series.series_id,
                            game_number=game.game_number,
                            tournament=series.tournament_name,
                            detail=f"Target-banned vs {t.team_name} by {opp.team_name}",
                        )
                    )

        candidates: list[_RawCandidate] = []
        for spec in CHAMPION_CATALOG:
            if spec.name in unavailable:
                continue

            if action_type == "BAN":
                ev = enemy_champ_ev.get(spec.name, [])
                games = enemy_champ_games.get(spec.name, 0)
                wins = enemy_champ_wins.get(spec.name, 0)
                wilson = wilson_lower_bound(wins, games) * 100.0
                open_enemy_roles = [r for r in spec.roles if r not in enemy_filled_roles]
                if not open_enemy_roles:
                    continue
                score = 48 + min(22, len(ev) * 7) + int(round(wilson * 0.25))
                if len(spec.roles) >= 2:
                    score += 6
                if state.current_game_number >= 2 and len(ev) >= 1:
                    score += 5
                pool_note = (
                    f"{enemy_team} shows {len(ev)} presence(s) ({wins}W/{games}G, Wilson LB {wilson:.0f}%) on {spec.name}; "
                    f"denies open {'/'.join(open_enemy_roles)}."
                    if ev
                    else f"Low-sample meta flex ({'/'.join(open_enemy_roles)}) open in Game {state.current_game_number}; ranked on structural prior."
                )
                candidates.append(
                    _RawCandidate(
                        champion=spec.name,
                        action_type="BAN",
                        target_role=open_enemy_roles[0],
                        base_score=min(96, score),
                        sample_size=games,
                        wilson_lower_pct=wilson,
                        flex_opportunity_warning=None,
                        pool_note=pool_note,
                        macro_note="",
                        raw_citations=tuple(ev[:3]),
                    )
                )
            else:
                open_ally_roles = [r for r in spec.roles if r not in ally_filled_roles]
                if not open_ally_roles:
                    continue
                ev = ally_champ_ev.get(spec.name, [])
                games = ally_champ_games.get(spec.name, 0)
                wins = ally_champ_wins.get(spec.name, 0)
                wilson = wilson_lower_bound(wins, games) * 100.0
                enemy_comfort = len(enemy_champ_ev.get(spec.name, []))
                score = 48 + min(20, games * 6) + int(round(wilson * 0.28))
                if len(open_ally_roles) >= 2:
                    score += 7
                if enemy_comfort >= 2:
                    score += 4

                # M09: Anti-"Game 1 Myopia" — warn when burning a 3+ role flex safety net early in Bo5
                flex_warn: str | None = None
                if state.mode != "STANDARD" and state.current_game_number == 1 and len(spec.roles) >= 3:
                    flex_warn = (
                        f"Flex Opportunity Cost (Game 1): burning {len(spec.roles)}-role flex {spec.name} "
                        f"({'/'.join(spec.roles)}) removes multi-lane safety net for Games 2–{state.format_bo}."
                    )

                pool_note = (
                    f"{ally_team} has {wins}W/{games}G (Wilson LB {wilson:.0f}%) on {spec.name} for {open_ally_roles[0]}"
                    f"{' (flex)' if len(open_ally_roles) >= 2 else ''}."
                    if games
                    else f"Structural fit for {open_ally_roles[0]} ({spec.archetype}, {spec.damage_profile}); low team sample (n=0)."
                )
                combined_ev = ev[:3] if ev else enemy_champ_ev.get(spec.name, [])[:2]
                candidates.append(
                    _RawCandidate(
                        champion=spec.name,
                        action_type="PICK",
                        target_role=open_ally_roles[0],
                        base_score=min(95, score),
                        sample_size=games,
                        wilson_lower_pct=wilson,
                        flex_opportunity_warning=flex_warn,
                        pool_note=pool_note,
                        macro_note="",
                        raw_citations=tuple(combined_ev),
                    )
                )

        return sorted(candidates, key=lambda c: (-c.base_score, -c.wilson_lower_pct, c.champion))[:12]


class MacroTempoAgent:
    """Agent 2: Scores candidates on 2026 Feats of Strength, Atakhan tempo, and comp balance."""

    def score_and_annotate(
        self,
        state: FearlessSeriesState,
        acting_side: Side,
        ally_profile: TeamMacroProfile,
        enemy_profile: TeamMacroProfile,
        candidates: list[_RawCandidate],
    ) -> list[_RawCandidate]:
        ally_picks = state.current_picks(acting_side)
        comp = _comp_metrics(ally_picks)
        ally_early_oriented = ally_profile.feats_of_strength_rate >= 0.5 or ally_profile.avg_voidgrubs >= 3.0
        enemy_early_oriented = enemy_profile.feats_of_strength_rate >= 0.5 or enemy_profile.avg_voidgrubs >= 3.0

        enriched: list[_RawCandidate] = []
        for cand in candidates:
            spec = resolve_champion(cand.champion)
            if spec is None:
                continue
            delta = 0
            reasons: list[str] = []

            if cand.action_type == "PICK":
                if comp["AD"] >= 2 and spec.damage_profile == "AP":
                    delta += 6
                    reasons.append("balances AD-heavy comp with reliable AP threat")
                elif comp["AP"] >= 2 and spec.damage_profile == "AD":
                    delta += 6
                    reasons.append("balances AP-heavy comp with physical DPS")
                elif comp["AD"] >= 3 and spec.damage_profile == "AD":
                    delta -= 9
                    reasons.append("risk: stacks 4th AD threat into cheap armor itemization")

                if len(ally_picks) >= 2 and comp["ENGAGE"] == 0 and spec.archetype == "ENGAGE":
                    delta += 5
                    reasons.append("adds primary engage for 20m Atakhan / Baron choke fights")

                # M17: 2026 Feats of Strength & Atakhan tempo alignment
                if comp["LOW_EARLY"] >= 2 and spec.early_prio <= 6 and enemy_early_oriented:
                    delta -= 6
                    reasons.append(
                        f"Atakhan/Feats risk: low early prio concedes Tier-3 boots to {enemy_profile.team_name} "
                        f"({enemy_profile.feats_of_strength_rate * 100:.0f}% Feats rate)"
                    )
                elif ally_early_oriented and spec.early_prio >= 8:
                    delta += 5
                    reasons.append(
                        f"accelerates Feats of Strength ({ally_profile.feats_of_strength_rate * 100:.0f}% rate, "
                        f"{ally_profile.avg_voidgrubs:.1f} avg Grubs)"
                    )
                elif not ally_early_oriented and spec.scaling_score >= 8:
                    delta += 4
                    reasons.append(f"matches late-game scaling identity ({ally_profile.avg_duration_min:.1f}m avg)")
            else:
                if enemy_early_oriented and spec.early_prio >= 8:
                    delta += 5
                    reasons.append(
                        f"disrupts {enemy_profile.team_name}'s Feats of Strength snowball "
                        f"({enemy_profile.feats_of_strength_rate * 100:.0f}% Feats, {enemy_profile.avg_voidgrubs:.1f} Grubs)"
                    )
                elif spec.scaling_score >= 9:
                    delta += 4
                    reasons.append("removes high-reliability late-game teamfight insurance")

            macro_note = (
                "; ".join(reasons).capitalize() + "."
                if reasons
                else f"Balanced tempo profile (early prio {spec.early_prio}/10, scaling {spec.scaling_score}/10)."
            )
            enriched.append(
                _RawCandidate(
                    champion=cand.champion,
                    action_type=cand.action_type,
                    target_role=cand.target_role,
                    base_score=max(10, min(99, cand.base_score + delta)),
                    sample_size=cand.sample_size,
                    wilson_lower_pct=cand.wilson_lower_pct,
                    flex_opportunity_warning=cand.flex_opportunity_warning,
                    pool_note=cand.pool_note,
                    macro_note=macro_note,
                    raw_citations=cand.raw_citations,
                )
            )

        return sorted(enriched, key=lambda c: (-c.base_score, -c.wilson_lower_pct, c.champion))


class SkepticVerifierAgent:
    """Agent 3: Zero-Trust verifier enforcing Fearless legality and strict citation grounding."""

    def verify_candidates(
        self,
        state: FearlessSeriesState,
        series_list: tuple[SeriesRecord, ...],
        acting_side: Side,
        action_type: ActionType,
        candidates: list[_RawCandidate],
        top_k: int = 5,
    ) -> tuple[tuple[DraftRecommendation, ...], int]:
        valid_game_keys: set[tuple[str, int]] = set()
        for series in series_list:
            for game in series.games:
                valid_game_keys.add((series.series_id, game.game_number))

        unavailable = state.unavailable_for_slot(acting_side, action_type)
        ally_picks = state.current_picks(acting_side)
        comp = _comp_metrics(ally_picks)
        slot = state.next_slot
        order = slot[0] if slot else 20

        verified_recs: list[DraftRecommendation] = []
        rejected_hallucinations = 0

        for cand in candidates:
            if cand.champion in unavailable or resolve_champion(cand.champion) is None:
                rejected_hallucinations += 1
                continue

            clean_citations: list[EvidenceCitation] = []
            for cit in cand.raw_citations:
                if (cit.series_id, cit.game_number) in valid_game_keys:
                    clean_citations.append(cit)
                else:
                    rejected_hallucinations += 1

            warnings: list[str] = []
            spec = resolve_champion(cand.champion)
            if cand.flex_opportunity_warning:
                warnings.append(cand.flex_opportunity_warning)
            if action_type == "PICK" and spec is not None:
                if comp["AD"] >= 3 and spec.damage_profile == "AD":
                    warnings.append("Damage skew trap: 4+ AD champions invite cheap armor stacking.")
                if order <= 11 and len(spec.roles) == 1:
                    warnings.append("Blind-pick exposure: single-role champion can be counter-picked in Phase 2.")
            if cand.sample_size < 2:
                warnings.append(
                    f"Low sample size (n={cand.sample_size}): treat win-rate estimate conservatively; verify structural fit."
                )

            confidence: ConfidenceLevel
            if len(clean_citations) >= 2 and cand.sample_size >= 2 and not any("trap" in w.lower() for w in warnings):
                confidence = "HIGH"
            elif len(clean_citations) >= 1:
                confidence = "MEDIUM"
            else:
                confidence = "LOW"

            skeptic_note = (
                f"Legal under {state.mode} · {len(clean_citations)} verified GRID citation(s) · "
                + (warnings[0] if warnings else "No structural draft traps detected.")
            )

            # Estimated Live Draft Win-Rate Impact delta (+0.5% to +5.5%) proportional to verified score & Wilson LB
            wr_delta = round(max(0.4, min(5.8, ((cand.base_score - 50) * 0.08) + (cand.wilson_lower_pct * 0.025))), 1)

            verified_recs.append(
                DraftRecommendation(
                    champion=cand.champion,
                    action_type=cand.action_type,
                    target_role=cand.target_role,
                    score=cand.base_score,
                    confidence=confidence,
                    sample_size=cand.sample_size,
                    wilson_lower_pct=cand.wilson_lower_pct,
                    winrate_delta_pct=wr_delta,
                    flex_opportunity_warning=cand.flex_opportunity_warning,
                    pool_scout_note=cand.pool_note,
                    macro_tempo_note=cand.macro_note,
                    skeptic_note=skeptic_note,
                    verified_legality=True,
                    verified_citations=tuple(clean_citations),
                    warnings=tuple(warnings),
                )
            )
            if len(verified_recs) >= top_k:
                break

        return tuple(verified_recs), rejected_hallucinations


def _sanitize_markdown_cell(text: str) -> str:
    """Prevent Markdown/CSV formula injection and line-break smuggling in exported briefings."""
    cleaned = " ".join(str(text).replace("|", "/").splitlines()).strip()
    if cleaned and cleaned[0] in ("=", "+", "-", "@"):
        cleaned = "'" + cleaned
    return cleaned


def build_anti_strat_briefing_markdown(
    state: FearlessSeriesState,
    report: CouncilReport,
) -> str:
    """M10: Generate 1-click Coach Anti-Strat Briefing in clean Markdown with verified GRID citations."""
    blue_m = report.macro_matchup.get("blue", {})
    red_m = report.macro_matchup.get("red", {})
    lines: list[str] = [
        f"# SkyDraft AI — Anti-Strat Coach Briefing (`{state.session_id}`)",
        "",
        f"- **Matchup:** {_sanitize_markdown_cell(state.blue_team)} (BLUE {state.blue_series_wins}) vs {_sanitize_markdown_cell(state.red_team)} (RED {state.red_series_wins})",
        f"- **Series State:** Game {state.current_game_number} · Bo{state.format_bo} · `{state.mode}`",
        f"- **Data Provenance:** `{report.data_source}` · {report.dataset_window} (Quarantined remakes: {report.quarantined_games})",
        f"- **Remaining Draft Equity:** {report.remaining_draft_equity.get('advantage', 'EVEN')} "
        f"(Blue {report.remaining_draft_equity.get('blue', {}).get('equity_score', 0)} vs Red {report.remaining_draft_equity.get('red', {}).get('equity_score', 0)})",
        f"- **Next-Game Side Advisor:** Recommend **{report.side_selection_advice.get('recommended_side_next_game', 'BLUE')}** — {report.side_selection_advice.get('rationale', '')}",
        "",
        "## 1. Fearless Lockout Vault",
        (
            ", ".join(f"`{c}`" for c in report.locked_champions)
            if report.locked_champions
            else "_No champions locked yet (Game 1)._"
        ),
        "",
        "## 2. Macro & 2026 Feats of Strength Comparison",
        "| Metric | Blue | Red |",
        "| :--- | ---: | ---: |",
        f"| Win Rate (Wilson LB) | {blue_m.get('win_rate_pct', 0)}% ({blue_m.get('wilson_lower_pct', 0)}%) | {red_m.get('win_rate_pct', 0)}% ({red_m.get('wilson_lower_pct', 0)}%) |",
        f"| Feats of Strength Rate | {blue_m.get('feats_of_strength_rate_pct', 0)}% | {red_m.get('feats_of_strength_rate_pct', 0)}% |",
        f"| Avg Gold Diff @15 | {blue_m.get('avg_gold_diff_15', 0):+.0f} | {red_m.get('avg_gold_diff_15', 0):+.0f} |",
        f"| Avg Voidgrubs / Dragons | {blue_m.get('avg_voidgrubs', 0)} / {blue_m.get('avg_dragons', 0)} | {red_m.get('avg_voidgrubs', 0)} / {red_m.get('avg_dragons', 0)} |",
        "",
        "## 3. Fearless Pinch Alerts",
    ]
    if report.depletion_alerts:
        lines.extend(f"- {a}" for a in report.depletion_alerts)
    else:
        lines.append("- _No critical role pinches triggered yet._")

    lines.extend(["", "## 4. Top Evidence-Locked Recommendations"])
    if not report.recommendations:
        lines.append("- _Draft complete — record game winner to advance to the next game._")
    else:
        for idx, rec in enumerate(report.recommendations, start=1):
            cites = ", ".join(f"`{c.series_id}:G{c.game_number}`" for c in rec.verified_citations) or "`structural-prior`"
            lines.append(
                f"{idx}. **{rec.action_type} {rec.champion}** ({rec.target_role or 'FLEX'}) — "
                f"Score `{rec.score}/100` · Confidence `{rec.confidence}` · Wilson LB `{rec.wilson_lower_pct:.0f}%` (n={rec.sample_size}) · Citations: {cites}"
            )
            lines.append(f"   - Pool: {rec.pool_scout_note}")
            lines.append(f"   - Macro: {rec.macro_tempo_note}")
            lines.append(f"   - Verifier: {rec.skeptic_note}")

    lines.append("")
    return "\n".join(lines)


def run_scouting_council(
    state: FearlessSeriesState,
    series_list: tuple[SeriesRecord, ...],
    data_source: DataSourceKind = "OFFLINE_VERIFIED_SAMPLE",
    quarantined_games: int = 0,
    top_k: int = 5,
) -> CouncilReport:
    """Execute the full 3-Agent Evidence-Locked Scouting Council v2.0 for the current turn."""
    t0 = time.monotonic()
    blue_profile = build_team_macro_profile(series_list, state.blue_team)
    red_profile = build_team_macro_profile(series_list, state.red_team)

    blue_mastery = _team_role_mastery_counts(series_list, state.blue_team)
    red_mastery = _team_role_mastery_counts(series_list, state.red_team)
    blue_roles, blue_flex_amb = exact_bipartite_role_assignment(state.current_picks("BLUE"), blue_mastery)
    red_roles, red_flex_amb = exact_bipartite_role_assignment(state.current_picks("RED"), red_mastery)

    draft_equity = compute_remaining_draft_equity(state, series_list)
    side_advice = compute_side_selection_advice(blue_profile, red_profile, state)
    live_winrate = compute_live_draft_winrate(state, blue_profile, red_profile, draft_equity)
    fearless_shift = compute_fearless_shift_insights(series_list, state.blue_team, state.red_team)
    window_stamp = dataset_window_summary(series_list)

    pool_agent = PoolScoutAgent()
    macro_agent = MacroTempoAgent()
    verifier_agent = SkepticVerifierAgent()

    depletion_alerts = tuple(
        pool_agent.analyze_depletion(state, series_list, state.blue_team, "BLUE")
        + pool_agent.analyze_depletion(state, series_list, state.red_team, "RED")
    )

    flex_amb_payload = {
        "blue_legal_assignments": blue_flex_amb,
        "blue_optimal_roles": blue_roles,
        "red_legal_assignments": red_flex_amb,
        "red_optimal_roles": red_roles,
    }

    slot = state.next_slot
    acting_side: Side | None = slot[2] if (slot is not None and not state.is_series_over) else None
    action_type: ActionType | None = slot[3] if (slot is not None and not state.is_series_over) else None

    ten_p = analyze_ten_players_and_prune(
        state=state,
        series_list=series_list,
        blue_profile=blue_profile,
        red_profile=red_profile,
        blue_assigned=blue_roles,
        red_assigned=red_roles,
        acting_side=acting_side,
        action_type=action_type,
    )
    win_breakdown = ten_p["win_probability_breakdown"]
    live_winrate = {
        **live_winrate,
        "blue_win_prob_pct": win_breakdown["blue_win_prob_pct"],
        "red_win_prob_pct": win_breakdown["red_win_prob_pct"],
        "sigma_pct": win_breakdown.get("sigma_pct", 0.0),
        "p10_pct": win_breakdown.get("p10_pct", win_breakdown["blue_win_prob_pct"]),
        "p90_pct": win_breakdown.get("p90_pct", win_breakdown["blue_win_prob_pct"]),
        "model": "Empirical Bayes + L2 Logistic + Expectimax MC (v4.0)",
    }

    if slot is None or state.is_series_over or acting_side is None or action_type is None:
        elapsed_ms = (time.monotonic() - t0) * 1000.0
        return CouncilReport(
            session_id=state.session_id,
            game_number=state.current_game_number,
            next_order=None,
            next_side=None,
            next_action=None,
            fearless_mode=state.mode,
            data_source=data_source,
            dataset_window=window_stamp,
            quarantined_games=quarantined_games,
            locked_champions=tuple(sorted(r.champion for r in state.fearless_lockout_records())),
            recommendations=(),
            depletion_alerts=depletion_alerts,
            macro_matchup={"blue": blue_profile.to_dict(), "red": red_profile.to_dict()},
            remaining_draft_equity=draft_equity,
            flex_ambiguity=flex_amb_payload,
            side_selection_advice=side_advice,
            live_winrate_impact=live_winrate,
            fearless_shift_insights=fearless_shift,
            verifier_passed=True,
            rejected_hallucinations=0,
            generated_ms=elapsed_ms,
            ten_player_analysis=ten_p["ten_player_analysis"],
            comp_diagnostics=ten_p["comp_diagnostics"],
            search_space_funnel=ten_p["search_space_funnel"],
            win_probability_breakdown=win_breakdown,
            calibrated_eval=ten_p.get("calibrated_eval", {}),
            uncertainty_band=ten_p.get("uncertainty_band", {}),
        )

    order, _phase, side, act = slot
    ally_profile = blue_profile if side == "BLUE" else red_profile
    enemy_profile = red_profile if side == "BLUE" else blue_profile

    raw_candidates = pool_agent.propose_candidates(state, series_list, side, act)
    macro_scored = macro_agent.score_and_annotate(state, side, ally_profile, enemy_profile, raw_candidates)

    # Inject 10-player conditional search-space exploit bonuses (synergy, counters, weakness exploitation)
    exploit_map: dict[str, tuple[int, str]] = ten_p["exploit_bonus_map"]
    pruned_scored: list[_RawCandidate] = []
    for cand in macro_scored:
        ex_pts, ex_reason = exploit_map.get(cand.champion, (0, ""))
        if ex_pts > 0 and ex_reason:
            new_macro = f"[EXPLOIT +{ex_pts}] {ex_reason.capitalize()}. {cand.macro_note}"
            pruned_scored.append(
                _RawCandidate(
                    champion=cand.champion,
                    action_type=cand.action_type,
                    target_role=cand.target_role,
                    base_score=max(10, min(99, cand.base_score + ex_pts)),
                    sample_size=cand.sample_size,
                    wilson_lower_pct=cand.wilson_lower_pct,
                    flex_opportunity_warning=cand.flex_opportunity_warning,
                    pool_note=cand.pool_note,
                    macro_note=new_macro,
                    raw_citations=cand.raw_citations,
                )
            )
        else:
            pruned_scored.append(cand)
    pruned_scored.sort(key=lambda c: (-c.base_score, -c.wilson_lower_pct, c.champion))

    verified_recs, rejected = verifier_agent.verify_candidates(
        state,
        series_list,
        side,
        act,
        pruned_scored,
        top_k=top_k,
    )

    elapsed_ms = (time.monotonic() - t0) * 1000.0
    return CouncilReport(
        session_id=state.session_id,
        game_number=state.current_game_number,
        next_order=order,
        next_side=side,
        next_action=act,
        fearless_mode=state.mode,
        data_source=data_source,
        dataset_window=window_stamp,
        quarantined_games=quarantined_games,
        locked_champions=tuple(sorted(r.champion for r in state.fearless_lockout_records())),
        recommendations=verified_recs,
        depletion_alerts=depletion_alerts,
        macro_matchup={"blue": blue_profile.to_dict(), "red": red_profile.to_dict()},
        remaining_draft_equity=draft_equity,
        flex_ambiguity=flex_amb_payload,
        side_selection_advice=side_advice,
        live_winrate_impact=live_winrate,
        fearless_shift_insights=fearless_shift,
        verifier_passed=all(r.verified_legality for r in verified_recs),
        rejected_hallucinations=rejected,
        generated_ms=elapsed_ms,
        ten_player_analysis=ten_p["ten_player_analysis"],
        comp_diagnostics=ten_p["comp_diagnostics"],
        search_space_funnel=ten_p["search_space_funnel"],
        win_probability_breakdown=win_breakdown,
        calibrated_eval=ten_p.get("calibrated_eval", {}),
        uncertainty_band=ten_p.get("uncertainty_band", {}),
    )
