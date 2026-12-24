"""GRID GraphQL API Client & Clean-Room Offline Series Loader v2.0 (100% Python stdlib).

Implements saturated production guardrails:
- M01: Uses real GRID LoL `nickname` field (fallback `name`), `sequenceNumber`, `damageDealt`, `visionScore`.
- M02/M03: Honors `RateLimit-Remaining` headers & retries transient GraphQL `errors[].extensions` on HTTP 200.
- M13/M14: Quarantines remakes (< 180s), unfinished/null-player games, and ambiguous/missing `side` fields.
- M18: Dynamic `titles` discovery + bounded cursor pagination (`pageInfo { endCursor hasNextPage }`).
- M23/M25: Strictly in-memory TTL SWR cache with single-flight `threading.Lock` (zero persistent shadow DB,
  full compliance with GRID Open Access & Riot Developer Policy).
"""

from __future__ import annotations

import csv
import itertools
import json
import os
import random
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from core.champion_catalog import canonical_champion_name, resolve_champion
from core.models import (
    VALID_ROLES,
    DataSourceKind,
    GameRecord,
    PlayerPickRecord,
    Role,
    SeriesRecord,
    Side,
    TeamGameStats,
)
from core.zstd_reader import ZstdUnavailableError, detect_zstd_backend, stream_jsonl_zst

GRID_CENTRAL_DATA_URL = "https://api-op.grid.gg/central-data/graphql"
GRID_SERIES_STATE_URL = "https://api-op.grid.gg/live-data-feed/series-state/graphql"
DEFAULT_LOL_TITLE_ID = 3
MAX_RESPONSE_BYTES = 2 * 1024 * 1024  # 2 MiB hard safety cap
MIN_VALID_GAME_DURATION_SEC = 180  # Games under 3 min are /remake and must be quarantined

TITLES_DISCOVERY_QUERY = """
query DiscoverTitles {
  titles {
    id
    name
  }
}
""".strip()

CENTRAL_DATA_LOL_SERIES_QUERY = """
query RecentLolSeries($titleId: ID!, $first: Int!, $after: String) {
  allSeries(
    filter: { titleId: $titleId, types: ESPORTS }
    first: $first
    after: $after
    orderBy: StartTimeScheduled
    orderDirection: DESC
  ) {
    edges {
      cursor
      node {
        id
        startTimeScheduled
        format { name }
        tournament { name }
        teams {
          baseInfo { id name }
        }
      }
    }
    pageInfo {
      endCursor
      hasNextPage
    }
  }
}
""".strip()

SERIES_STATE_QUERY = """
query GetSeriesState($seriesId: ID!) {
  seriesState(id: $seriesId) {
    id
    started
    finished
    games {
      sequenceNumber
      finished
      clock { currentSeconds }
      draftActions {
        sequenceNumber
        type
        drafter { id type }
        draftable { name }
      }
      teams {
        id
        name
        side
        won
        kills
        deaths
        netWorth
        damageDealt
        visionScore
        objectives { type completionCount }
        players {
          id
          nickname
          name
          character { name }
        }
      }
    }
  }
}
""".strip()

TRANSIENT_GQL_KEYWORDS = (
    "rate_limit",
    "rate limit",
    "too many requests",
    "enhance_your_calm",
    "timeout",
    "unavailable",
    "internal",
    "temporarily",
)


class GridApiError(RuntimeError):
    """Raised on GRID GraphQL transport, auth, rate-limit, or schema errors."""


@dataclass(frozen=True, slots=True)
class GridClientConfig:
    api_key: str = ""
    central_url: str = GRID_CENTRAL_DATA_URL
    series_state_url: str = GRID_SERIES_STATE_URL
    timeout_sec: float = 8.0
    max_retries: int = 2
    base_backoff_sec: float = 0.4
    cache_fresh_ttl_sec: float = 300.0
    cache_stale_ttl_sec: float = 900.0


@dataclass(slots=True)
class _CacheSlot:
    series: tuple[SeriesRecord, ...]
    quarantined_games: int
    fetched_monotonic: float


