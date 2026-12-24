"""SkyDraft AI v2.0 — Pure Python stdlib core for Fearless Draft & GRID Macro Scouting."""

from core.champion_catalog import CHAMPION_CATALOG, canonical_champion_name, resolve_champion
from core.fearless_engine import (
    TOURNAMENT_DRAFT_SLOTS,
    DraftRuleViolationError,
    FearlessSeriesState,
    apply_draft_action,
    complete_game_and_advance,
    simulate_what_if,
    undo_last_action,
)
from core.grid_client import (
    GridApiError,
    GridClientConfig,
    GridGraphQLClient,
    dataset_window_summary,
    find_game_record,
    load_series_bundle,
    load_series_with_fallback,
)
from core.multi_agent_scout import (
    build_anti_strat_briefing_markdown,
    build_team_macro_profile,
    compute_remaining_draft_equity,
    compute_side_selection_advice,
    exact_bipartite_role_assignment,
    list_known_teams,
    run_scouting_council,
    wilson_lower_bound,
)
from core.storage import WarRoomStore

__all__ = [
    "CHAMPION_CATALOG",
    "TOURNAMENT_DRAFT_SLOTS",
    "DraftRuleViolationError",
    "FearlessSeriesState",
    "GridApiError",
    "GridClientConfig",
    "GridGraphQLClient",
    "WarRoomStore",
    "apply_draft_action",
    "build_anti_strat_briefing_markdown",
    "build_team_macro_profile",
    "canonical_champion_name",
    "complete_game_and_advance",
    "compute_remaining_draft_equity",
    "compute_side_selection_advice",
    "dataset_window_summary",
    "exact_bipartite_role_assignment",
    "find_game_record",
    "list_known_teams",
    "load_series_bundle",
    "load_series_with_fallback",
    "resolve_champion",
    "run_scouting_council",
    "simulate_what_if",
    "undo_last_action",
    "wilson_lower_bound",
]
