"""Tests for the deterministic Bo3/Bo5 Hard & Soft Fearless Draft engine."""

from __future__ import annotations

import random

import pytest

from core.champion_catalog import CHAMPION_CATALOG
from core.fearless_engine import (
    TOURNAMENT_DRAFT_SLOTS,
    DraftRuleViolationError,
    FearlessSeriesState,
    apply_draft_action,
    complete_game_and_advance,
    simulate_what_if,
    undo_last_action,
)


def _draft_full_game(state: FearlessSeriesState, picks_and_bans: list[str]) -> FearlessSeriesState:
    assert len(picks_and_bans) == 20
    cur = state
    for champ in picks_and_bans:
        cur = apply_draft_action(cur, champ)
    return cur


def test_official_20_step_draft_sequence_and_hard_fearless_lockout() -> None:
    state = FearlessSeriesState(
        session_id="s-hard-1",
        blue_team="Cloud9 Kia",
        red_team="Team Liquid",
        format_bo=5,
        mode="HARD_FEARLESS",
    )
    first_20 = [c.name for c in CHAMPION_CATALOG[:20]]
    completed_draft = _draft_full_game(state, first_20)
    assert completed_draft.is_current_game_draft_complete
    assert completed_draft.next_slot is None
    assert len(completed_draft.current_picks("BLUE")) == 5
    assert len(completed_draft.current_picks("RED")) == 5
    assert len(completed_draft.current_bans("BLUE")) == 5
    assert len(completed_draft.current_bans("RED")) == 5

    # Advance to Game 2 -> all 10 picked champions from Game 1 must be permanently locked
    g2 = complete_game_and_advance(completed_draft, winner_side="BLUE", swap_sides_next_game=True)
    assert g2.current_game_number == 2
    assert g2.blue_team == "Team Liquid"
    assert g2.red_team == "Cloud9 Kia"
    assert g2.red_series_wins == 1
    assert g2.blue_series_wins == 0
    lockouts = g2.fearless_lockout_records()
    assert len(lockouts) == 10

    # Attempting to ban or pick ANY Game 1 picked champion must fail in Hard Fearless
    locked_champ = lockouts[0].champion
    with pytest.raises(DraftRuleViolationError, match="Fearless Draft lockout"):
        apply_draft_action(g2, locked_champ)

    # Champions that were only BANNED (not picked) in Game 1 MUST remain legal in Game 2!
    g1_blue_ban = first_20[0]
    assert g1_blue_ban not in {r.champion for r in lockouts}
    g2_after = apply_draft_action(g2, g1_blue_ban)
    assert g2_after.current_actions[0].champion == g1_blue_ban


def test_soft_fearless_locks_only_same_team_picks() -> None:
    state = FearlessSeriesState(
        session_id="s-soft-1",
        blue_team="Cloud9 Kia",
        red_team="Team Liquid",
        format_bo=3,
        mode="SOFT_FEARLESS",
    )
    first_20 = [c.name for c in CHAMPION_CATALOG[:20]]
    g1 = _draft_full_game(state, first_20)
    blue_g1_pick = g1.current_picks("BLUE")[0]
    red_g1_pick = g1.current_picks("RED")[0]

    g2 = complete_game_and_advance(g1, winner_side="BLUE", swap_sides_next_game=False)
    # In Soft Fearless, bans are still legal; advance 6 bans using fresh champions
    g2_picks = g2
    for champ in [c.name for c in CHAMPION_CATALOG[20:26]]:
        g2_picks = apply_draft_action(g2_picks, champ)

    # Turn 7 is BLUE PICK: Cloud9 Kia CANNOT re-pick its own Game 1 pick
    with pytest.raises(DraftRuleViolationError, match="Fearless Draft lockout"):
        apply_draft_action(g2_picks, blue_g1_pick)

    # Cloud9 Kia CAN pick Team Liquid's Game 1 pick in Soft Fearless
    g2_after_b1 = apply_draft_action(g2_picks, red_g1_pick)
    assert g2_after_b1.current_picks("BLUE") == (red_g1_pick,)


def test_undo_incomplete_complete_and_what_if_non_mutating() -> None:
    state = FearlessSeriesState(session_id="s-edge", blue_team="Cloud9 Kia", red_team="FlyQuest")
    with pytest.raises(DraftRuleViolationError, match="No actions to undo"):
        undo_last_action(state)
    with pytest.raises(DraftRuleViolationError, match="Unknown champion"):
        apply_draft_action(state, "NotARealChampion")
    with pytest.raises(DraftRuleViolationError, match="only 0/20"):
        complete_game_and_advance(state, winner_side="BLUE")

    s1 = apply_draft_action(state, "Rumble")
    with pytest.raises(DraftRuleViolationError, match="already picked or banned"):
        apply_draft_action(s1, "rumble")

    # What-if simulation must not mutate s1
    sim = simulate_what_if(s1, ("Ahri", "Skarner"))
    assert len(sim["applied_steps"]) == 2
    assert len(s1.current_actions) == 1
    assert sim["blue_pool_delta"]["MID"] <= 0

    reverted = undo_last_action(s1)
    assert len(reverted.current_actions) == 0


def test_randomized_bo5_hard_fearless_invariants() -> None:
    """Property-style randomized multi-game verification of Hard Fearless monotonicity."""
    rng = random.Random(20261224)  # noqa: S311
    all_names = [c.name for c in CHAMPION_CATALOG]

    for trial in range(10):
        state = FearlessSeriesState(
            session_id=f"prop-{trial}",
            blue_team="Cloud9 Kia",
            red_team="G2 Esports",
            format_bo=5,
            mode="HARD_FEARLESS",
        )
        seen_picks_across_series: set[str] = set()

        while not state.is_series_over:
            for expected_order, _phase, expected_side, expected_type in TOURNAMENT_DRAFT_SLOTS:
                slot = state.next_slot
                assert slot is not None
                assert slot[0] == expected_order
                assert slot[2] == expected_side
                assert slot[3] == expected_type
                blocked = state.unavailable_for_slot(expected_side, expected_type)
                legal = [n for n in all_names if n not in blocked]
                assert legal, "Catalog must sustain full Bo5 Hard Fearless drafts"
                choice = rng.choice(legal)
                state = apply_draft_action(state, choice)

            game_picks = set(state.current_picks("BLUE")) | set(state.current_picks("RED"))
            assert len(game_picks) == 10
            assert seen_picks_across_series.isdisjoint(game_picks)
            seen_picks_across_series |= game_picks

            winner = rng.choice(("BLUE", "RED"))
            state = complete_game_and_advance(state, winner_side=winner)

        assert len(state.fearless_lockout_records()) == len(seen_picks_across_series)
        assert state.blue_series_wins == 3 or state.red_series_wins == 3