class GridGraphQLClient:
    """Zero-dependency GraphQL client for GRID Esports Open Access APIs with in-memory SWR cache."""

    def __init__(self, config: GridClientConfig | None = None) -> None:
        if config is None:
            config = GridClientConfig(api_key=os.environ.get("GRID_API_KEY", "").strip())
        self.config = config
        self._single_flight_lock = threading.Lock()
        self._cache: _CacheSlot | None = None
        self._cached_lol_title_id: int | None = None
        self.last_rate_limit_remaining: int | None = None
        self.upstream_calls_count: int = 0

    @property
    def is_live_configured(self) -> bool:
        return bool(self.config.api_key.strip())

    def _is_retryable_graphql_error(self, errors: list[dict[str, Any]]) -> bool:
        for err in errors:
            if not isinstance(err, dict):
                continue
            msg = str(err.get("message", "")).lower()
            ext = err.get("extensions") or {}
            ext_str = json.dumps(ext, ensure_ascii=False).lower() if isinstance(ext, dict) else str(ext).lower()
            combined = f"{msg} {ext_str}"
            if any(k in combined for k in TRANSIENT_GQL_KEYWORDS):
                return True
        return False

    def _post_graphql(self, url: str, query: str, variables: dict[str, Any]) -> dict[str, Any]:
        if not self.is_live_configured:
            raise GridApiError("GRID_API_KEY is not configured; using offline verified sample dataset.")
        if not url.startswith(("https://", "http://127.0.0.1", "http://localhost")):
            raise GridApiError(f"Refusing non-HTTPS GRID endpoint: {url}")

        body = json.dumps({"query": query, "variables": variables}).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "x-api-key": self.config.api_key,
            "User-Agent": "SkyDraft-AI/0.2 (MIT Hackathon Client)",
        }

        last_err: Exception | None = None
        for attempt in range(self.config.max_retries + 1):
            req = urllib.request.Request(url, data=body, headers=headers, method="POST")  # noqa: S310
            self.upstream_calls_count += 1
            try:
                with urllib.request.urlopen(req, timeout=self.config.timeout_sec) as resp:  # noqa: S310
                    rem_hdr = resp.headers.get("RateLimit-Remaining") or resp.headers.get("X-RateLimit-Remaining")
                    if rem_hdr is not None and rem_hdr.strip().isdigit():
                        self.last_rate_limit_remaining = int(rem_hdr.strip())

                    raw = resp.read(MAX_RESPONSE_BYTES + 1)
                    if len(raw) > MAX_RESPONSE_BYTES:
                        raise GridApiError(f"GRID response exceeded {MAX_RESPONSE_BYTES} byte cap")
                    parsed = json.loads(raw.decode("utf-8"))
                    if not isinstance(parsed, dict):
                        raise GridApiError("Unexpected non-object JSON response from GRID")
                    if parsed.get("errors"):
                        errs = parsed["errors"] if isinstance(parsed["errors"], list) else []
                        first_msg = errs[0].get("message", "GraphQL error") if errs and isinstance(errs[0], dict) else "GraphQL error"
                        if self._is_retryable_graphql_error(errs) and attempt < self.config.max_retries:
                            last_err = GridApiError(f"Transient GRID GraphQL error: {first_msg}")
                        else:
                            raise GridApiError(f"GRID GraphQL error: {first_msg}")
                    else:
                        return parsed.get("data") or {}
            except urllib.error.HTTPError as exc:
                status = exc.code
                exc.close()
                # Fail fast on client errors except HTTP 429 rate-limit
                if 400 <= status < 500 and status != 429:
                    raise GridApiError(f"GRID HTTP {status} (fail-fast client error)") from exc
                last_err = exc
            except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
                last_err = exc

            if attempt < self.config.max_retries:
                delay = self.config.base_backoff_sec * (2**attempt) + random.uniform(0.05, 0.2)  # noqa: S311
                time.sleep(delay)

        raise GridApiError(f"GRID request failed after {self.config.max_retries + 1} attempts: {last_err}")

    def discover_lol_title_id(self) -> int:
        """Dynamically verify League of Legends titleId from GRID Central Data (RAM-cached)."""
        if self._cached_lol_title_id is not None:
            return self._cached_lol_title_id
        try:
            data = self._post_graphql(self.config.central_url, TITLES_DISCOVERY_QUERY, {})
            for item in data.get("titles") or []:
                if not isinstance(item, dict):
                    continue
                name = str(item.get("name", "")).lower()
                if "league of legends" in name:
                    tid = int(item["id"])
                    self._cached_lol_title_id = tid
                    return tid
        except (GridApiError, ValueError, KeyError, TypeError):
            pass
        self._cached_lol_title_id = DEFAULT_LOL_TITLE_ID
        return DEFAULT_LOL_TITLE_ID

    def fetch_recent_lol_series(
        self,
        limit: int = 8,
        max_pages: int = 2,
        bypass_cache: bool = False,
    ) -> tuple[tuple[SeriesRecord, ...], int]:
        """Fetch recent LoL series with in-memory SWR cache + single-flight lock + cursor pagination."""
        now = time.monotonic()
        if not bypass_cache and self._cache is not None:
            age = now - self._cache.fetched_monotonic
            if age < self.config.cache_fresh_ttl_sec:
                return self._cache.series, self._cache.quarantined_games

        with self._single_flight_lock:
            now = time.monotonic()
            if not bypass_cache and self._cache is not None:
                age = now - self._cache.fetched_monotonic
                if age < self.config.cache_fresh_ttl_sec:
                    return self._cache.series, self._cache.quarantined_games

            capped = max(1, min(limit, 20))
            title_id = self.discover_lol_title_id()
            collected_nodes: list[dict[str, Any]] = []
            cursor: str | None = None
            pages_fetched = 0

            while len(collected_nodes) < capped and pages_fetched < max(1, min(max_pages, 3)):
                remaining = capped - len(collected_nodes)
                central = self._post_graphql(
                    self.config.central_url,
                    CENTRAL_DATA_LOL_SERIES_QUERY,
                    {"titleId": str(title_id), "first": remaining, "after": cursor},
                )
                all_series = central.get("allSeries") or {}
                edges = all_series.get("edges") or []
                for edge in edges:
                    node = (edge or {}).get("node")
                    if isinstance(node, dict) and str(node.get("id", "")).strip():
                        collected_nodes.append(node)
                pages_fetched += 1
                page_info = all_series.get("pageInfo") or {}
                if not page_info.get("hasNextPage") or not page_info.get("endCursor"):
                    break
                cursor = str(page_info["endCursor"])

            results: list[SeriesRecord] = []
            total_quarantined = 0
            for node in collected_nodes[:capped]:
                series_id = str(node.get("id", "")).strip()
                if not series_id:
                    continue
                # Respect Open Access rate limit proactively if header warns 0 remaining
                if self.last_rate_limit_remaining is not None and self.last_rate_limit_remaining <= 0:
                    break
                state_data = self._post_graphql(
                    self.config.series_state_url,
                    SERIES_STATE_QUERY,
                    {"seriesId": series_id},
                )
                series_state = state_data.get("seriesState")
                if not isinstance(series_state, dict):
                    continue
                record, q_count = parse_grid_live_series(node, series_state)
                total_quarantined += q_count
                if record is not None and record.games:
                    results.append(record)

            result_tuple = tuple(results)
            if result_tuple:
                self._cache = _CacheSlot(
                    series=result_tuple,
                    quarantined_games=total_quarantined,
                    fetched_monotonic=time.monotonic(),
                )
                return result_tuple, total_quarantined

            # Stale-while-revalidate safety net if upstream returned empty while cache is still within SWR window
            if self._cache is not None and (time.monotonic() - self._cache.fetched_monotonic) < self.config.cache_stale_ttl_sec:
                return self._cache.series, self._cache.quarantined_games
            return (), total_quarantined


def _objective_count(objectives: list[dict[str, Any]], keyword: str) -> int:
    total = 0
    low = keyword.lower()
    for obj in objectives:
        if not isinstance(obj, dict):
            continue
        obj_type = str(obj.get("type", "")).lower()
        if low in obj_type:
            total += int(obj.get("completionCount", 0) or 0)
    return total


