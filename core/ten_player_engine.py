"""10-Player Active Roster Conditioning, Comp Diagnostics & Search-Space Pruning Engine (100% stdlib).

Implements live conditional draft analytics for Bo3/Bo5 Fearless Draft:
- Tracks all 10 active players (5 Blue + 5 Red) mapped onto locked/open slots.
- Computes 5-factor logistic live win probability conditioned on locked picks + active player pools.
- Diagnoses real-time team strengths, structural vulnerabilities (Full AD, No Frontline, Immobile
  Carry Exposed, Passive Early Atakhan Risk, Role Chokepoint Pinch), 6-axis radar & jungle pathing.
- Prunes the 70-champion search space step-by-step into a narrow exploit set targeting enemy flaws.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Any

from core.calibrated_winprob import (
    aggregate_team_macro_prior,
    expectimax_monte_carlo_completion,
    fearless_game_side_benchmarks,
    load_calibrated_model,
    spatial_heatmap_for_team,
)
from core.champion_catalog import CHAMPION_CATALOG, canonical_champion_name, resolve_champion
from core.fearless_engine import FearlessSeriesState
from core.models import (
    VALID_ROLES,
    ActionType,
    ActivePlayerSlot,
    Role,
    SeriesRecord,
    Side,
    TeamMacroProfile,
)

# High-value competitive pro synergy pairs (both directions evaluated symmetrically)
SYNERGY_PAIRS: tuple[tuple[str, str, int, str], ...] = (
    ("Vi", "Ahri", 8, "Point-and-click dive lock into charm burst"),
    ("Vi", "Orianna", 8, "Unavoidable ball-delivery engage combo"),
    ("Nocturne", "Orianna", 9, "Paranoia dive + Shockwave backline wipe"),
    ("Jarvan IV", "Rumble", 9, "Cataclysm + Equalizer choke-point melt"),
    ("Jarvan IV", "Orianna", 8, "Cataclysm lock into guaranteed Shockwave"),
    ("Sejuani", "Renekton", 7, "Instant melee Permafrost stacks in skirmish"),
    ("Sejuani", "Yone", 7, "Double-melee chain CC & engage layering"),
    ("Sejuani", "Jax", 7, "Fast melee stun proc + 2v2 topside skirmish"),
    ("Lucian", "Nami", 9, "Classic lane-dominance burst duo"),
    ("Lucian", "Milio", 8, "Extended range passive trigger & cleanse safety"),
    ("Kalista", "Renata Glasc", 9, "Fate's Call bailout + lethal level-2 lane"),
    ("Kalista", "Rell", 8, "Double-engage bot lane with objective smite secure"),
    ("Ashe", "Braum", 8, "Perma-slow passive stun lock in 2v2"),
    ("Ashe", "Rell", 7, "Global Arrow pick into crash-down follow-up"),
    ("Xayah", "Rakan", 9, "Signature Xayah-Rakan lane synergy & safety"),
    ("Kai'Sa", "Nautilus", 8, "Reliable passive plasma proc & dive access"),
    ("Kai'Sa", "Rell", 8, "Multi-target AoE plasma setup"),
    ("Zeri", "Lulu", 8, "Hyper-carry peel & attack-speed steroids"),
    ("Jinx", "Lulu", 9, "Protect-the-hypercarry reset engine"),
    ("Jinx", "Tahm Kench", 8, "Devour save enables free late-game resets"),
    ("Aphelios", "Thresh", 8, "Lantern mobility for immobile hyper-carry"),
    ("Aphelios", "Lulu", 8, "Front-to-back scaling shield wall"),
    ("Caitlyn", "Karma", 8, "Relentless turret-plate poke & prio"),
    ("Varus", "Karma", 7, "Double-range bot priority for early drakes"),
    ("Maokai", "Jayce", 8, "Zone-control saplings enable safe siege poke"),
    ("Rumble", "Skarner", 7, "Suppression hold inside Equalizer zone"),
    ("Taliyah", "Poppy", 8, "Double anti-dash zone lock for objectives"),
    ("Galio", "Camille", 9, "Hextech Ultimatum + Hero's Entrance global lock"),
    ("Galio", "Vi", 8, "Dive-enable mid/jungle skirmish core"),
)

# Direct pro counter relationships: (counter_champ, target_champ, bonus, reason)
COUNTER_MATCHUPS: tuple[tuple[str, str, int, str], ...] = (
    ("Poppy", "Vi", 9, "Steadfast Presence cancels Vault Breaker dive"),
    ("Poppy", "Lee Sin", 8, "Shuts down dash engages & kick setups"),
    ("Poppy", "Rakan", 9, "Interrupts Grand Entrance engage reliably"),
    ("Poppy", "Ambessa", 8, "Punishes multi-dash skirmish mobility"),
    ("Poppy", "Kalista", 8, "Grounds Martial Poise hops in teamfights"),
    ("Braum", "Nautilus", 7, "Unbreakable blocks follow-up burst on hooks"),
    ("Braum", "Ornn", 8, "Shield intercepts Call of the Forge God"),
    ("Braum", "Ashe", 7, "Blocks Enchanted Crystal Arrow engage"),
    ("Renata Glasc", "Leona", 8, "Handshake + Hostile Takeover punish hard dive"),
    ("Renata Glasc", "Rell", 8, "Disengages engage clump & turns fight"),
    ("Taliyah", "Ambessa", 8, "Unraveled Earth punishes continuous dashes"),
    ("Taliyah", "Kalista", 8, "Stuns repeated passive hops"),
    ("Taliyah", "Sylas", 7, "Punishes chains & dash mobility"),
    ("K'Sante", "Aatrox", 7, "Armor scaling neutralizes pure AD drain"),
    ("Ornn", "Renekton", 7, "Armor scaling out-values early AD bully"),
    ("Jax", "Camille", 8, "Counter Strike dominates side-lane trades"),
    ("Gnar", "K'Sante", 7, "Ranged poke pressures melee tank lane"),
    ("Rumble", "K'Sante", 7, "Early AP lane pressure before MR items"),
    ("Sylas", "Maokai", 8, "High-value stolen Nature's Grasp ultimate"),
    ("Sylas", "Alistar", 8, "Stolen Unbreakable Will makes Sylas unkillable"),
    ("Sylas", "Rell", 7, "Hijacks AoE engage ultimate cleanly"),
    ("Vi", "Varus", 8, "Unstoppable lockdown on immobile carry"),
    ("Vi", "Jinx", 8, "Point-and-click dive threatens reset carry"),
    ("Nocturne", "Varus", 8, "Nearsight isolates immobile marksman"),
    ("Nocturne", "Orianna", 7, "Punishes immobile control mage positioning"),
    ("Skarner", "Zeri", 7, "Suppression locks mobile hyper-carry"),
    ("Xayah", "Vi", 8, "Featherstorm dodges Cease and Desist lockdown"),
    ("Xayah", "Nocturne", 8, "Untargetable ultimate denies dive burst"),
    ("Ezreal", "Nautilus", 7, "Arcane Shift buffers hook engage safely"),
    ("Sivir", "Nautilus", 7, "Spell shield denies hook picks"),
)

IMMOBILE_CARRIES: frozenset[str] = frozenset(
    {"Varus", "Ashe", "Jhin", "Jinx", "Aphelios", "Orianna", "Syndra", "Viktor", "Hwei", "Smolder"}
)
DIVE_PUNISHERS: frozenset[str] = frozenset(
    {"Vi", "Nocturne", "Jarvan IV", "Camille", "Rell", "Nautilus", "Leona", "Skarner", "Ambessa", "Wukong"}
)
ANTI_DIVE_DEFENDERS: frozenset[str] = frozenset(
    {"Poppy", "Braum", "Renata Glasc", "Xayah", "Lulu", "Milio", "Tahm Kench", "Taliyah", "Galio"}
)
DASH_HEAVY_CHAMPS: frozenset[str] = frozenset(
    {"Ambessa", "Kalista", "Rakan", "Lee Sin", "Vi", "Jax", "Camille", "Ahri", "LeBlanc", "Akali", "Yone", "Sylas", "Lucian", "Zeri"}
)


def _wilson_lb(wins: int, games: int, z: float = 1.645) -> float:
    if games <= 0:
        return 0.0
    w = max(0, min(wins, games))
    n = float(games)
    p = w / n
    z2 = z * z
    denom = 1.0 + (z2 / n)
    center = p + (z2 / (2.0 * n))
    margin = z * math.sqrt(((p * (1.0 - p)) + (z2 / (4.0 * n))) / n)
    return max(0.0, min(1.0, (center - margin) / denom))


def infer_default_roster_for_team(
    series_list: tuple[SeriesRecord, ...],
    team_name: str,
) -> tuple[ActivePlayerSlot, ...]:
    """Infer the 5 active starters and top verified comfort champions per role from dataset history."""
    target = team_name.strip().lower()
    # Map renamed orgs cleanly so roster lookups match historic splits
    if target in ("team liquid", "team liquid honda", "team liquid alienware"):
        targets = {"team liquid", "team liquid honda", "team liquid alienware"}
    else:
        targets = {target}
    role_player_counts: dict[Role, Counter[str]] = defaultdict(Counter)
    player_champ_counts: dict[tuple[Role, str], Counter[str]] = defaultdict(Counter)

    for series in series_list:
        for game in series.games:
            for side_stats in (game.blue, game.red):
                if side_stats.team_name.strip().lower() not in targets:
                    continue
                for pp in side_stats.player_picks:
                    role_player_counts[pp.role][pp.player_name] += 1
                    player_champ_counts[(pp.role, pp.player_name)][pp.champion] += 1

    short = "".join(ch for ch in team_name.split()[0] if ch.isalnum())[:6].upper() or "TEAM"
    slots: list[ActivePlayerSlot] = []
    for role in VALID_ROLES:
        top_players = role_player_counts.get(role)
        if top_players:
            pname = top_players.most_common(1)[0][0]
            top_champs = tuple(c for c, _ in player_champ_counts[(role, pname)].most_common(6))
        else:
            pname = f"{short}_{role.title()}"
            top_champs = ()
        slots.append(ActivePlayerSlot(role=role, player_name=pname, comfort_pool=top_champs))
    return tuple(slots)


def resolve_effective_roster(
    state: FearlessSeriesState,
    series_list: tuple[SeriesRecord, ...],
    side: Side,
) -> tuple[ActivePlayerSlot, ...]:
    """Return explicit session roster if supplied, merged with dataset-inferred defaults."""
    team_name = state.blue_team if side == "BLUE" else state.red_team
    inferred = {s.role: s for s in infer_default_roster_for_team(series_list, team_name)}
    explicit = {s.role: s for s in (state.blue_roster if side == "BLUE" else state.red_roster)}
    result: list[ActivePlayerSlot] = []
    for role in VALID_ROLES:
        base = inferred[role]
        ov = explicit.get(role)
        if ov is not None:
            merged_pool: list[str] = []
            for c in (*ov.comfort_pool, *base.comfort_pool):
                cn = canonical_champion_name(c)
                if resolve_champion(cn) is not None and cn not in merged_pool:
                    merged_pool.append(cn)
            result.append(
                ActivePlayerSlot(
                    role=role,
                    player_name=ov.player_name.strip() or base.player_name,
                    comfort_pool=tuple(merged_pool[:8]),
                )
            )
        else:
            result.append(base)
    return tuple(result)


def _player_history_index(
    series_list: tuple[SeriesRecord, ...],
    team_name: str,
) -> tuple[dict[tuple[str, str], tuple[int, int]], dict[tuple[Role, str], tuple[int, int]]]:
    """Build `(player_lower, champ) -> (games, wins)` and `(role, champ) -> (games, wins)` for a team."""
    target = team_name.strip().lower()
    targets = {"team liquid", "team liquid honda", "team liquid alienware"} if target in ("team liquid", "team liquid honda", "team liquid alienware") else {target}
    p_games: Counter[tuple[str, str]] = Counter()
    p_wins: Counter[tuple[str, str]] = Counter()
    r_games: Counter[tuple[Role, str]] = Counter()
    r_wins: Counter[tuple[Role, str]] = Counter()

    for series in series_list:
        for game in series.games:
            for st in (game.blue, game.red):
                if st.team_name.strip().lower() not in targets:
                    continue
                for pp in st.player_picks:
                    pkey = (pp.player_name.strip().lower(), pp.champion)
                    rkey = (pp.role, pp.champion)
                    p_games[pkey] += 1
                    r_games[rkey] += 1
                    if st.won:
                        p_wins[pkey] += 1
                        r_wins[rkey] += 1

    return (
        {k: (g, p_wins[k]) for k, g in p_games.items()},
        {k: (g, r_wins[k]) for k, g in r_games.items()},
    )


def compute_comp_diagnostics(
    team_name: str,
    picks: tuple[str, ...],
    assigned_roles: dict[Role, str],
    enemy_picks: tuple[str, ...],
    profile: TeamMacroProfile,
) -> dict[str, Any]:
    """Compute live AD/AP/Tank balance, 6-axis comp radar, strengths, vulnerabilities & jungle plan."""
    specs = [s for c in picks if (s := resolve_champion(c)) is not None]
    n = len(specs)

    dmg_counts: dict[str, int] = {"AD": 0, "AP": 0, "HYBRID": 0, "TANK": 0}
    arch_counts: Counter[str] = Counter()
    for s in specs:
        dmg_counts[s.damage_profile] += 1
        arch_counts[s.archetype] += 1

    if n > 0:
        ad_units = dmg_counts["AD"] + 0.5 * dmg_counts["HYBRID"]
        ap_units = dmg_counts["AP"] + 0.5 * dmg_counts["HYBRID"]
        tank_units = float(dmg_counts["TANK"])
        total_u = max(1.0, ad_units + ap_units + tank_units)
        ad_pct = int(round((ad_units / total_u) * 100))
        ap_pct = int(round((ap_units / total_u) * 100))
        tank_pct = max(0, 100 - ad_pct - ap_pct)
        early_avg = round(sum(s.early_prio for s in specs) / n, 1)
        late_avg = round(sum(s.scaling_score for s in specs) / n, 1)
    else:
        ad_pct = ap_pct = tank_pct = 0
        early_avg = late_avg = 5.0

    mid_avg = round((early_avg + late_avg) / 2.0, 1)

    # 6-Axis Radar (0..100 normalized for clean SVG rendering)
    engage_score = min(100, arch_counts["ENGAGE"] * 34 + (20 if dmg_counts["TANK"] >= 1 else 0) + arch_counts["PICK"] * 12)
    poke_score = min(100, arch_counts["POKE"] * 38 + (15 if ap_pct >= 35 else 0))
    pick_score = min(100, arch_counts["PICK"] * 36 + arch_counts["ENGAGE"] * 14)
    protect_score = min(100, arch_counts["PROTECT"] * 42 + dmg_counts["TANK"] * 16)
    split_score = min(100, arch_counts["SPLIT"] * 42 + (15 if late_avg >= 7.5 else 0))
    scaling_score = min(100, int(round(late_avg * 10)))

    radar = {
        "engage": engage_score,
        "poke": poke_score,
        "pick": pick_score,
        "protect": protect_score,
        "split": split_score,
        "scaling": scaling_score,
    }

    # Evaluate strengths & vulnerabilities dynamically as picks arrive
    strengths: list[str] = []
    vulnerabilities: list[dict[str, str]] = []

    if n >= 2:
        if dmg_counts["AD"] >= 2 and dmg_counts["AP"] == 0 and dmg_counts["HYBRID"] == 0:
            vulnerabilities.append(
                {
                    "code": "FULL_AD_RISK",
                    "severity": "HIGH" if n >= 3 else "MEDIUM",
                    "label": f"Heavy AD skew ({dmg_counts['AD']}/{n} AD, 0 AP)",
                    "exploit": "Stack Armor frontline (K'Sante/Ornn/Skarner/Sejuani) to tank DPS cheaply.",
                }
            )
        if dmg_counts["AP"] >= 3 and dmg_counts["AD"] == 0:
            vulnerabilities.append(
                {
                    "code": "FULL_AP_RISK",
                    "severity": "HIGH",
                    "label": f"Heavy AP skew ({dmg_counts['AP']}/{n} AP)",
                    "exploit": "Magic-resist bruisers & Force of Nature frontline nullify burst.",
                }
            )
        if (n >= 4 and dmg_counts["TANK"] == 0) or (n >= 3 and dmg_counts["TANK"] == 0 and arch_counts["ENGAGE"] == 0):
            vulnerabilities.append(
                {
                    "code": "NO_FRONTLINE",
                    "severity": "HIGH",
                    "label": f"Zero dedicated Tank frontline across {n} picks",
                    "exploit": "Force objective choke points with hard engage or long-range poke.",
                }
            )
        elif n >= 3 and arch_counts["ENGAGE"] == 0 and arch_counts["PICK"] == 0:
            vulnerabilities.append(
                {
                    "code": "LOW_ENGAGE",
                    "severity": "MEDIUM",
                    "label": "No reliable initiation tool locked",
                    "exploit": "Draft siege poke or side-lane split push to avoid favorable 5v5s.",
                }
            )

        immobile_exposed = [c for c in picks if c in IMMOBILE_CARRIES]
        if immobile_exposed and arch_counts["PROTECT"] == 0 and not any(c in ANTI_DIVE_DEFENDERS for c in picks):
            vulnerabilities.append(
                {
                    "code": "IMMOBILE_CARRY_EXPOSED",
                    "severity": "HIGH",
                    "label": f"Immobile carry exposed ({', '.join(immobile_exposed[:2])}, no peel)",
                    "exploit": "Lock unstoppable dive/pick (Vi, Nocturne, Jarvan IV, Rell, Camille).",
                }
            )

        if n >= 2 and early_avg < 6.6:
            vulnerabilities.append(
                {
                    "code": "PASSIVE_EARLY_ATAKHAN_RISK",
                    "severity": "MEDIUM",
                    "label": f"Passive early tempo ({early_avg}/10) — Feats & Atakhan at risk",
                    "exploit": "Pick high-prio jungle/lanes to snowball 3+ Voidgrubs & Feats of Strength.",
                }
            )

        dash_count = sum(1 for c in picks if c in DASH_HEAVY_CHAMPS)
        if dash_count >= 2:
            vulnerabilities.append(
                {
                    "code": "DASH_HEAVY_EXPOSED",
                    "severity": "MEDIUM",
                    "label": f"Dash-reliant skirmish core ({dash_count} mobile threats)",
                    "exploit": "Counter with anti-dash zone control (Poppy, Taliyah, Renata Glasc).",
                }
            )

    if n >= 1:
        if early_avg >= 7.8:
            strengths.append(f"Explosive early skirmish prio ({early_avg}/10) — strong Feats of Strength setup.")
        if late_avg >= 8.0:
            strengths.append(f"High late-game teamfight ceiling ({late_avg}/10 scaling).")
        if engage_score >= 60:
            strengths.append(f"Reliable hard-engage initiation ({engage_score}/100).")
        if dmg_counts["AD"] >= 1 and dmg_counts["AP"] >= 1 and dmg_counts["TANK"] >= 1:
            strengths.append("Balanced AD/AP/Frontline damage triad prevents cheap resistance stacking.")
        if protect_score >= 50:
            strengths.append("Strong peel & disengage layer protecting carries.")

    # Synergy pairs currently active in picks
    pick_set = set(picks)
    enemy_set = set(enemy_picks)
    active_synergies: list[str] = []
    synergy_score_raw = 0
    for a, b, bonus, reason in SYNERGY_PAIRS:
        if a in pick_set and b in pick_set:
            synergy_score_raw += bonus
            active_synergies.append(f"{a} + {b}: {reason}")

    active_counters: list[str] = []
    counter_score_raw = 0
    for ctr, tgt, bonus, reason in COUNTER_MATCHUPS:
        if ctr in pick_set and tgt in enemy_set:
            counter_score_raw += bonus
            active_counters.append(f"{ctr} > {tgt}: {reason}")

    if active_synergies:
        strengths.insert(0, f"Proven combo live: {active_synergies[0]}.")

    # Jungle pathing & 2026 objective blueprint (directly answers Category 2 macro coaching prompt)
    jgl_champ = assigned_roles.get("JUNGLE")
    top_champ = assigned_roles.get("TOP")
    bot_champ = assigned_roles.get("BOT")
    jgl_spec = resolve_champion(jgl_champ) if jgl_champ else None
    top_spec = resolve_champion(top_champ) if top_champ else None
    bot_spec = resolve_champion(bot_champ) if bot_champ else None

    if jgl_spec and jgl_spec.early_prio >= 8:
        path_style = f"3-Camp Aggressive Clear / Invade ({jgl_champ} early prio {jgl_spec.early_prio}/10)"
    elif jgl_spec and jgl_spec.scaling_score >= 8:
        path_style = f"Full-Clear Tempo into 6-Minute Objective Contest ({jgl_champ})"
    else:
        path_style = "Adaptive Split-Map Pathing around winning lane priority"

    top_prio = top_spec.early_prio if top_spec else 6
    bot_prio = bot_spec.early_prio if bot_spec else 6
    has_macro_grubs = profile.avg_voidgrubs > 0 or profile.avg_dragons > 0
    if not has_macro_grubs:
        objective_focus = "Topside Voidgrubs vs Botside Dragons (click a cited game to stream .zst macro telemetry)"
    elif top_prio >= bot_prio or profile.avg_voidgrubs >= 3.2:
        objective_focus = f"Topside Voidgrubs Priority (hist {profile.avg_voidgrubs:.1f} Grubs/G) -> Herald -> First Tower Feat"
    else:
        objective_focus = f"Botside Dragon Stacking (hist {profile.avg_dragons:.1f} Drakes/G) -> 20m Atakhan Control"

    if early_avg >= 7.6 and late_avg < 7.2:
        win_condition = f"{team_name} must snowball Feats of Strength before 18m via {objective_focus.split('->')[0].strip()}."
    elif late_avg >= 7.8:
        win_condition = f"Stabilize early lane states, trade cross-map objectives, and force 5v5 fights at 3-item spike ({late_avg}/10 scaling)."
    elif engage_score >= 60:
        win_condition = "Control river vision 45s early and punish mispositioned carries with layered hard engage."
    else:
        win_condition = "Play around flexible lane assignments and secure 2/3 Feats of Strength to dictate mid-game tempo."

    return {
        "team_name": team_name,
        "picks_count": n,
        "damage_split": {"ad_pct": ad_pct, "ap_pct": ap_pct, "tank_pct": tank_pct},
        "power_curve": {"early": early_avg, "mid": mid_avg, "late": late_avg},
        "radar": radar,
        "strengths": strengths[:4],
        "vulnerabilities": vulnerabilities[:4],
        "active_synergies": active_synergies[:4],
        "active_counters": active_counters[:4],
        "synergy_score": synergy_score_raw,
        "counter_score": counter_score_raw,
        "jungle_blueprint": {
            "pathing_call": path_style,
            "objective_priority": objective_focus,
            "feats_rate_pct": round(profile.feats_of_strength_rate * 100.0, 1),
            "win_condition": win_condition,
        },
    }


def analyze_ten_players_and_prune(
    state: FearlessSeriesState,
    series_list: tuple[SeriesRecord, ...],
    blue_profile: TeamMacroProfile,
    red_profile: TeamMacroProfile,
    blue_assigned: dict[Role, str],
    red_assigned: dict[Role, str],
    acting_side: Side | None,
    action_type: ActionType | None,
) -> dict[str, Any]:
    """Run full 10-player conditioning, 5-factor logistic win-prob, and search-space pruning."""
    blue_roster = resolve_effective_roster(state, series_list, "BLUE")
    red_roster = resolve_effective_roster(state, series_list, "RED")

    blue_p_hist, blue_r_hist = _player_history_index(series_list, state.blue_team)
    red_p_hist, red_r_hist = _player_history_index(series_list, state.red_team)

    blue_locked_pool = state.unavailable_for_slot("BLUE", "PICK")
    red_locked_pool = state.unavailable_for_slot("RED", "PICK")

    def _evaluate_side_players(
        roster: tuple[ActivePlayerSlot, ...],
        assigned: dict[Role, str],
        p_hist: dict[tuple[str, str], tuple[int, int]],
        r_hist: dict[tuple[Role, str], tuple[int, int]],
        unavailable: frozenset[str],
    ) -> tuple[list[dict[str, Any]], float, float, list[dict[str, Any]]]:
        rows: list[dict[str, Any]] = []
        locked_mastery_sum = 0.0
        open_pool_equity_sum = 0.0
        chokepoints: list[dict[str, Any]] = []

        for slot in roster:
            pkey_name = slot.player_name.strip().lower()
            picked = assigned.get(slot.role)

            # Build full comfort list combining explicit comfort_pool + historical picks
            hist_champs = [
                (c, g, w, _wilson_lb(w, g))
                for (pn, c), (g, w) in p_hist.items()
                if pn == pkey_name
            ]
            comfort_names: list[str] = []
            for c in slot.comfort_pool:
                if c not in comfort_names:
                    comfort_names.append(c)
            for c, _, _, _ in sorted(hist_champs, key=lambda x: (-x[3], -x[1], x[0])):
                if c not in comfort_names:
                    comfort_names.append(c)

            open_comfort = [c for c in comfort_names if c not in unavailable]
            locked_comfort = [c for c in comfort_names if c in unavailable and c != picked]

            if picked is not None:
                pg, pw = p_hist.get((pkey_name, picked), (0, 0))
                rg, rw = r_hist.get((slot.role, picked), (0, 0))
                games = pg if pg > 0 else rg
                wins = pw if pg > 0 else rw
                wilson_pct = round(_wilson_lb(wins, games) * 100.0, 1) if games > 0 else 0.0
                in_comfort = picked in comfort_names
                if games >= 2 and wilson_pct >= 40.0:
                    fit = "SIGNATURE"
                    mastery_val = 1.0 + (wilson_pct / 100.0)
                elif in_comfort or games >= 1:
                    fit = "COMFORT"
                    mastery_val = 0.45 + (wilson_pct / 150.0)
                else:
                    fit = "OFF_POOL"
                    mastery_val = -0.55
                locked_mastery_sum += mastery_val
                rows.append(
                    {
                        "role": slot.role,
                        "player_name": slot.player_name,
                        "status": "LOCKED",
                        "locked_champion": picked,
                        "pool_fit": fit,
                        "games_on_pick": games,
                        "wins_on_pick": wins,
                        "wilson_pct": wilson_pct,
                        "comfort_pool": comfort_names[:6],
                        "available_comfort": open_comfort[:6],
                        "locked_comfort_count": len(locked_comfort),
                    }
                )
            else:
                # Open player slot still needs a champion!
                pool_depth = len(open_comfort)
                open_pool_equity_sum += min(2.0, pool_depth * 0.45)
                if comfort_names and pool_depth <= 2:
                    chokepoints.append(
                        {
                            "role": slot.role,
                            "player_name": slot.player_name,
                            "remaining_comfort": open_comfort,
                            "locked_count": len(locked_comfort),
                        }
                    )
                rows.append(
                    {
                        "role": slot.role,
                        "player_name": slot.player_name,
                        "status": "OPEN",
                        "locked_champion": None,
                        "pool_fit": "OPEN",
                        "games_on_pick": 0,
                        "wins_on_pick": 0,
                        "wilson_pct": 0.0,
                        "comfort_pool": comfort_names[:6],
                        "available_comfort": open_comfort[:6],
                        "locked_comfort_count": len(locked_comfort),
                    }
                )
        return rows, locked_mastery_sum, open_pool_equity_sum, chokepoints

    blue_players, blue_mastery_s, blue_open_eq, blue_chokes = _evaluate_side_players(
        blue_roster, blue_assigned, blue_p_hist, blue_r_hist, blue_locked_pool
    )
    red_players, red_mastery_s, red_open_eq, red_chokes = _evaluate_side_players(
        red_roster, red_assigned, red_p_hist, red_r_hist, red_locked_pool
    )

    blue_picks = state.current_picks("BLUE")
    red_picks = state.current_picks("RED")
    blue_comp = compute_comp_diagnostics(state.blue_team, blue_picks, blue_assigned, red_picks, blue_profile)
    red_comp = compute_comp_diagnostics(state.red_team, red_picks, red_assigned, blue_picks, red_profile)

    # Inject chokepoint vulnerabilities directly into comp diagnostics
    for chk in blue_chokes:
        blue_comp["vulnerabilities"].append(
            {
                "code": "ROLE_CHOKEPOINT_PINCH",
                "severity": "HIGH",
                "label": f"{chk['player_name']} ({chk['role']}) pinched to {len(chk['remaining_comfort'])} comfort pick(s)",
                "exploit": f"Target-ban {', '.join(chk['remaining_comfort']) or 'open meta'} in Phase 2 to force off-comfort.",
            }
        )
    for chk in red_chokes:
        red_comp["vulnerabilities"].append(
            {
                "code": "ROLE_CHOKEPOINT_PINCH",
                "severity": "HIGH",
                "label": f"{chk['player_name']} ({chk['role']}) pinched to {len(chk['remaining_comfort'])} comfort pick(s)",
                "exploit": f"Target-ban {', '.join(chk['remaining_comfort']) or 'open meta'} in Phase 2 to force off-comfort.",
            }
        )

    # SkyDraft v4.0: Calibrated Empirical Bayes + L2 Logistic Regression + Expectimax/MC uncertainty band
    b_r_names = tuple(s.player_name for s in blue_roster)
    r_r_names = tuple(s.player_name for s in red_roster)
    b_fb = (
        blue_profile.wilson_win_rate_lower if blue_profile.games_played else 0.5,
        blue_profile.avg_gold_diff_15,
        blue_profile.first_tower_rate if blue_profile.games_played else 0.5,
        blue_profile.first_blood_rate if blue_profile.games_played else 0.5,
        blue_profile.avg_voidgrubs if blue_profile.games_played else 1.95,
        blue_profile.avg_dragons if blue_profile.games_played else 2.30,
    )
    r_fb = (
        red_profile.wilson_win_rate_lower if red_profile.games_played else 0.5,
        red_profile.avg_gold_diff_15,
        red_profile.first_tower_rate if red_profile.games_played else 0.5,
        red_profile.first_blood_rate if red_profile.games_played else 0.5,
        red_profile.avg_voidgrubs if red_profile.games_played else 1.95,
        red_profile.avg_dragons if red_profile.games_played else 2.30,
    )
    b_roster_tuples = tuple((s.role, s.player_name, s.comfort_pool) for s in blue_roster)
    r_roster_tuples = tuple((s.role, s.player_name, s.comfort_pool) for s in red_roster)
    unavail_pick = state.unavailable_for_slot("BLUE", "PICK") | state.unavailable_for_slot("RED", "PICK")
    mc = expectimax_monte_carlo_completion(
        blue_team=state.blue_team,
        red_team=state.red_team,
        blue_picks=blue_picks,
        red_picks=red_picks,
        blue_assigned=blue_assigned,
        red_assigned=red_assigned,
        blue_roster=b_roster_tuples,
        red_roster=r_roster_tuples,
        unavailable=unavail_pick,
        blue_p_hist=blue_p_hist,
        red_p_hist=red_p_hist,
        blue_macro_fallback=b_fb,
        red_macro_fallback=r_fb,
        rollouts=64,
    )
    cal_model = load_calibrated_model()
    blue_pct = float(mc["expected_blue_pct"])
    red_pct = float(mc["expected_red_pct"])
    sigma_pct = float(mc["sigma_pct"])
    win_breakdown = {
        "blue_win_prob_pct": blue_pct,
        "red_win_prob_pct": red_pct,
        "sigma_pct": sigma_pct,
        "p10_pct": float(mc["p10_pct"]),
        "p90_pct": float(mc["p90_pct"]),
        "r5_counter_risk_pct": float(mc["r5_counter_risk_pct"]),
        "open_slots_remaining": int(mc["open_slots_remaining"]),
        "rollouts": int(mc["rollouts"]),
        "method": str(mc["method"]),
        "locked_players_count": len(blue_picks) + len(red_picks),
        "blue_locked_count": len(blue_picks),
        "red_locked_count": len(red_picks),
        "factors": mc["base_factors"] if mc["base_factors"] else [
            {
                "key": "fallback_prior",
                "label": "Calibrated Blue-Side Prior",
                "blue_delta_pct": 2.7,
            }
        ],
    }
    uncertainty_band = {
        "expected_blue_pct": blue_pct,
        "expected_red_pct": red_pct,
        "sigma_pct": sigma_pct,
        "p10_pct": float(mc["p10_pct"]),
        "p90_pct": float(mc["p90_pct"]),
        "r5_counter_risk_pct": float(mc["r5_counter_risk_pct"]),
        "open_slots_remaining": int(mc["open_slots_remaining"]),
        "rollouts": int(mc["rollouts"]),
        "method": str(mc["method"]),
    }
    val_section = cal_model.get("validation") or {}
    cv_5fold = val_section.get("cv_5fold") or {}
    ts_holdout = val_section.get("time_split_2026_holdout") or val_section.get("time_split_2026") or {}
    blue_jungler = next((s.player_name for s in blue_roster if s.role == "JUNGLE"), "")
    red_jungler = next((s.player_name for s in red_roster if s.role == "JUNGLE"), "")

    def _compute_side_pinch(players: list[dict[str, Any]], locked_global_count: int) -> dict[str, Any]:
        open_p = [p for p in players if p["status"] == "OPEN"]
        pinched_roles = [
            {
                "role": p["role"],
                "player": p["player_name"],
                "open_comfort": len(p["available_comfort"]),
                "locked_comfort": int(p["locked_comfort_count"]),
                "targets": list(p["available_comfort"][:3]),
            }
            for p in open_p
            if p["comfort_pool"] and len(p["available_comfort"]) <= 2
        ]
        # Quantified 0..100 Fearless Pinch Index combining game exhaustion + open-role chokepoints
        base_exhaust = min(55, (state.current_game_number - 1) * 14 + locked_global_count)
        role_pressure = min(45, len(pinched_roles) * 20)
        score = min(100, base_exhaust + role_pressure)
        return {
            "pinch_index": score,
            "severity": "CRITICAL" if score >= 65 else ("ELEVATED" if score >= 35 else "STABLE"),
            "pinched_roles": pinched_roles,
        }

    locked_global_cnt = len(state.fearless_lockout_records())
    calibrated_eval = {
        "schema_version": cal_model.get("schema_version", "5.0"),
        "model_type": cal_model.get("model_type", "empirical_bayes_l2_logistic_temporal_decay_stdlib"),
        "valid_games": (cal_model.get("dataset_summary") or {}).get("valid_games", 0),
        "patch_span": (cal_model.get("dataset_summary") or {}).get("patch_span", "15.1..16.x"),
        "temporal_half_life_days": (cal_model.get("hyperparams") or {}).get("temporal_half_life_days"),
        "blue_side_win_rate_pct": round(float((cal_model.get("dataset_summary") or {}).get("blue_side_win_rate", 0.5268)) * 100.0, 2),
        "cv_5fold": cv_5fold,
        "time_split_2026_holdout": ts_holdout,
        "game_number_side_rates": fearless_game_side_benchmarks(),
        "spatial_heatmaps": {
            "blue": spatial_heatmap_for_team(state.blue_team, blue_jungler),
            "red": spatial_heatmap_for_team(state.red_team, red_jungler),
        },
        "aggregate_macro_priors": {
            "blue": aggregate_team_macro_prior(state.blue_team),
            "red": aggregate_team_macro_prior(state.red_team),
        },
        "fearless_pinch_meter": {
            "game_number": state.current_game_number,
            "global_locked_count": locked_global_cnt,
            "blue": _compute_side_pinch(blue_players, locked_global_cnt),
            "red": _compute_side_pinch(red_players, locked_global_cnt),
        },
    }
    _unused_roster_check = (b_r_names, r_r_names)

    # Search-Space Pruning & Weakness Exploitation Bonus Map for the active turn
    exploit_bonus: dict[str, tuple[int, str]] = {}
    funnel: dict[str, Any] = {
        "catalog_total": len(CHAMPION_CATALOG),
        "after_fearless_and_bans": 0,
        "open_roles_target": [],
        "role_legal_candidates": 0,
        "roster_matched_candidates": 0,
        "weakness_targeted_candidates": 0,
        "active_exploits": [],
        "pruning_summary": "Draft complete — advance to next Fearless game.",
    }

    if acting_side is not None and action_type is not None:
        ally_players = blue_players if acting_side == "BLUE" else red_players
        enemy_players = red_players if acting_side == "BLUE" else blue_players
        ally_comp = blue_comp if acting_side == "BLUE" else red_comp
        enemy_comp = red_comp if acting_side == "BLUE" else blue_comp
        ally_picks_now = blue_picks if acting_side == "BLUE" else red_picks
        enemy_picks_now = red_picks if acting_side == "BLUE" else blue_picks
        unavailable = state.unavailable_for_slot(acting_side, action_type)

        legal_all = [s for s in CHAMPION_CATALOG if s.name not in unavailable]
        target_players = ally_players if action_type == "PICK" else enemy_players
        open_target_roles = [p["role"] for p in target_players if p["status"] == "OPEN"]
        open_target_comfort: set[str] = set()
        for p in target_players:
            if p["status"] == "OPEN":
                open_target_comfort.update(p["available_comfort"])

        role_legal = [s for s in legal_all if any(r in open_target_roles for r in s.roles)]
        roster_matched = [s for s in role_legal if s.name in open_target_comfort]

        enemy_vuln_codes = {v["code"] for v in enemy_comp["vulnerabilities"]}
        ally_vuln_codes = {v["code"] for v in ally_comp["vulnerabilities"]}
        active_exploits: list[str] = []

        if action_type == "PICK":
            if "FULL_AD_RISK" in enemy_vuln_codes:
                active_exploits.append("Exploit Enemy Heavy AD -> Prioritize Armor Frontline (TANK)")
            if "IMMOBILE_CARRY_EXPOSED" in enemy_vuln_codes:
                active_exploits.append("Exploit Exposed Immobile Carry -> Prioritize Unstoppable Dive/Pick")
            if "NO_FRONTLINE" in enemy_vuln_codes:
                active_exploits.append("Exploit Zero Enemy Frontline -> Prioritize Hard Engage / Poke")
            if "DASH_HEAVY_EXPOSED" in enemy_vuln_codes:
                active_exploits.append("Exploit Enemy Mobility -> Prioritize Anti-Dash Zone Control")
            if "PASSIVE_EARLY_ATAKHAN_RISK" in enemy_vuln_codes:
                active_exploits.append("Exploit Slow Enemy Tempo -> Prioritize Early Prio for Feats & Atakhan")
            if "FULL_AD_RISK" in ally_vuln_codes:
                active_exploits.append("Patch Own Comp Deficit -> Inject AP / Hybrid Damage")
            if "NO_FRONTLINE" in ally_vuln_codes:
                active_exploits.append("Patch Own Comp Deficit -> Lock Frontline Tank / Engage")
        else:
            enemy_chokes = red_chokes if acting_side == "BLUE" else blue_chokes
            for chk in enemy_chokes:
                if chk["remaining_comfort"]:
                    active_exploits.append(
                        f"Pinch {chk['player_name']} ({chk['role']}) -> Target-ban {', '.join(chk['remaining_comfort'][:2])}"
                    )
            if not active_exploits:
                active_exploits.append(
                    f"Prune bans strictly to Enemy Open Roles ({'/'.join(open_target_roles) or 'ALL'})"
                )

        # Score each role-legal candidate for weakness exploitation, synergy, counter & player comfort
        for spec in role_legal:
            bonus = 0
            reasons: list[str] = []

            if action_type == "PICK":
                if spec.name in open_target_comfort:
                    bonus += 10
                    matched_p = next(
                        (p["player_name"] for p in ally_players if p["status"] == "OPEN" and spec.name in p["available_comfort"]),
                        "starter",
                    )
                    reasons.append(f"matches {matched_p}'s verified comfort pool")

                # Exploit enemy vulnerabilities
                if "FULL_AD_RISK" in enemy_vuln_codes and spec.damage_profile == "TANK":
                    bonus += 12
                    reasons.append("punishes enemy heavy-AD skew with armor frontline")
                if "IMMOBILE_CARRY_EXPOSED" in enemy_vuln_codes and spec.name in DIVE_PUNISHERS:
                    bonus += 12
                    reasons.append("exploits enemy immobile carry with direct dive lock")
                if "NO_FRONTLINE" in enemy_vuln_codes and spec.archetype in ("ENGAGE", "POKE"):
                    bonus += 9
                    reasons.append("exploits enemy lack of frontline")
                if "DASH_HEAVY_EXPOSED" in enemy_vuln_codes and spec.name in ANTI_DIVE_DEFENDERS:
                    bonus += 10
                    reasons.append("shuts down enemy dash-heavy core")
                if "PASSIVE_EARLY_ATAKHAN_RISK" in enemy_vuln_codes and spec.early_prio >= 8:
                    bonus += 7
                    reasons.append("punishes passive enemy draft for Feats & Atakhan")

                # Fix own vulnerabilities
                if "FULL_AD_RISK" in ally_vuln_codes and spec.damage_profile in ("AP", "HYBRID"):
                    bonus += 11
                    reasons.append("fixes ally AD-heavy damage skew")
                if "NO_FRONTLINE" in ally_vuln_codes and spec.damage_profile == "TANK":
                    bonus += 10
                    reasons.append("adds missing frontline stability")

                # Direct synergy with already-locked allies
                for a, b, s_pts, s_desc in SYNERGY_PAIRS:
                    if (spec.name == a and b in ally_picks_now) or (spec.name == b and a in ally_picks_now):
                        bonus += min(10, s_pts)
                        partner = b if spec.name == a else a
                        reasons.append(f"synergizes with {partner} ({s_desc})")
                        break

                # Direct counter against already-locked enemies
                for ctr, tgt, c_pts, c_desc in COUNTER_MATCHUPS:
                    if spec.name == ctr and tgt in enemy_picks_now:
                        bonus += min(10, c_pts)
                        reasons.append(f"counters enemy {tgt} ({c_desc})")
                        break
            else:
                # BAN turn: squeeze enemy open players' remaining comfort pools & block enemy counters
                if spec.name in open_target_comfort:
                    bonus += 11
                    matched_e = next(
                        (p["player_name"] for p in enemy_players if p["status"] == "OPEN" and spec.name in p["available_comfort"]),
                        "enemy starter",
                    )
                    reasons.append(f"pinches {matched_e}'s remaining open comfort pool")
                # Block champions that would directly counter our already-locked picks!
                for ctr, tgt, c_pts, c_desc in COUNTER_MATCHUPS:
                    if spec.name == ctr and tgt in ally_picks_now:
                        bonus += min(11, c_pts + 2)
                        reasons.append(f"protects ally {tgt} from direct counter ({c_desc})")
                        break
                # Block champions that would patch enemy's glaring vulnerability!
                if "FULL_AD_RISK" in enemy_vuln_codes and spec.damage_profile == "AP":
                    bonus += 8
                    reasons.append("locks enemy into full-AD trap by denying AP outlet")
                if "NO_FRONTLINE" in enemy_vuln_codes and spec.damage_profile == "TANK":
                    bonus += 8
                    reasons.append("denies enemy their last frontline tank outlet")

            if bonus > 0:
                exploit_bonus[spec.name] = (min(26, bonus), "; ".join(reasons[:2]))

        narrow_targets = sum(1 for _, (b, _) in exploit_bonus.items() if b >= 9)
        funnel = {
            "catalog_total": len(CHAMPION_CATALOG),
            "after_fearless_and_bans": len(legal_all),
            "open_roles_target": open_target_roles,
            "role_legal_candidates": len(role_legal),
            "roster_matched_candidates": len(roster_matched),
            "weakness_targeted_candidates": narrow_targets,
            "active_exploits": active_exploits[:4],
            "pruning_summary": (
                f"Pruned {len(CHAMPION_CATALOG)} -> {len(legal_all)} legal -> {len(role_legal)} open-role "
                f"({'/'.join(open_target_roles) or 'ALL'}) -> {narrow_targets} high-leverage exploit targets."
            ),
        }

    return {
        "ten_player_analysis": {
            "blue_team": state.blue_team,
            "red_team": state.red_team,
            "locked_total": len(blue_picks) + len(red_picks),
            "blue_players": blue_players,
            "red_players": red_players,
        },
        "comp_diagnostics": {
            "blue": blue_comp,
            "red": red_comp,
        },
        "search_space_funnel": funnel,
        "win_probability_breakdown": win_breakdown,
        "calibrated_eval": calibrated_eval,
        "uncertainty_band": uncertainty_band,
        "exploit_bonus_map": exploit_bonus,
    }
