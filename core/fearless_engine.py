"""Deterministic Bo3/Bo5 Hard & Soft Fearless Draft rules engine (100% stdlib)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from core.champion_catalog import CHAMPION_CATALOG, canonical_champion_name, resolve_champion
from core.models import (
    VALID_MODES,
    VALID_ROLES,
    ActionType,
    ActivePlayerSlot,
    CompletedGameSnapshot,
    DraftAction,
    DraftPhase,
    FearlessMode,
    LockoutRecord,
    Role,
    Side,
)

# Official 20-step League of Legends Tournament Draft order
TOURNAMENT_DRAFT_SLOTS: tuple[tuple[int, DraftPhase, Side, ActionType], ...] = (
    # Ban Phase 1 (1..6)
    (1, "BAN_1", "BLUE", "BAN"),
    (2, "BAN_1", "RED", "BAN"),
    (3, "BAN_1", "BLUE", "BAN"),
    (4, "BAN_1", "RED", "BAN"),
    (5, "BAN_1", "BLUE", "BAN"),
    (6, "BAN_1", "RED", "BAN"),
    # Pick Phase 1 (7..12): B1, R1-R2, B2-B3, R3
    (7, "PICK_1", "BLUE", "PICK"),
    (8, "PICK_1", "RED", "PICK"),
    (9, "PICK_1", "RED", "PICK"),
    (10, "PICK_1", "BLUE", "PICK"),
    (11, "PICK_1", "BLUE", "PICK"),
    (12, "PICK_1", "RED", "PICK"),
    # Ban Phase 2 (13..16): R, B, R, B
    (13, "BAN_2", "RED", "BAN"),
    (14, "BAN_2", "BLUE", "BAN"),
    (15, "BAN_2", "RED", "BAN"),
    (16, "BAN_2", "BLUE", "BAN"),
    # Pick Phase 2 (17..20): R4, B4-B5, R5
    (17, "PICK_2", "RED", "PICK"),
    (18, "PICK_2", "BLUE", "PICK"),
    (19, "PICK_2", "BLUE", "PICK"),
    (20, "PICK_2", "RED", "PICK"),
)


class DraftRuleViolationError(ValueError):
    """Raised when an attempted pick/ban violates tournament or Fearless rules."""


@dataclass(frozen=True, slots=True)
class FearlessSeriesState:
    """Immutable state of a live Bo3/Bo5 Fearless Draft War Room session."""

    session_id: str
    blue_team: str
    red_team: str
    format_bo: Literal[3, 5] = 5
    mode: FearlessMode = "HARD_FEARLESS"
    current_game_number: int = 1
    current_actions: tuple[DraftAction, ...] = ()
    completed_games: tuple[CompletedGameSnapshot, ...] = ()
    blue_roster: tuple[ActivePlayerSlot, ...] = ()
    red_roster: tuple[ActivePlayerSlot, ...] = ()

    def __post_init__(self) -> None:
        if not self.session_id.strip():
            raise ValueError("session_id must be non-empty")
        if not self.blue_team.strip() or not self.red_team.strip():
            raise ValueError("Both blue_team and red_team must be non-empty")
        if self.format_bo not in (3, 5):
            raise ValueError("format_bo must be 3 or 5")
        if self.mode not in VALID_MODES:
            raise ValueError(f"Unsupported fearless mode: {self.mode}")
        if self.current_game_number < 1 or self.current_game_number > self.format_bo:
            raise ValueError(f"current_game_number must be between 1 and {self.format_bo}")

    @property
    def next_slot(self) -> tuple[int, DraftPhase, Side, ActionType] | None:
        idx = len(self.current_actions)
        if idx >= len(TOURNAMENT_DRAFT_SLOTS):
            return None
        return TOURNAMENT_DRAFT_SLOTS[idx]

    @property
    def is_current_game_draft_complete(self) -> bool:
        return len(self.current_actions) == len(TOURNAMENT_DRAFT_SLOTS)

    @property
    def blue_series_wins(self) -> int:
        return sum(1 for g in self.completed_games if g.blue_team == self.blue_team and g.winner_side == "BLUE") + sum(
            1 for g in self.completed_games if g.red_team == self.blue_team and g.winner_side == "RED"
        )

    @property
    def red_series_wins(self) -> int:
        return sum(1 for g in self.completed_games if g.red_team == self.red_team and g.winner_side == "RED") + sum(
            1 for g in self.completed_games if g.blue_team == self.red_team and g.winner_side == "BLUE"
        )

    @property
    def is_series_over(self) -> bool:
        wins_needed = (self.format_bo // 2) + 1
        return self.blue_series_wins >= wins_needed or self.red_series_wins >= wins_needed

    def fearless_lockout_records(self) -> tuple[LockoutRecord, ...]:
        """All champions locked from prior games in this series with provenance."""
        if self.mode == "STANDARD":
            return ()
        records: list[LockoutRecord] = []
        for game in self.completed_games:
            for champ in game.blue_picks:
                records.append(
                    LockoutRecord(
                        champion=champ,
                        origin_game=game.game_number,
                        picked_by_side="BLUE",
                        picked_by_team=game.blue_team,
                    )
                )
            for champ in game.red_picks:
                records.append(
                    LockoutRecord(
                        champion=champ,
                        origin_game=game.game_number,
                        picked_by_side="RED",
                        picked_by_team=game.red_team,
                    )
                )
        return tuple(records)

    def fearless_locked_for_side(self, side: Side) -> frozenset[str]:
        """Champions locked by cross-game Fearless rules for the given side."""
        if self.mode == "STANDARD":
            return frozenset()
        records = self.fearless_lockout_records()
        if self.mode == "HARD_FEARLESS":
            return frozenset(r.champion for r in records)
        # SOFT_FEARLESS locks only champions previously picked by the SAME team
        team_name = self.blue_team if side == "BLUE" else self.red_team
        return frozenset(r.champion for r in records if r.picked_by_team == team_name)

    def current_game_used_champions(self) -> frozenset[str]:
        """Champions already picked or banned in the current game."""
        return frozenset(a.champion for a in self.current_actions)

    def unavailable_for_slot(self, side: Side, action_type: ActionType) -> frozenset[str]:
        """Complete set of illegal champions for (side, action_type) right now."""
        used_now = self.current_game_used_champions()
        if self.mode == "HARD_FEARLESS":
            # In Hard Fearless, previously picked champions are disabled from both picks and bans
            return used_now | self.fearless_locked_for_side(side)
        if self.mode == "SOFT_FEARLESS":
            if action_type == "PICK":
                return used_now | self.fearless_locked_for_side(side)
            return used_now
        return used_now

    def current_picks(self, side: Side) -> tuple[str, ...]:
        return tuple(a.champion for a in self.current_actions if a.side == side and a.action_type == "PICK")

    def current_bans(self, side: Side) -> tuple[str, ...]:
        return tuple(a.champion for a in self.current_actions if a.side == side and a.action_type == "BAN")

    def remaining_role_pool_counts(self, side: Side) -> dict[Role, int]:
        """Count how many catalog champions remain legal per role for `side`."""
        blocked = self.unavailable_for_slot(side, "PICK")
        counts: dict[Role, int] = dict.fromkeys(VALID_ROLES, 0)
        for spec in CHAMPION_CATALOG:
            if spec.name in blocked:
                continue
            for role in spec.roles:
                counts[role] += 1
        return counts

    def to_dict(self) -> dict[str, Any]:
        slot = self.next_slot
        lockouts = self.fearless_lockout_records()
        return {
            "session_id": self.session_id,
            "blue_team": self.blue_team,
            "red_team": self.red_team,
            "format_bo": self.format_bo,
            "mode": self.mode,
            "current_game_number": self.current_game_number,
            "blue_series_wins": self.blue_series_wins,
            "red_series_wins": self.red_series_wins,
            "is_series_over": self.is_series_over,
            "is_current_game_draft_complete": self.is_current_game_draft_complete,
            "next_slot": (
                {
                    "order": slot[0],
                    "phase": slot[1],
                    "side": slot[2],
                    "action_type": slot[3],
                    "team": self.blue_team if slot[2] == "BLUE" else self.red_team,
                }
                if slot is not None
                else None
            ),
            "current_actions": [a.to_dict() for a in self.current_actions],
            "blue_bans": list(self.current_bans("BLUE")),
            "red_bans": list(self.current_bans("RED")),
            "blue_picks": list(self.current_picks("BLUE")),
            "red_picks": list(self.current_picks("RED")),
            "blue_roster": [p.to_dict() for p in self.blue_roster],
            "red_roster": [p.to_dict() for p in self.red_roster],
            "fearless_lockouts": [r.to_dict() for r in lockouts],
            "completed_games": [g.to_dict() for g in self.completed_games],
            "remaining_role_pool_blue": self.remaining_role_pool_counts("BLUE"),
            "remaining_role_pool_red": self.remaining_role_pool_counts("RED"),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> FearlessSeriesState:
        """Rehydrate immutable state from JSON dictionary."""
        actions = tuple(
            DraftAction(
                order=int(a["order"]),
                phase=a["phase"],
                side=a["side"],
                action_type=a["action_type"],
                champion=str(a["champion"]),
                role_hint=a.get("role_hint"),
            )
            for a in payload.get("current_actions", [])
        )
        completed = tuple(
            CompletedGameSnapshot(
                game_number=int(g["game_number"]),
                blue_team=str(g["blue_team"]),
                red_team=str(g["red_team"]),
                winner_side=g["winner_side"],
                actions=tuple(
                    DraftAction(
                        order=int(a["order"]),
                        phase=a["phase"],
                        side=a["side"],
                        action_type=a["action_type"],
                        champion=str(a["champion"]),
                        role_hint=a.get("role_hint"),
                    )
                    for a in g.get("actions", [])
                ),
                blue_picks=tuple(str(c) for c in g.get("blue_picks", [])),
                red_picks=tuple(str(c) for c in g.get("red_picks", [])),
            )
            for g in payload.get("completed_games", [])
        )
        fmt = int(payload.get("format_bo", 5))
        if fmt not in (3, 5):
            raise ValueError(f"Invalid format_bo: {fmt}")
        fmt_lit: Literal[3, 5] = 3 if fmt == 3 else 5
        blue_roster = tuple(
            ActivePlayerSlot(
                role=p["role"],
                player_name=str(p["player_name"]),
                comfort_pool=tuple(str(c) for c in p.get("comfort_pool", [])),
            )
            for p in payload.get("blue_roster", [])
            if p.get("role") in VALID_ROLES
        )
        red_roster = tuple(
            ActivePlayerSlot(
                role=p["role"],
                player_name=str(p["player_name"]),
                comfort_pool=tuple(str(c) for c in p.get("comfort_pool", [])),
            )
            for p in payload.get("red_roster", [])
            if p.get("role") in VALID_ROLES
        )
        return cls(
            session_id=str(payload["session_id"]),
            blue_team=str(payload["blue_team"]),
            red_team=str(payload["red_team"]),
            format_bo=fmt_lit,
            mode=payload.get("mode", "HARD_FEARLESS"),
            current_game_number=int(payload.get("current_game_number", 1)),
            current_actions=actions,
            completed_games=completed,
            blue_roster=blue_roster,
            red_roster=red_roster,
        )


def apply_draft_action(
    state: FearlessSeriesState,
    champion: str,
    role_hint: Role | None = None,
) -> FearlessSeriesState:
    """Validate and apply the next pick or ban in the 20-step draft sequence."""
    if state.is_series_over:
        raise DraftRuleViolationError("Series has already been decided")
    slot = state.next_slot
    if slot is None:
        raise DraftRuleViolationError("Current game draft is already complete (20/20 actions)")

    canon = canonical_champion_name(champion)
    if not canon:
        raise DraftRuleViolationError("Champion name cannot be empty")
    if resolve_champion(canon) is None:
        raise DraftRuleViolationError(f"Unknown champion '{champion}'. Pick a champion from the catalog.")

    order, phase, side, action_type = slot
    unavailable = state.unavailable_for_slot(side, action_type)
    if canon in unavailable:
        if canon in state.current_game_used_champions():
            raise DraftRuleViolationError(f"Champion '{canon}' was already picked or banned in Game {state.current_game_number}")
        raise DraftRuleViolationError(
            f"Fearless Draft lockout violation: '{canon}' is permanently locked from an earlier game in this series"
        )

    if role_hint is not None and role_hint not in VALID_ROLES:
        raise DraftRuleViolationError(f"Invalid role_hint '{role_hint}'")

    new_action = DraftAction(
        order=order,
        phase=phase,
        side=side,
        action_type=action_type,
        champion=canon,
        role_hint=role_hint,
    )
    return FearlessSeriesState(
        session_id=state.session_id,
        blue_team=state.blue_team,
        red_team=state.red_team,
        format_bo=state.format_bo,
        mode=state.mode,
        current_game_number=state.current_game_number,
        current_actions=(*state.current_actions, new_action),
        completed_games=state.completed_games,
        blue_roster=state.blue_roster,
        red_roster=state.red_roster,
    )


def undo_last_action(state: FearlessSeriesState) -> FearlessSeriesState:
    """Revert the most recent pick/ban in the current game."""
    if not state.current_actions:
        raise DraftRuleViolationError("No actions to undo in the current game")
    return FearlessSeriesState(
        session_id=state.session_id,
        blue_team=state.blue_team,
        red_team=state.red_team,
        format_bo=state.format_bo,
        mode=state.mode,
        current_game_number=state.current_game_number,
        current_actions=state.current_actions[:-1],
        completed_games=state.completed_games,
        blue_roster=state.blue_roster,
        red_roster=state.red_roster,
    )


def update_active_rosters(
    state: FearlessSeriesState,
    blue_roster: tuple[ActivePlayerSlot, ...],
    red_roster: tuple[ActivePlayerSlot, ...],
) -> FearlessSeriesState:
    """Update the 10 active match players and custom comfort pools without mutating draft picks."""
    return FearlessSeriesState(
        session_id=state.session_id,
        blue_team=state.blue_team,
        red_team=state.red_team,
        format_bo=state.format_bo,
        mode=state.mode,
        current_game_number=state.current_game_number,
        current_actions=state.current_actions,
        completed_games=state.completed_games,
        blue_roster=blue_roster,
        red_roster=red_roster,
    )


def complete_game_and_advance(
    state: FearlessSeriesState,
    winner_side: Side,
    swap_sides_next_game: bool = False,
) -> FearlessSeriesState:
    """Lock all 10 picked champions into the Fearless vault and advance to Game N+1."""
    if not state.is_current_game_draft_complete:
        raise DraftRuleViolationError(
            f"Cannot finish Game {state.current_game_number}: only {len(state.current_actions)}/20 draft actions recorded"
        )
    if winner_side not in ("BLUE", "RED"):
        raise DraftRuleViolationError(f"winner_side must be BLUE or RED, got {winner_side!r}")

    snapshot = CompletedGameSnapshot(
        game_number=state.current_game_number,
        blue_team=state.blue_team,
        red_team=state.red_team,
        winner_side=winner_side,
        actions=state.current_actions,
        blue_picks=state.current_picks("BLUE"),
        red_picks=state.current_picks("RED"),
    )
    completed = (*state.completed_games, snapshot)

    next_blue = state.red_team if swap_sides_next_game else state.blue_team
    next_red = state.blue_team if swap_sides_next_game else state.red_team
    next_blue_roster = state.red_roster if swap_sides_next_game else state.blue_roster
    next_red_roster = state.blue_roster if swap_sides_next_game else state.red_roster
    next_game_num = min(state.current_game_number + 1, state.format_bo)

    return FearlessSeriesState(
        session_id=state.session_id,
        blue_team=next_blue,
        red_team=next_red,
        format_bo=state.format_bo,
        mode=state.mode,
        current_game_number=next_game_num,
        current_actions=(),
        completed_games=completed,
        blue_roster=next_blue_roster,
        red_roster=next_red_roster,
    )


def simulate_what_if(
    state: FearlessSeriesState,
    hypothetical_champions: tuple[str, ...],
) -> dict[str, Any]:
    """Pure side-effect-free simulation of upcoming picks/bans to inspect pool shrinkage."""
    sim = state
    applied: list[dict[str, Any]] = []
    for champ in hypothetical_champions:
        slot = sim.next_slot
        if slot is None:
            break
        sim = apply_draft_action(sim, champ)
        applied.append({"order": slot[0], "side": slot[2], "action_type": slot[3], "champion": canonical_champion_name(champ)})

    before_blue = state.remaining_role_pool_counts("BLUE")
    after_blue = sim.remaining_role_pool_counts("BLUE")
    before_red = state.remaining_role_pool_counts("RED")
    after_red = sim.remaining_role_pool_counts("RED")

    return {
        "applied_steps": applied,
        "projected_next_slot": sim.to_dict()["next_slot"],
        "blue_pool_delta": {r: after_blue[r] - before_blue[r] for r in VALID_ROLES},
        "red_pool_delta": {r: after_red[r] - before_red[r] for r in VALID_ROLES},
        "remaining_blue_by_role": after_blue,
        "remaining_red_by_role": after_red,
    }