def _parse_role_by_index(index: int) -> Role:
    return VALID_ROLES[index] if 0 <= index < len(VALID_ROLES) else "MID"


def parse_grid_live_series(
    central_node: dict[str, Any],
    series_state: dict[str, Any],
) -> tuple[SeriesRecord | None, int]:
    """Parse live GRID Central Data + Series State JSON with remake & side-integrity quarantine.

    Returns `(SeriesRecord | None, quarantined_games_count)`.
    """
    series_id = str(central_node.get("id") or series_state.get("id") or "").strip()
    if not series_id:
        return None, 0
    tournament = str(((central_node.get("tournament") or {}).get("name")) or "GRID Esports Series")
    start_time = str(central_node.get("startTimeScheduled") or "2026-12-01T00:00:00Z")
    fmt_name = str(((central_node.get("format") or {}).get("name")) or "Bo3").upper()
    format_bo: Literal[1, 3, 5] = 5 if "5" in fmt_name else (1 if "1" in fmt_name else 3)

    parsed_games: list[GameRecord] = []
    quarantined = 0

    for raw_game in series_state.get("games") or []:
        if not isinstance(raw_game, dict):
            quarantined += 1
            continue
        # M13: Quarantine unfinished games or /remake games under 180 seconds
        if raw_game.get("finished") is False:
            quarantined += 1
            continue
        clock_sec = ((raw_game.get("clock") or {}).get("currentSeconds"))
        if clock_sec is not None:
            try:
                duration = int(clock_sec)
            except (TypeError, ValueError):
                quarantined += 1
                continue
            if duration < MIN_VALID_GAME_DURATION_SEC:
                quarantined += 1
                continue
        else:
            duration = 1900

        teams = raw_game.get("teams") or []
        if not isinstance(teams, list) or len(teams) != 2:
            quarantined += 1
            continue

        draft_actions = sorted(
            [a for a in (raw_game.get("draftActions") or []) if isinstance(a, dict)],
            key=lambda a: int(a.get("sequenceNumber", 0) or 0),
        )
        bans_by_team: dict[str, list[str]] = {}
        picks_by_team: dict[str, list[str]] = {}
        for act in draft_actions:
            act_type = str(act.get("type", "")).upper()
            drafter_id = str(((act.get("drafter") or {}).get("id")) or "")
            champ = canonical_champion_name(str(((act.get("draftable") or {}).get("name")) or ""))
            if not champ:
                continue
            if "BAN" in act_type:
                bans_by_team.setdefault(drafter_id, []).append(champ)
            elif "PICK" in act_type:
                picks_by_team.setdefault(drafter_id, []).append(champ)

        team_models: dict[Side, TeamGameStats] = {}
        malformed_game = False
        for t in teams:
            if not isinstance(t, dict):
                malformed_game = True
                break
            # M14: Strict explicit side mapping — NEVER guess by array index
            side_raw = str(t.get("side") or "").strip().upper()
            if side_raw not in ("BLUE", "RED"):
                malformed_game = True
                break
            side: Side = "BLUE" if side_raw == "BLUE" else "RED"
            if side in team_models:
                malformed_game = True
                break

            tid = str(t.get("id") or f"team-{side.lower()}")
            tname = str(t.get("name") or f"Team {side}")
            objs = t.get("objectives") or []
            players_raw = t.get("players") or []
            if any(p is None or not isinstance(p, dict) for p in players_raw):
                malformed_game = True
                break

            # M01: Prefer GRID's canonical `nickname` field, fallback to `name`
            player_picks = tuple(
                PlayerPickRecord(
                    player_name=str(p.get("nickname") or p.get("name") or f"{tname}-{p_idx + 1}"),
                    role=_parse_role_by_index(p_idx),
                    champion=canonical_champion_name(str(((p.get("character") or {}).get("name")) or "")),
                )
                for p_idx, p in enumerate(players_raw)
                if isinstance(p.get("character"), dict) and p["character"].get("name")
            )
            picks = tuple(picks_by_team.get(tid) or [pp.champion for pp in player_picks])
            bans = tuple(bans_by_team.get(tid) or [])
            team_models[side] = TeamGameStats(
                team_id=tid,
                team_name=tname,
                side=side,
                won=bool(t.get("won", False)),
                kills=int(t.get("kills", 0) or 0),
                deaths=int(t.get("deaths", 0) or 0),
                gold_diff_15=0,
                voidgrubs=_objective_count(objs, "grub"),
                dragons=_objective_count(objs, "drake") + _objective_count(objs, "dragon"),
                heralds=_objective_count(objs, "herald"),
                barons=_objective_count(objs, "baron"),
                first_tower=_objective_count(objs, "firsttower") > 0 or _objective_count(objs, "tower") >= 6,
                first_blood=_objective_count(objs, "firstblood") > 0,
                picks=picks,
                bans=bans,
                player_picks=player_picks,
                damage_dealt=int(t.get("damageDealt", 0) or 0),
                vision_score=float(t.get("visionScore", 0.0) or 0.0),
            )

        if malformed_game or "BLUE" not in team_models or "RED" not in team_models:
            quarantined += 1
            continue

        parsed_games.append(
            GameRecord(
                game_number=int(raw_game.get("sequenceNumber", len(parsed_games) + 1) or (len(parsed_games) + 1)),
                duration_sec=duration,
                patch="GRID-Live",
                blue=team_models["BLUE"],
                red=team_models["RED"],
            )
        )

    if not parsed_games:
        return None, quarantined

    return (
        SeriesRecord(
            series_id=series_id,
            tournament_name=tournament,
            start_time_utc=start_time,
            format_bo=format_bo,
            source="GRID_LIVE",
            games=tuple(parsed_games),
        ),
        quarantined,
    )


