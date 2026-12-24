"""Immutable domain models for SkyDraft AI v2.0 (100% Python stdlib)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

Side = Literal["BLUE", "RED"]
ActionType = Literal["BAN", "PICK"]
DraftPhase = Literal["BAN_1", "PICK_1", "BAN_2", "PICK_2"]
FearlessMode = Literal["HARD_FEARLESS", "SOFT_FEARLESS", "STANDARD"]
Role = Literal["TOP", "JUNGLE", "MID", "BOT", "SUPPORT"]
Archetype = Literal["ENGAGE", "POKE", "PROTECT", "PICK", "SPLIT", "SCALING"]
DamageProfile = Literal["AD", "AP", "HYBRID", "TANK"]
ConfidenceLevel = Literal["HIGH", "MEDIUM", "LOW"]
DataSourceKind = Literal["GRID_OFFICIAL_STARTER", "GRID_LIVE", "OFFLINE_VERIFIED_SAMPLE"]

VALID_ROLES: tuple[Role, ...] = ("TOP", "JUNGLE", "MID", "BOT", "SUPPORT")
VALID_SIDES: tuple[Side, ...] = ("BLUE", "RED")
VALID_MODES: tuple[FearlessMode, ...] = ("HARD_FEARLESS", "SOFT_FEARLESS", "STANDARD")


@dataclass(frozen=True, slots=True)
class ChampionSpec:
    """Static strategic metadata for a League of Legends champion."""

    name: str
    roles: tuple[Role, ...]
    archetype: Archetype
    damage_profile: DamageProfile
    early_prio: int
    scaling_score: int

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Champion name must be non-empty")
        if not self.roles:
            raise ValueError(f"Champion {self.name} must define at least one role")
        if not (1 <= self.early_prio <= 10):
            raise ValueError("early_prio must be in [1, 10]")
        if not (1 <= self.scaling_score <= 10):
            raise ValueError("scaling_score must be in [1, 10]")


@dataclass(frozen=True, slots=True)
class DraftAction:
    """Single pick or ban slot within a 20-step tournament draft."""

    order: int
    phase: DraftPhase
    side: Side
    action_type: ActionType
    champion: str
    role_hint: Role | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "order": self.order,
            "phase": self.phase,
            "side": self.side,
            "action_type": self.action_type,
            "champion": self.champion,
            "role_hint": self.role_hint,
        }


@dataclass(frozen=True, slots=True)
class LockoutRecord:
    """Provenance record for a champion locked by Fearless Draft rules."""

    champion: str
    origin_game: int
    picked_by_side: Side
    picked_by_team: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "champion": self.champion,
            "origin_game": self.origin_game,
            "picked_by_side": self.picked_by_side,
            "picked_by_team": self.picked_by_team,
        }


@dataclass(frozen=True, slots=True)
class CompletedGameSnapshot:
    """Immutable record of a finished game in an active Fearless series."""

    game_number: int
    blue_team: str
    red_team: str
    winner_side: Side
    actions: tuple[DraftAction, ...]
    blue_picks: tuple[str, ...]
    red_picks: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "game_number": self.game_number,
            "blue_team": self.blue_team,
            "red_team": self.red_team,
            "winner_side": self.winner_side,
            "actions": [a.to_dict() for a in self.actions],
            "blue_picks": list(self.blue_picks),
            "red_picks": list(self.red_picks),
        }


@dataclass(frozen=True, slots=True)
class ActivePlayerSlot:
    """Active match participant bound to one of the 5 team roles for live draft conditioning."""

    role: Role
    player_name: str
    comfort_pool: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "role": self.role,
            "player_name": self.player_name,
            "comfort_pool": list(self.comfort_pool),
        }


@dataclass(frozen=True, slots=True)
class PlayerPickRecord:
    """Player-level champion appearance inside a GRID game state."""

    player_name: str
    role: Role
    champion: str
    player_id: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "player_id": self.player_id,
            "player_name": self.player_name,
            "role": self.role,
            "champion": self.champion,
        }


@dataclass(frozen=True, slots=True)
class TeamGameStats:
    """Single-team telemetry for one competitive League of Legends game.

    Fields sourced from GRID `.jsonl.zst` event streams (`gold_diff_15`, objectives,
    first-tower, first-blood, bans) are strictly `None` when a stream is unavailable —
    never fabricated or guessed from match outcome.
    """

    team_id: str
    team_name: str
    side: Side
    won: bool
    kills: int
    deaths: int
    gold_diff_15: int | None
    voidgrubs: int | None
    dragons: int | None
    heralds: int | None
    barons: int | None
    first_tower: bool | None
    first_blood: bool | None
    picks: tuple[str, ...]
    bans: tuple[str, ...]
    player_picks: tuple[PlayerPickRecord, ...] = ()
    damage_dealt: int = 0
    vision_score: float = 0.0
    has_real_telemetry: bool = True
    dragon_types: dict[str, int] = field(default_factory=dict)

    @property
    def secured_feats_of_strength(self) -> bool | None:
        """2025-2026 LoL Feats of Strength proxy: >= 2 of (First Blood, First Tower, >=3 early Epics).

        Returns `None` when underlying objective/first-event telemetry is unavailable.
        """
        if self.first_blood is None or self.first_tower is None or self.voidgrubs is None or self.dragons is None:
            return None
        early_epics = (self.voidgrubs >= 3) or ((self.voidgrubs + self.dragons) >= 4)
        score = int(self.first_blood) + int(self.first_tower) + int(early_epics)
        return score >= 2

    def to_dict(self) -> dict[str, Any]:
        return {
            "team_id": self.team_id,
            "team_name": self.team_name,
            "side": self.side,
            "won": self.won,
            "kills": self.kills,
            "deaths": self.deaths,
            "gold_diff_15": self.gold_diff_15,
            "voidgrubs": self.voidgrubs,
            "dragons": self.dragons,
            "heralds": self.heralds,
            "barons": self.barons,
            "first_tower": self.first_tower,
            "first_blood": self.first_blood,
            "secured_feats_of_strength": self.secured_feats_of_strength,
            "has_real_telemetry": self.has_real_telemetry,
            "dragon_types": dict(self.dragon_types),
            "picks": list(self.picks),
            "bans": list(self.bans),
            "player_picks": [pp.to_dict() for pp in self.player_picks],
            "damage_dealt": self.damage_dealt,
            "vision_score": round(self.vision_score, 1),
        }


@dataclass(frozen=True, slots=True)
class GameRecord:
    """Single completed pro game parsed from GRID Series State or clean-room bundle."""

    game_number: int
    duration_sec: int
    patch: str
    blue: TeamGameStats
    red: TeamGameStats

    def to_dict(self) -> dict[str, Any]:
        return {
            "game_number": self.game_number,
            "duration_sec": self.duration_sec,
            "duration_min": round(self.duration_sec / 60.0, 1),
            "patch": self.patch,
            "blue": self.blue.to_dict(),
            "red": self.red.to_dict(),
        }


@dataclass(frozen=True, slots=True)
class SeriesRecord:
    """Multi-game competitive series matching GRID Central Data + Series State."""

    series_id: str
    tournament_name: str
    start_time_utc: str
    format_bo: Literal[1, 3, 5]
    source: DataSourceKind
    games: tuple[GameRecord, ...]


@dataclass(frozen=True, slots=True)
class EvidenceCitation:
    """Verifiable pointer to a concrete GRID series and game."""

    series_id: str
    game_number: int
    tournament: str
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "series_id": self.series_id,
            "game_number": self.game_number,
            "tournament": self.tournament,
            "detail": self.detail,
        }


@dataclass(frozen=True, slots=True)
class TeamMacroProfile:
    """Aggregated macro, Feats of Strength, and side-bias telemetry for one team."""

    team_name: str
    games_played: int
    wins: int
    blue_games: int
    blue_wins: int
    red_games: int
    red_wins: int
    avg_gold_diff_15: float
    avg_voidgrubs: float
    avg_dragons: float
    avg_heralds: float
    first_tower_rate: float
    first_blood_rate: float
    feats_of_strength_rate: float
    avg_duration_min: float
    wilson_win_rate_lower: float
    top_picks: tuple[tuple[str, int, int, float], ...]
    top_bans_against: tuple[tuple[str, int], ...]
    flex_champions: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        win_rate = round((self.wins / self.games_played) * 100.0, 1) if self.games_played else 0.0
        blue_wr = round((self.blue_wins / self.blue_games) * 100.0, 1) if self.blue_games else 0.0
        red_wr = round((self.red_wins / self.red_games) * 100.0, 1) if self.red_games else 0.0
        return {
            "team_name": self.team_name,
            "games_played": self.games_played,
            "wins": self.wins,
            "win_rate_pct": win_rate,
            "wilson_lower_pct": round(self.wilson_win_rate_lower * 100.0, 1),
            "blue_games": self.blue_games,
            "blue_win_rate_pct": blue_wr,
            "red_games": self.red_games,
            "red_win_rate_pct": red_wr,
            "avg_gold_diff_15": round(self.avg_gold_diff_15, 0),
            "avg_voidgrubs": round(self.avg_voidgrubs, 2),
            "avg_dragons": round(self.avg_dragons, 2),
            "avg_heralds": round(self.avg_heralds, 2),
            "first_tower_rate_pct": round(self.first_tower_rate * 100.0, 1),
            "first_blood_rate_pct": round(self.first_blood_rate * 100.0, 1),
            "feats_of_strength_rate_pct": round(self.feats_of_strength_rate * 100.0, 1),
            "avg_duration_min": round(self.avg_duration_min, 1),
            "top_picks": [
                {
                    "champion": champ,
                    "games": g,
                    "wins": w,
                    "win_rate_pct": round((w / g) * 100.0, 1) if g else 0.0,
                    "wilson_lower_pct": round(wl * 100.0, 1),
                }
                for champ, g, w, wl in self.top_picks
            ],
            "top_bans_against": [{"champion": champ, "bans": b} for champ, b in self.top_bans_against],
            "flex_champions": list(self.flex_champions),
        }


@dataclass(frozen=True, slots=True)
class DraftRecommendation:
    """Evidence-locked recommendation vetted by all three scouting agents."""

    champion: str
    action_type: ActionType
    target_role: Role | None
    score: int
    confidence: ConfidenceLevel
    pool_scout_note: str
    macro_tempo_note: str
    skeptic_note: str
    verified_legality: bool
    sample_size: int = 0
    wilson_lower_pct: float = 0.0
    winrate_delta_pct: float = 0.0
    flex_opportunity_warning: str | None = None
    verified_citations: tuple[EvidenceCitation, ...] = field(default_factory=tuple)
    warnings: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "champion": self.champion,
            "action_type": self.action_type,
            "target_role": self.target_role,
            "score": self.score,
            "confidence": self.confidence,
            "sample_size": self.sample_size,
            "wilson_lower_pct": round(self.wilson_lower_pct, 1),
            "winrate_delta_pct": round(self.winrate_delta_pct, 1),
            "flex_opportunity_warning": self.flex_opportunity_warning,
            "pool_scout_note": self.pool_scout_note,
            "macro_tempo_note": self.macro_tempo_note,
            "skeptic_note": self.skeptic_note,
            "verified_legality": self.verified_legality,
            "verified_citations": [c.to_dict() for c in self.verified_citations],
            "warnings": list(self.warnings),
        }


@dataclass(frozen=True, slots=True)
class CouncilReport:
    """Complete 3-agent scouting output for the current draft turn."""

    session_id: str
    game_number: int
    next_order: int | None
    next_side: Side | None
    next_action: ActionType | None
    fearless_mode: FearlessMode
    data_source: DataSourceKind
    dataset_window: str
    quarantined_games: int
    locked_champions: tuple[str, ...]
    recommendations: tuple[DraftRecommendation, ...]
    depletion_alerts: tuple[str, ...]
    macro_matchup: dict[str, Any]
    remaining_draft_equity: dict[str, Any]
    flex_ambiguity: dict[str, Any]
    side_selection_advice: dict[str, Any]
    live_winrate_impact: dict[str, Any]
    fearless_shift_insights: dict[str, Any]
    verifier_passed: bool
    rejected_hallucinations: int
    generated_ms: float
    ten_player_analysis: dict[str, Any] = field(default_factory=dict)
    comp_diagnostics: dict[str, Any] = field(default_factory=dict)
    search_space_funnel: dict[str, Any] = field(default_factory=dict)
    win_probability_breakdown: dict[str, Any] = field(default_factory=dict)
    calibrated_eval: dict[str, Any] = field(default_factory=dict)
    uncertainty_band: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "game_number": self.game_number,
            "next_order": self.next_order,
            "next_side": self.next_side,
            "next_action": self.next_action,
            "fearless_mode": self.fearless_mode,
            "data_source": self.data_source,
            "dataset_window": self.dataset_window,
            "quarantined_games": self.quarantined_games,
            "locked_champions": list(self.locked_champions),
            "recommendations": [r.to_dict() for r in self.recommendations],
            "depletion_alerts": list(self.depletion_alerts),
            "macro_matchup": self.macro_matchup,
            "remaining_draft_equity": self.remaining_draft_equity,
            "flex_ambiguity": self.flex_ambiguity,
            "side_selection_advice": self.side_selection_advice,
            "live_winrate_impact": self.live_winrate_impact,
            "fearless_shift_insights": self.fearless_shift_insights,
            "ten_player_analysis": self.ten_player_analysis,
            "comp_diagnostics": self.comp_diagnostics,
            "search_space_funnel": self.search_space_funnel,
            "win_probability_breakdown": self.win_probability_breakdown,
            "calibrated_eval": self.calibrated_eval,
            "uncertainty_band": self.uncertainty_band,
            "verifier_passed": self.verifier_passed,
            "rejected_hallucinations": self.rejected_hallucinations,
            "generated_ms": round(self.generated_ms, 2),
        }