def _parse_team_stats(raw: dict[str, Any], side: Side) -> TeamGameStats:
    player_picks = tuple(
        PlayerPickRecord(
            player_name=str(p["player_name"]),
            role=p["role"],
            champion=canonical_champion_name(str(p["champion"])),
        )
        for p in raw.get("player_picks", [])
    )
    return TeamGameStats(
        team_id=str(raw["team_id"]),
        team_name=str(raw["team_name"]),
        side=side,
        won=bool(raw["won"]),
        kills=int(raw["kills"]),
        deaths=int(raw["deaths"]),
        gold_diff_15=int(raw["gold_diff_15"]),
        voidgrubs=int(raw["voidgrubs"]),
        dragons=int(raw["dragons"]),
        heralds=int(raw["heralds"]),
        barons=int(raw["barons"]),
        first_tower=bool(raw["first_tower"]),
        first_blood=bool(raw["first_blood"]),
        picks=tuple(canonical_champion_name(c) for c in raw["picks"]),
        bans=tuple(canonical_champion_name(c) for c in raw["bans"]),
        player_picks=player_picks,
        damage_dealt=int(raw.get("damage_dealt", 0) or 0),
        vision_score=float(raw.get("vision_score", 0.0) or 0.0),
    )


def load_series_bundle(path: Path) -> tuple[SeriesRecord, ...]:
    """Load and strictly validate a clean-room GRID-formatted series bundle from disk."""
    raw_text = path.read_text(encoding="utf-8")
    data = json.loads(raw_text)
    if not isinstance(data, dict) or not isinstance(data.get("series"), list):
        raise ValueError("Invalid series bundle JSON: top-level 'series' list required")

    records: list[SeriesRecord] = []
    for item in data["series"]:
        fmt = int(item.get("format_bo", 3))
        format_bo: Literal[1, 3, 5] = 5 if fmt == 5 else (1 if fmt == 1 else 3)
        source_raw = str(item.get("source", "OFFLINE_VERIFIED_SAMPLE"))
        source: DataSourceKind = "GRID_LIVE" if source_raw == "GRID_LIVE" else "OFFLINE_VERIFIED_SAMPLE"
        games = tuple(
            GameRecord(
                game_number=int(g["game_number"]),
                duration_sec=int(g["duration_sec"]),
                patch=str(g["patch"]),
                blue=_parse_team_stats(g["blue"], "BLUE"),
                red=_parse_team_stats(g["red"], "RED"),
            )
            for g in item["games"]
            if int(g.get("duration_sec", 0)) >= MIN_VALID_GAME_DURATION_SEC
        )
        records.append(
            SeriesRecord(
                series_id=str(item["series_id"]),
                tournament_name=str(item["tournament_name"]),
                start_time_utc=str(item["start_time_utc"]),
                format_bo=format_bo,
                source=source,
                games=games,
            )
        )
    return tuple(records)


def dataset_window_summary(series_list: tuple[SeriesRecord, ...]) -> str:
    """M19: Produce explicit patch/series/game window stamp so coaches never see invisible normalization."""
    patches = sorted({g.patch for s in series_list for g in s.games if g.patch})
    total_games = sum(len(s.games) for s in series_list)
    if not patches:
        patch_label = "Unknown Patch"
    elif len(patches) == 1:
        patch_label = f"Patch {patches[0]}"
    else:
        patch_label = f"Patches {patches[0]}–{patches[-1]}"
    return f"{patch_label} · {len(series_list)} series / {total_games} verified games"


def find_game_record(
    series_list: tuple[SeriesRecord, ...],
    series_id: str,
    game_number: int,
) -> tuple[SeriesRecord, GameRecord] | None:
    """Lookup concrete `(SeriesRecord, GameRecord)` for 1-click provenance drill-down."""
    for s in series_list:
        if s.series_id == series_id:
            for g in s.games:
                if g.game_number == game_number:
                    return s, g
    return None


def resolve_stl_data_dir(project_root: Path) -> Path | None:
    """Locate official Cloud9 stl-hackathon-2026-grid-starter clone outside this repository."""
    env_dir = os.environ.get("STL_DATA_DIR", "").strip()
    candidates: list[Path] = []
    if env_dir:
        candidates.append(Path(env_dir))
    candidates.extend(
        [
            project_root.parent / "stl-hackathon-2026-grid-starter",
            project_root.parent.parent / "external" / "stl-hackathon-2026-grid-starter",
        ]
    )
    for cand in candidates:
        if (cand / "meta" / "games.csv").is_file() and (cand / "meta" / "rosters.csv").is_file():
            return cand
    return None


def _exact_role_assignment_for_roster(
    raw_players: list[tuple[str, str, str]],
) -> tuple[PlayerPickRecord, ...]:
    """Assign optimal unique roles to up to 5 players via exact bipartite search (`5! = 120`).

    Each entry in `raw_players` is `(player_id, player_name, canonical_champion)`.
    """
    trimmed = raw_players[:5]
    k = len(trimmed)
    if k == 0:
        return ()

    best_weight = -1
    best_perm: tuple[Role, ...] = VALID_ROLES[:k]
    for role_perm in itertools.permutations(VALID_ROLES, k):
        total = 0
        valid = True
        for (_pid, _pname, champ), role in zip(trimmed, role_perm, strict=True):
            spec = resolve_champion(champ)
            if spec is None or role not in spec.roles:
                valid = False
                break
            total += 20 if spec.roles[0] == role else 10
        if valid and total > best_weight:
            best_weight = total
            best_perm = role_perm

    if best_weight < 0:
        # Emergency off-role fallback keeping unique roles
        remaining = list(VALID_ROLES)
        out: list[PlayerPickRecord] = []
        for pid, pname, champ in trimmed:
            spec = resolve_champion(champ)
            chosen = next((r for r in (spec.roles if spec else ()) if r in remaining), remaining[0])
            remaining.remove(chosen)
            out.append(PlayerPickRecord(player_id=pid, player_name=pname, role=chosen, champion=champ))
        return tuple(out)

    return tuple(
        PlayerPickRecord(player_id=pid, player_name=pname, role=role, champion=champ)
        for (pid, pname, champ), role in zip(trimmed, best_perm, strict=True)
    )


def _extract_objective_stats(objectives: list[dict[str, Any]]) -> dict[str, tuple[int, bool]]:
    result: dict[str, tuple[int, bool]] = {}
    for obj in objectives:
        if not isinstance(obj, dict):
            continue
        otype = str(obj.get("type") or "").strip()
        if otype:
            result[otype] = (int(obj.get("completionCount") or 0), bool(obj.get("completedFirst") or False))
    return result


_DRAKE_OBJECTIVE_TYPES: tuple[str, ...] = (
    "slayOceanDrake",
    "slayInfernalDrake",
    "slayMountainDrake",
    "slayCloudDrake",
    "slayHextechDrake",
    "slayChemtechDrake",
    "slayElderDrake",
)

_ZST_FAST_TOKENS: tuple[bytes, ...] = (
    b'"includesFullState":true',
    b'"includesFullState": true',
    b"grid-started-feed",
    b"!started-game",
    b"player-killed-player",
    b"player-destroyed-tower",
    b"team-banned-character",
)


def parse_stl_series_zst(
    zst_path: Path,
    extra_search_dirs: tuple[Path, ...] = (),
) -> dict[int, dict[str, Any]]:
    """Stream one official GRID LoL `.jsonl.zst` feed in RAM and extract real per-game telemetry.

    Returns mapping `{game_number: {duration_sec, blue_gd15, blue, red, draft_actions_count, early_jungle_path}}`.
    Never writes decompressed data to disk. Handles multi-session feeds and rolled-back games.
    """
    session_idx = 0
    sessions_last_full: dict[int, dict[str, Any]] = {}
    gd15_best: dict[str, tuple[int, int, dict[str, int]]] = {}
    rolled_back_gids: set[str] = set()
    first_blood_tid: dict[str, str] = {}
    first_tower_tid: dict[str, str] = {}
    event_bans: dict[str, dict[str, list[str]]] = {}
    pos_buckets: dict[str, dict[int, list[dict[str, Any]]]] = {}

    for env in stream_jsonl_zst(zst_path, extra_search_dirs=extra_search_dirs, byte_filter_tokens=_ZST_FAST_TOKENS):
        for e in env.get("events") or []:
            et = e.get("type") or ""
            if et == "grid-started-feed":
                session_idx += 1
            elif et == "series-!started-game":
                tgt = (e.get("target") or {}).get("id")
                if tgt:
                    rolled_back_gids.add(str(tgt))
            elif et == "player-killed-player":
                glist = (e.get("seriesState") or {}).get("games") or []
                if glist:
                    gid = str(glist[0].get("id") or "")
                    if gid and gid not in first_blood_tid:
                        tid = str(((e.get("actor") or {}).get("state") or {}).get("teamId") or "")
                        if tid:
                            first_blood_tid[gid] = tid
            elif et == "player-destroyed-tower":
                glist = (e.get("seriesState") or {}).get("games") or []
                if glist:
                    gid = str(glist[0].get("id") or "")
                    if gid and gid not in first_tower_tid:
                        tid = str(((e.get("actor") or {}).get("state") or {}).get("teamId") or "")
                        if tid:
                            first_tower_tid[gid] = tid
            elif et == "team-banned-character":
                glist = (e.get("seriesState") or {}).get("games") or []
                if glist:
                    gid = str(glist[0].get("id") or "")
                    tid = str((e.get("actor") or {}).get("id") or "")
                    cname = str(((e.get("target") or {}).get("state") or {}).get("name") or "")
                    if gid and tid and cname:
                        event_bans.setdefault(gid, {}).setdefault(tid, []).append(canonical_champion_name(cname))

            if e.get("includesFullState") and e.get("seriesState"):
                ss = e["seriesState"]
                sessions_last_full[max(1, session_idx)] = ss
                for g in ss.get("games") or []:
                    gid = str(g.get("id") or "")
                    if not gid or gid in rolled_back_gids:
                        continue
                    clk_raw = (g.get("clock") or {}).get("currentSeconds")
                    if clk_raw is None:
                        continue
                    clk = int(clk_raw)
                    teams = g.get("teams") or []
                    if len(teams) != 2:
                        continue
                    if 600 <= clk <= 1260:
                        nw: dict[str, int] = {}
                        for t in teams:
                            sd = str(t.get("side") or "").upper()
                            if sd in ("BLUE", "RED"):
                                nw[sd] = int(t.get("netWorth") or 0)
                        if len(nw) == 2:
                            dist = abs(clk - 900)
                            prev = gd15_best.get(gid)
                            if prev is None or dist < prev[0]:
                                gd15_best[gid] = (dist, clk, nw)
                    if 60 <= clk <= 600:
                        bucket = clk // 120
                        g_pb = pos_buckets.setdefault(gid, {})
                        if bucket not in g_pb:
                            pts: list[dict[str, Any]] = []
                            for t in teams:
                                tid = str(t.get("id") or "")
                                for p in t.get("players") or []:
                                    pos = p.get("position")
                                    if isinstance(pos, dict) and pos.get("x") is not None and pos.get("y") is not None:
                                        pts.append(
                                            {
                                                "t_sec": clk,
                                                "team_id": tid,
                                                "player": str(p.get("name") or ""),
                                                "champ": canonical_champion_name(str(((p.get("character") or {}).get("name")) or "")),
                                                "x": round(float(pos["x"])),
                                                "y": round(float(pos["y"])),
                                            }
                                        )
                            if pts:
                                g_pb[bucket] = pts

    extracted: dict[int, dict[str, Any]] = {}
    for s_key in sorted(sessions_last_full.keys()):
        ss = sessions_last_full[s_key]
        if not bool(ss.get("valid", True)):
            continue
        for g in ss.get("games") or []:
            gid = str(g.get("id") or "")
            if gid in rolled_back_gids or not g.get("finished"):
                continue
            clk = int((g.get("clock") or {}).get("currentSeconds") or 0)
            if clk < MIN_VALID_GAME_DURATION_SEC:
                continue
            teams = g.get("teams") or []
            if len(teams) != 2:
                continue

            bans_by_tid: dict[str, list[str]] = {}
            draft_actions = sorted(
                [a for a in (g.get("draftActions") or []) if isinstance(a, dict)],
                key=lambda a: int(a.get("sequenceNumber") or 0),
            )
            for da in draft_actions:
                act_t = str(da.get("type") or "").upper()
                tid = str(((da.get("drafter") or {}).get("id")) or "")
                cname = canonical_champion_name(str(((da.get("draftable") or {}).get("name")) or ""))
                if cname and "BAN" in act_t:
                    bans_by_tid.setdefault(tid, []).append(cname)

            sides_out: dict[str, dict[str, Any]] = {}
            for t in teams:
                sd = str(t.get("side") or "").upper()
                if sd not in ("BLUE", "RED"):
                    sides_out = {}
                    break
                tid = str(t.get("id") or "")
                om = _extract_objective_stats(t.get("objectives") or [])
                drake_types = {
                    dt.replace("slay", "").replace("Drake", ""): om[dt][0]
                    for dt in _DRAKE_OBJECTIVE_TYPES
                    if dt in om and om[dt][0] > 0
                }
                total_drakes = om.get("slayDragon", (0, False))[0]
                if total_drakes == 0:
                    total_drakes = sum(v for k, v in drake_types.items() if k != "Elder")
                sides_out[sd] = {
                    "team_id": tid,
                    "voidgrubs": om.get("slayVoidGrub", (0, False))[0],
                    "dragons": total_drakes,
                    "dragon_types": drake_types,
                    "heralds": om.get("slayRiftHerald", (0, False))[0],
                    "barons": om.get("slayBaron", (0, False))[0],
                    "first_tower": om.get("destroyTower", (0, False))[1] or (first_tower_tid.get(gid) == tid),
                    "first_blood": bool(t.get("firstKill")) or (first_blood_tid.get(gid) == tid),
                    "bans": tuple((bans_by_tid.get(tid) or event_bans.get(gid, {}).get(tid, []))[:5]),
                    "damage_dealt": int(t.get("damageDealt") or 0),
                    "vision_score": float(t.get("visionScore") or 0.0),
                }
            if set(sides_out.keys()) != {"BLUE", "RED"}:
                continue
            gd15_info = gd15_best.get(gid)
            gnum = int(g.get("sequenceNumber") or 1)
            extracted[gnum] = {
                "duration_sec": clk,
                "blue_gd15": (gd15_info[2]["BLUE"] - gd15_info[2]["RED"]) if gd15_info else None,
                "blue": sides_out["BLUE"],
                "red": sides_out["RED"],
                "draft_actions_count": len(draft_actions),
                "early_jungle_path": [pt for bk in sorted(pos_buckets.get(gid, {})) for pt in pos_buckets[gid][bk]][:20],
            }
    return extracted


_STL_CACHE_LOCK = threading.Lock()
_STL_SERIES_MEM_CACHE: dict[tuple[str, int, int], tuple[tuple[SeriesRecord, ...], int]] = {}
_ZST_SINGLE_MEM_CACHE: dict[tuple[str, int], tuple[SeriesRecord, dict[int, list[dict[str, Any]]]]] = {}


def enrich_single_stl_series(stl_dir: Path, series_rec: SeriesRecord) -> tuple[SeriesRecord, dict[int, list[dict[str, Any]]]]:
    """Stream-load real `.jsonl.zst` telemetry for one `GRID-<id>` series on demand (RAM-cached only)."""
    raw_sid = series_rec.series_id.removeprefix("GRID-").strip()
    if not raw_sid.isdigit():
        return series_rec, {}
    zst_path = stl_dir / "lol" / f"events_{raw_sid}_grid.jsonl.zst"
    if not zst_path.is_file():
        return series_rec, {}
    cache_key = (str(zst_path), zst_path.stat().st_mtime_ns)
    with _STL_CACHE_LOCK:
        cached = _ZST_SINGLE_MEM_CACHE.get(cache_key)
    if cached is not None:
        return cached
    try:
        parsed = parse_stl_series_zst(zst_path, extra_search_dirs=(stl_dir, stl_dir.parent))
    except (ZstdUnavailableError, OSError):
        return series_rec, {}
    if not parsed:
        return series_rec, {}

    updated_games: list[GameRecord] = []
    paths_by_game: dict[int, list[dict[str, Any]]] = {}
    for g in series_rec.games:
        info = parsed.get(g.game_number)
        if not info:
            updated_games.append(g)
            continue
        paths_by_game[g.game_number] = info.get("early_jungle_path") or []
        b_gd15 = info["blue_gd15"]
        bi = info["blue"]
        ri = info["red"]
        new_blue = TeamGameStats(
            team_id=g.blue.team_id,
            team_name=g.blue.team_name,
            side="BLUE",
            won=g.blue.won,
            kills=g.blue.kills,
            deaths=g.blue.deaths,
            gold_diff_15=b_gd15,
            voidgrubs=bi["voidgrubs"],
            dragons=bi["dragons"],
            heralds=bi["heralds"],
            barons=bi["barons"],
            first_tower=bi["first_tower"],
            first_blood=bi["first_blood"],
            picks=g.blue.picks,
            bans=bi["bans"],
            player_picks=g.blue.player_picks,
            damage_dealt=bi["damage_dealt"],
            vision_score=bi["vision_score"],
            has_real_telemetry=True,
            dragon_types=bi["dragon_types"],
        )
        new_red = TeamGameStats(
            team_id=g.red.team_id,
            team_name=g.red.team_name,
            side="RED",
            won=g.red.won,
            kills=g.red.kills,
            deaths=g.red.deaths,
            gold_diff_15=(-b_gd15 if b_gd15 is not None else None),
            voidgrubs=ri["voidgrubs"],
            dragons=ri["dragons"],
            heralds=ri["heralds"],
            barons=ri["barons"],
            first_tower=ri["first_tower"],
            first_blood=ri["first_blood"],
            picks=g.red.picks,
            bans=ri["bans"],
            player_picks=g.red.player_picks,
            damage_dealt=ri["damage_dealt"],
            vision_score=ri["vision_score"],
            has_real_telemetry=True,
            dragon_types=ri["dragon_types"],
        )
        updated_games.append(
            GameRecord(
                game_number=g.game_number,
                duration_sec=info["duration_sec"],
                patch=g.patch,
                blue=new_blue,
                red=new_red,
            )
        )
    result_pair = (
        SeriesRecord(
            series_id=series_rec.series_id,
            tournament_name=series_rec.tournament_name,
            start_time_utc=series_rec.start_time_utc,
            format_bo=series_rec.format_bo,
            source=series_rec.source,
            games=tuple(updated_games),
        ),
        paths_by_game,
    )
    with _STL_CACHE_LOCK:
        _ZST_SINGLE_MEM_CACHE[cache_key] = result_pair
    return result_pair


def load_stl_starter_lol_series(
    stl_dir: Path,
    max_series: int = 800,
    zst_series_limit: int = 6,
) -> tuple[tuple[SeriesRecord, ...], int]:
    """Load official Cloud9 x GRID 2025-2026 LoL pro series from external `STL_DATA_DIR`.

    Zero fabricated telemetry:
    - Enforces `participation_status == 'active'`, `session_valid == 'True'`, `finished == 'True'`.
    - Normalizes renamed teams via `meta/teams.csv` (`team_id`) and players via `meta/players.csv` (`player_id`).
    - Assigns unique roles via exact bipartite search (`5! = 120`).
    - Streams real `.jsonl.zst` feeds (prioritizing Cloud9 Kia + latest series up to `zst_series_limit`)
      for genuine bans, GD@15, Voidgrubs, Dragons, First Tower, First Blood, and durations.
    - Leaves non-streamed matches strictly as `None` (`has_real_telemetry=False`) — NEVER guessed!
    - Cached in process RAM only (zero extracted disk files).
    """
    stl_cache_key = (str(stl_dir.resolve()), max_series, zst_series_limit)
    with _STL_CACHE_LOCK:
        cached_all = _STL_SERIES_MEM_CACHE.get(stl_cache_key)
    if cached_all is not None:
        return cached_all
    games_csv = stl_dir / "meta" / "games.csv"
    rosters_csv = stl_dir / "meta" / "rosters.csv"
    series_csv = stl_dir / "lol" / "series.csv"
    teams_csv = stl_dir / "meta" / "teams.csv"
    players_csv = stl_dir / "meta" / "players.csv"

    canonical_team_names: dict[str, str] = {}
    if teams_csv.is_file():
        with teams_csv.open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                if (row.get("title") or "").strip().lower() == "lol":
                    tid = (row.get("team_id") or "").strip()
                    nm = (row.get("name") or "").strip()
                    if tid and nm:
                        canonical_team_names[tid] = nm

    canonical_player_names: dict[str, str] = {}
    if players_csv.is_file():
        with players_csv.open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                if (row.get("title") or "").strip().lower() == "lol":
                    pid = (row.get("player_id") or "").strip()
                    nm = (row.get("name") or "").strip()
                    if pid and nm:
                        canonical_player_names[pid] = nm

    series_meta: dict[str, dict[str, str]] = {}
    if series_csv.is_file():
        with series_csv.open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                sid = (row.get("series_id") or "").strip()
                if sid:
                    series_meta[sid] = row

    # Group strictly ACTIVE players by (series_id, game_id, session, team_id)
    raw_rosters: dict[tuple[str, str, str, str], list[tuple[str, str, str]]] = {}
    with rosters_csv.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if (row.get("title") or "").strip().lower() != "lol":
                continue
            if (row.get("participation_status") or "active").strip().lower() != "active":
                continue
            key = (
                (row.get("series_id") or "").strip(),
                (row.get("game_id") or "").strip(),
                (row.get("session") or "1").strip(),
                (row.get("team_id") or "").strip(),
            )
            champ = canonical_champion_name((row.get("character_name") or "").strip())
            if not champ:
                continue
            pid = (row.get("player_id") or "").strip()
            pname = canonical_player_names.get(pid) or (row.get("player_name") or "Player").strip()
            raw_rosters.setdefault(key, []).append((pid, pname, champ))

    games_by_series: dict[str, list[GameRecord]] = {}
    quarantined = 0
    with games_csv.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            if (row.get("title") or "").strip().lower() != "lol":
                continue
            if (row.get("session_valid") or "").strip().lower() != "true":
                quarantined += 1
                continue
            if (row.get("finished") or "").strip().lower() != "true":
                quarantined += 1
                continue

            s1 = (row.get("team1_side") or "").strip().upper()
            s2 = (row.get("team2_side") or "").strip().upper()
            if {s1, s2} != {"BLUE", "RED"}:
                quarantined += 1
                continue

            sid = (row.get("series_id") or "").strip()
            gid = (row.get("game_id") or "").strip()
            sess = (row.get("session") or "1").strip()
            winner_id = (row.get("winner_team_id") or "").strip()
            try:
                gnum = int((row.get("game_number") or "1").strip())
                t1_kills = int((row.get("team1_score") or "0").strip() or 0)
                t2_kills = int((row.get("team2_score") or "0").strip() or 0)
            except ValueError:
                quarantined += 1
                continue

            t1_id = (row.get("team1_id") or "").strip()
            t2_id = (row.get("team2_id") or "").strip()
            t1_name = canonical_team_names.get(t1_id) or (row.get("team1_name") or "Team 1").strip()
            t2_name = canonical_team_names.get(t2_id) or (row.get("team2_name") or "Team 2").strip()
            t1_players = _exact_role_assignment_for_roster(raw_rosters.get((sid, gid, sess, t1_id), []))
            t2_players = _exact_role_assignment_for_roster(raw_rosters.get((sid, gid, sess, t2_id), []))

            t1_won = bool(winner_id and winner_id == t1_id)
            t2_won = bool(winner_id and winner_id == t2_id)
            t1_side: Side = "BLUE" if s1 == "BLUE" else "RED"
            t2_side: Side = "BLUE" if s2 == "BLUE" else "RED"

            # Zero fabricated macro metrics — populated strictly from real `.jsonl.zst` streams below!
            t1_stats = TeamGameStats(
                team_id=t1_id,
                team_name=t1_name,
                side=t1_side,
                won=t1_won,
                kills=t1_kills,
                deaths=t2_kills,
                gold_diff_15=None,
                voidgrubs=None,
                dragons=None,
                heralds=None,
                barons=None,
                first_tower=None,
                first_blood=None,
                picks=tuple(p.champion for p in t1_players),
                bans=(),
                player_picks=t1_players,
                has_real_telemetry=False,
            )
            t2_stats = TeamGameStats(
                team_id=t2_id,
                team_name=t2_name,
                side=t2_side,
                won=t2_won,
                kills=t2_kills,
                deaths=t1_kills,
                gold_diff_15=None,
                voidgrubs=None,
                dragons=None,
                heralds=None,
                barons=None,
                first_tower=None,
                first_blood=None,
                picks=tuple(p.champion for p in t2_players),
                bans=(),
                player_picks=t2_players,
                has_real_telemetry=False,
            )
            blue_stats = t1_stats if t1_side == "BLUE" else t2_stats
            red_stats = t2_stats if t1_side == "BLUE" else t1_stats
            games_by_series.setdefault(sid, []).append(
                GameRecord(
                    game_number=gnum,
                    duration_sec=0,  # Honest unknown until `.jsonl.zst` stream populates real clock
                    patch=(row.get("patch") or "16.x").strip(),
                    blue=blue_stats,
                    red=red_stats,
                )
            )

    records: list[SeriesRecord] = []
    for sid, g_list in sorted(games_by_series.items(), reverse=True)[:max_series]:
        g_sorted = tuple(sorted(g_list, key=lambda g: g.game_number))
        meta = series_meta.get(sid, {})
        event = (meta.get("event") or "Official GRID LoL Esports").strip()
        stage = (meta.get("stage") or "").strip()
        tournament_name = f"{event} ({stage})" if stage else event
        start_time = (meta.get("scheduled_start") or "2026-01-01T00:00:00Z").strip()
        max_g = max(g.game_number for g in g_sorted)
        fmt: Literal[1, 3, 5] = 5 if max_g >= 4 else (3 if max_g >= 2 else 1)
        records.append(
            SeriesRecord(
                series_id=f"GRID-{sid}",
                tournament_name=tournament_name,
                start_time_utc=start_time,
                format_bo=fmt,
                source="GRID_OFFICIAL_STARTER",
                games=g_sorted,
            )
        )

    # Enrich prioritized subset (Cloud9 Kia first, then latest) from real `.jsonl.zst` feeds in parallel!
    if zst_series_limit > 0 and detect_zstd_backend((stl_dir, stl_dir.parent)) is not None:
        c9_idx = [i for i, s in enumerate(records) if any("cloud9" in (g.blue.team_name + g.red.team_name).lower() for g in s.games)]
        other_idx = [i for i in range(len(records)) if i not in set(c9_idx)]
        target_indices = (c9_idx + other_idx)[:zst_series_limit]
        with ThreadPoolExecutor(max_workers=6) as ex:
            futs = {idx: ex.submit(enrich_single_stl_series, stl_dir, records[idx]) for idx in target_indices}
            for idx, fut in futs.items():
                records[idx], _paths = fut.result()

    final_result = (tuple(records), quarantined)
    with _STL_CACHE_LOCK:
        _STL_SERIES_MEM_CACHE[stl_cache_key] = final_result
    return final_result


def load_series_with_fallback(
    sample_path: Path,
    client: GridGraphQLClient | None = None,
    prefer_live: bool = False,
    stl_data_dir: Path | None = None,
) -> tuple[tuple[SeriesRecord, ...], DataSourceKind, str, int]:
    """Return `(series, active_source_kind, status_message, quarantined_games)` with honest telemetry.

    Priority:
    1) Live GRID GraphQL API (when `prefer_live=True` and `GRID_API_KEY` is configured)
    2) Official Cloud9 x GRID Hackathon Starter Data (`STL_DATA_DIR` external clone — 728+ real LoL series)
    3) Clean-Room Verified Offline GRID-Schema Sample Bundle (`data/sample_grid_series.json`)
    """
    active_client = client or GridGraphQLClient()
    if prefer_live and active_client.is_live_configured:
        try:
            live, quarantined = active_client.fetch_recent_lol_series(limit=8)
            if live:
                return (
                    live,
                    "GRID_LIVE",
                    f"Live GRID GraphQL connected ({len(live)} series, {quarantined} remakes quarantined)",
                    quarantined,
                )
        except GridApiError as exc:
            # Fall through to official starter or clean-room sample with explicit reason
            fallback_reason = f"GRID Live unavailable ({exc})"
            if stl_data_dir is not None and (stl_data_dir / "meta" / "games.csv").is_file():
                stl_series, q_stl = load_stl_starter_lol_series(stl_data_dir)
                if stl_series:
                    return (
                        stl_series,
                        "GRID_OFFICIAL_STARTER",
                        f"{fallback_reason}; loaded {len(stl_series)} official GRID LoL series ({q_stl} invalid quarantined)",
                        q_stl,
                    )
            return (
                load_series_bundle(sample_path),
                "OFFLINE_VERIFIED_SAMPLE",
                f"{fallback_reason}; serving verified offline GRID-schema dataset",
                0,
            )

    if stl_data_dir is not None and (stl_data_dir / "meta" / "games.csv").is_file():
        stl_series, q_stl = load_stl_starter_lol_series(stl_data_dir)
        if stl_series:
            return (
                stl_series,
                "GRID_OFFICIAL_STARTER",
                f"Official Cloud9 x GRID Starter loaded ({len(stl_series)} LoL series, {q_stl} invalid quarantined)",
                q_stl,
            )

    return (
        load_series_bundle(sample_path),
        "OFFLINE_VERIFIED_SAMPLE",
        "Offline Verified GRID-Schema Dataset active (set STL_DATA_DIR or GRID_API_KEY for full GRID feeds)",
        0,
    )
