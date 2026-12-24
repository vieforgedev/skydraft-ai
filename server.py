#!/usr/bin/env python3
"""SkyDraft AI HTTP Server v5.0 — Hardened 100% Python stdlib ThreadingHTTPServer.

Zero external runtime dependencies. Enforces socket timeouts (Slowloris defense),
strict security headers, 64 KiB JSON payload caps, and clean shutdown. Ready for
local runs, PyCharm/JetBrains Air, Docker, or Render HTTPS deployment.
"""

from __future__ import annotations

import argparse
import json
import os
import secrets
import signal
import sys
import time
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Literal

from core.calibrated_winprob import load_c9_ecosystem_rosters, load_calibrated_model
from core.champion_catalog import CHAMPION_CATALOG, DDRAGON_VERSION, ddragon_champion_key
from core.fearless_engine import (
    TOURNAMENT_DRAFT_SLOTS,
    DraftRuleViolationError,
    FearlessSeriesState,
    apply_draft_action,
    complete_game_and_advance,
    simulate_what_if,
    undo_last_action,
    update_active_rosters,
)
from core.grid_client import (
    GridGraphQLClient,
    dataset_window_summary,
    enrich_single_stl_series,
    find_game_record,
    load_series_with_fallback,
    resolve_stl_data_dir,
)
from core.models import VALID_ROLES, ActivePlayerSlot, DataSourceKind, FearlessMode, Role, SeriesRecord, Side
from core.multi_agent_scout import (
    build_anti_strat_briefing_markdown,
    build_team_macro_profile,
    list_known_teams,
    run_scouting_council,
)
from core.storage import WarRoomStore
from core.ten_player_engine import infer_default_roster_for_team

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_DATA_PATH = PROJECT_ROOT / "data" / "sample_grid_series.json"
DEFAULT_WEB_DIR = PROJECT_ROOT / "web"
DEFAULT_DB_PATH = PROJECT_ROOT / ".runtime" / "war_room.db"
MAX_BODY_BYTES = 64 * 1024  # 64 KiB strict payload cap

CONTENT_TYPES: dict[str, str] = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".svg": "image/svg+xml",
}


class SkyDraftAppContext:
    """Thread-safe shared application context for HTTP handler requests."""

    def __init__(
        self,
        db_path: Path = DEFAULT_DB_PATH,
        sample_data_path: Path = DEFAULT_DATA_PATH,
        web_dir: Path = DEFAULT_WEB_DIR,
        prefer_live_grid: bool = False,
    ) -> None:
        self.started_monotonic = time.monotonic()
        self.sample_data_path = sample_data_path
        self.web_dir = web_dir.resolve()
        self.stl_data_dir = resolve_stl_data_dir(PROJECT_ROOT)
        self.store = WarRoomStore(db_path)
        self.grid_client = GridGraphQLClient()
        self.series: tuple[SeriesRecord, ...]
        self.data_source: DataSourceKind
        self.data_status: str
        self.quarantined_games: int
        self.series, self.data_source, self.data_status, self.quarantined_games = load_series_with_fallback(
            sample_data_path,
            client=self.grid_client,
            prefer_live=prefer_live_grid,
            stl_data_dir=self.stl_data_dir,
        )

    def refresh_grid(self, prefer_live: bool = True) -> dict[str, Any]:
        self.stl_data_dir = resolve_stl_data_dir(PROJECT_ROOT)
        self.series, self.data_source, self.data_status, self.quarantined_games = load_series_with_fallback(
            self.sample_data_path,
            client=self.grid_client,
            prefer_live=prefer_live,
            stl_data_dir=self.stl_data_dir,
        )
        return {
            "data_source": self.data_source,
            "data_status": self.data_status,
            "dataset_window": dataset_window_summary(self.series),
            "quarantined_games": self.quarantined_games,
            "series_count": len(self.series),
            "teams": list(list_known_teams(self.series)),
        }

    def build_session_bundle(self, state: FearlessSeriesState) -> dict[str, Any]:
        council = run_scouting_council(
            state,
            self.series,
            data_source=self.data_source,
            quarantined_games=self.quarantined_games,
        )
        chain_valid, chain_len = self.store.verify_audit_chain(state.session_id)
        return {
            "session": state.to_dict(),
            "council": council.to_dict(),
            "audit_chain": {
                "valid": chain_valid,
                "entries": chain_len,
            },
        }


def make_handler(ctx: SkyDraftAppContext) -> type[BaseHTTPRequestHandler]:
    """Bind request handler class to an immutable SkyDraftAppContext."""

    class SkyDraftHandler(BaseHTTPRequestHandler):
        server_version = "SkyDraftAI/0.5"

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            if os.environ.get("SKYDRAFT_QUIET_LOGS", "").strip() == "1":
                return
            sys.stderr.write(f"[SkyDraft] {self.address_string()} - {format % args}\n")

        def _send_security_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
            self.send_header("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; "
                "style-src 'self' https://fonts.googleapis.com; "
                "font-src 'self' https://fonts.gstatic.com; "
                "img-src 'self' data: https://ddragon.leagueoflegends.com; "
                "script-src 'self'; "
                "connect-src 'self'",
            )

        def _send_json(self, status: int, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self._send_security_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _send_markdown(self, filename: str, markdown_text: str) -> None:
            raw = markdown_text.encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self._send_security_headers()
            self.send_header("Content-Type", "text/markdown; charset=utf-8")
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _send_static(self, rel_path: str) -> None:
            target = (ctx.web_dir / rel_path.lstrip("/")).resolve()
            if not str(target).startswith(str(ctx.web_dir)) or not target.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Static asset not found"})
                return
            content_type = CONTENT_TYPES.get(target.suffix.lower(), "application/octet-stream")
            raw = target.read_bytes()
            self.send_response(HTTPStatus.OK)
            self._send_security_headers()
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_json_body(self) -> tuple[dict[str, Any] | None, int | None, str | None]:
            length_raw = self.headers.get("Content-Length", "0").strip()
            try:
                content_length = int(length_raw)
            except ValueError:
                return None, HTTPStatus.BAD_REQUEST, "Invalid Content-Length header"
            if content_length < 0 or content_length > MAX_BODY_BYTES:
                return None, HTTPStatus.REQUEST_ENTITY_TOO_LARGE, f"Payload exceeds {MAX_BODY_BYTES} byte limit"
            if content_length == 0:
                return {}, None, None
            raw = self.rfile.read(content_length)
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return None, HTTPStatus.BAD_REQUEST, "Malformed UTF-8 JSON body"
            if not isinstance(parsed, dict):
                return None, HTTPStatus.BAD_REQUEST, "JSON body must be an object"
            return parsed, None, None

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path

            if path in ("/health", "/api/health"):
                cal_model = load_calibrated_model()
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "status": "ok",
                        "service": "skydraft-ai",
                        "version": "0.5.0",
                        "data_source": ctx.data_source,
                        "data_status": ctx.data_status,
                        "dataset_window": dataset_window_summary(ctx.series),
                        "quarantined_games": ctx.quarantined_games,
                        "grid_live_configured": ctx.grid_client.is_live_configured,
                        "series_count": len(ctx.series),
                        "calibrated_corpus_games": (cal_model.get("dataset_summary") or {}).get("valid_games", 0),
                        "champion_count": len(CHAMPION_CATALOG),
                        "uptime_sec": round(time.monotonic() - ctx.started_monotonic, 2),
                    },
                )
                return

            if path == "/api/meta":
                cal_model = load_calibrated_model()
                c9_eco = load_c9_ecosystem_rosters()
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "data_source": ctx.data_source,
                        "data_status": ctx.data_status,
                        "dataset_window": dataset_window_summary(ctx.series),
                        "quarantined_games": ctx.quarantined_games,
                        "grid_live_configured": ctx.grid_client.is_live_configured,
                        "series_count": len(ctx.series),
                        "ddragon_version": DDRAGON_VERSION,
                        "teams": list(list_known_teams(ctx.series)),
                        "team_rosters": {
                            team: [slot.to_dict() for slot in infer_default_roster_for_team(ctx.series, team)]
                            for team in list_known_teams(ctx.series)
                        },
                        "c9_ecosystem": c9_eco,
                        "calibrated_model_summary": {
                            "schema_version": cal_model.get("schema_version", "5.0"),
                            "model_type": cal_model.get("model_type", "empirical_bayes_l2_logistic_temporal_decay_stdlib"),
                            "dataset_summary": cal_model.get("dataset_summary", {}),
                            "hyperparams": cal_model.get("hyperparams", {}),
                            "game_number_side_rates": cal_model.get("game_number_side_rates", {}),
                            "validation": cal_model.get("validation", {}),
                            "spatial_total_samples": (cal_model.get("spatial_jungle_heatmaps") or {}).get("total_samples", 0),
                        },
                        "champions": [
                            {
                                "name": c.name,
                                "ddragon_key": ddragon_champion_key(c.name),
                                "roles": list(c.roles),
                                "archetype": c.archetype,
                                "damage_profile": c.damage_profile,
                                "early_prio": c.early_prio,
                                "scaling_score": c.scaling_score,
                            }
                            for c in CHAMPION_CATALOG
                        ],
                        "draft_slots": [
                            {"order": o, "phase": p, "side": s, "action_type": t}
                            for o, p, s, t in TOURNAMENT_DRAFT_SLOTS
                        ],
                    },
                )
                return

            if path == "/api/sessions":
                self._send_json(HTTPStatus.OK, {"sessions": ctx.store.list_sessions()})
                return

            # M20: Interactive Provenance Drill-Down endpoint
            if path.startswith("/api/series/"):
                parts = path[len("/api/series/") :].split("/")
                if len(parts) == 3 and parts[1] == "games":
                    series_id = urllib.parse.unquote(parts[0]).strip()
                    try:
                        game_num = int(parts[2])
                    except ValueError:
                        self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid game number"})
                        return
                    found = find_game_record(ctx.series, series_id, game_num)
                    if found is None:
                        self._send_json(HTTPStatus.NOT_FOUND, {"error": f"GRID game {series_id}:G{game_num} not found"})
                        return
                    series_rec, game_rec = found
                    early_jungle_path: list[dict[str, Any]] = []
                    # On-demand real `.jsonl.zst` stream enrichment if game lacks streamed telemetry
                    if (
                        not game_rec.blue.has_real_telemetry
                        and ctx.stl_data_dir is not None
                        and series_rec.series_id.startswith("GRID-")
                    ):
                        enriched_series, paths_map = enrich_single_stl_series(ctx.stl_data_dir, series_rec)
                        re_found = find_game_record((enriched_series,), series_id, game_num)
                        if re_found is not None:
                            series_rec, game_rec = re_found
                            early_jungle_path = paths_map.get(game_num, [])
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "series_id": series_rec.series_id,
                            "tournament_name": series_rec.tournament_name,
                            "start_time_utc": series_rec.start_time_utc,
                            "format_bo": series_rec.format_bo,
                            "source": series_rec.source,
                            "game": game_rec.to_dict(),
                            "early_jungle_path": early_jungle_path,
                        },
                    )
                    return

            if path.startswith("/api/teams/") and path.endswith("/profile"):
                team_encoded = path[len("/api/teams/") : -len("/profile")]
                team_name = urllib.parse.unquote(team_encoded).strip()
                if not team_name:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Team name is required"})
                    return
                profile = build_team_macro_profile(ctx.series, team_name)
                self._send_json(HTTPStatus.OK, {"profile": profile.to_dict()})
                return

            # M10: One-Click Coach Anti-Strat Markdown Briefing Export
            if path.startswith("/api/sessions/") and path.endswith("/briefing.md"):
                session_id = urllib.parse.unquote(path[len("/api/sessions/") : -len("/briefing.md")]).strip()
                if "/" in session_id or not session_id:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown session route"})
                    return
                state = ctx.store.load_session(session_id)
                if state is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Session '{session_id}' not found"})
                    return
                council = run_scouting_council(
                    state,
                    ctx.series,
                    data_source=ctx.data_source,
                    quarantined_games=ctx.quarantined_games,
                )
                md = build_anti_strat_briefing_markdown(state, council)
                safe_name = f"skydraft_{state.session_id}_g{state.current_game_number}.md"
                self._send_markdown(safe_name, md)
                return

            if path.startswith("/api/sessions/"):
                session_id = urllib.parse.unquote(path[len("/api/sessions/") :]).strip()
                if "/" in session_id or not session_id:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Unknown session route"})
                    return
                state = ctx.store.load_session(session_id)
                if state is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Session '{session_id}' not found"})
                    return
                self._send_json(HTTPStatus.OK, ctx.build_session_bundle(state))
                return

            if path in ("/", "/index.html"):
                self._send_static("index.html")
                return
            if path in ("/styles.css", "/app.js", "/favicon.svg"):
                self._send_static(path.lstrip("/"))
                return
            if path == "/favicon.ico":
                self.send_response(HTTPStatus.NO_CONTENT)
                self._send_security_headers()
                self.end_headers()
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Route not found"})

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path
            body, err_status, err_msg = self._read_json_body()
            if err_status is not None or body is None:
                self._send_json(err_status or HTTPStatus.BAD_REQUEST, {"error": err_msg or "Invalid request"})
                return

            if path == "/api/grid/refresh":
                prefer_live = bool(body.get("prefer_live", True))
                self._send_json(HTTPStatus.OK, ctx.refresh_grid(prefer_live=prefer_live))
                return

            if path == "/api/sessions":
                self._handle_create_session(body)
                return

            if path == "/api/sessions/import":
                self._handle_import_session(body)
                return

            if path.startswith("/api/sessions/"):
                rest = path[len("/api/sessions/") :]
                parts = rest.split("/")
                if len(parts) != 2:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Invalid session action route"})
                    return
                session_id = urllib.parse.unquote(parts[0]).strip()
                verb = parts[1]
                state = ctx.store.load_session(session_id)
                if state is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Session '{session_id}' not found"})
                    return

                if verb == "action":
                    self._handle_draft_action(state, body)
                    return
                if verb == "undo":
                    self._handle_undo(state)
                    return
                if verb == "complete-game":
                    self._handle_complete_game(state, body)
                    return
                if verb == "what-if":
                    self._handle_what_if(state, body)
                    return
                if verb == "roster":
                    self._handle_update_roster(state, body)
                    return
                if verb == "auto-step":
                    self._handle_auto_step(state)
                    return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Route not found"})

        def _handle_create_session(self, body: dict[str, Any]) -> None:
            blue_team = str(body.get("blue_team") or "Cloud9 Kia").strip()
            red_team = str(body.get("red_team") or "Team Liquid").strip()
            fmt_raw = int(body.get("format_bo", 5))
            if fmt_raw not in (3, 5):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "format_bo must be 3 or 5"})
                return
            fmt: Literal[3, 5] = 3 if fmt_raw == 3 else 5
            mode_raw = str(body.get("mode") or "HARD_FEARLESS").upper()
            if mode_raw not in ("HARD_FEARLESS", "SOFT_FEARLESS", "STANDARD"):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"Unsupported mode '{mode_raw}'"})
                return
            mode: FearlessMode = mode_raw  # type: ignore[assignment]
            preset_game2 = bool(body.get("preset_game2_demo", False))
            preset_mid_draft = bool(body.get("preset_mid_draft_7picks", False))
            blue_preset_id = str(body.get("blue_preset_id") or "").strip()

            blue_roster = infer_default_roster_for_team(ctx.series, blue_team)
            if blue_preset_id:
                c9_eco = load_c9_ecosystem_rosters()
                preset = next(
                    (p for p in c9_eco.get("roster_presets") or [] if p.get("preset_id") == blue_preset_id),
                    None,
                )
                if preset is not None:
                    blue_roster = tuple(
                        ActivePlayerSlot(
                            role=p["role"],
                            player_name=str(p["player_name"]),
                            comfort_pool=tuple(str(c) for c in p.get("comfort_pool", [])),
                        )
                        for p in preset.get("players") or []
                        if p.get("role") in VALID_ROLES
                    )

            session_id = f"wr-{secrets.token_hex(4)}"
            state = FearlessSeriesState(
                session_id=session_id,
                blue_team=blue_team,
                red_team=red_team,
                format_bo=fmt,
                mode=mode,
                blue_roster=blue_roster,
                red_roster=infer_default_roster_for_team(ctx.series, red_team),
            )

            if preset_game2 or preset_mid_draft:
                demo_g1_sequence = (
                    "Aurora", "Yone", "Kalista", "Azir", "K'Sante", "Zyra",
                    "Rumble", "Gnar", "Sejuani", "Skarner", "Ahri", "Orianna",
                    "Vi", "Ezreal", "Renata Glasc", "Leona",
                    "Varus", "Ashe", "Rell", "Nautilus",
                )
                for champ in demo_g1_sequence:
                    state = apply_draft_action(state, champ)
                state = complete_game_and_advance(state, winner_side="BLUE", swap_sides_next_game=False)

            if preset_mid_draft:
                # 17 actions in Game 2 -> Blue has 3 picks, Red has 4 picks (7/10 locked), next is Step 18 Blue Pick 4!
                # Red exposes an AD-heavy + immobile carry setup so the coach sees live weakness pruning immediately.
                mid_g2_sequence = (
                    "Poppy", "Taliyah", "Ambessa", "Corki", "Braum", "Maokai",  # 6 bans
                    "Jax", "Renekton", "Lee Sin", "Xin Zhao", "Syndra", "Jinx",  # 6 picks (3B, 3R)
                    "Nami", "Lulu", "Thresh", "Milio",  # 4 Phase-2 bans
                    "Jayce",  # Step 17: Red Pick 4 (4/4 AD + exposed immobile Jinx -> 7/10 locked, next is Blue Pick 4!)
                )
                for champ in mid_g2_sequence:
                    state = apply_draft_action(state, champ)

            ctx.store.save_session(state)
            ctx.store.append_audit_event(
                session_id=state.session_id,
                game_number=state.current_game_number,
                action_index=0,
                event_type="SESSION_CREATED",
                payload={"blue_team": blue_team, "red_team": red_team, "mode": mode, "format_bo": fmt},
            )
            self._send_json(HTTPStatus.CREATED, ctx.build_session_bundle(state))

        def _handle_draft_action(self, state: FearlessSeriesState, body: dict[str, Any]) -> None:
            champion = str(body.get("champion") or "").strip()
            role_hint = body.get("role_hint")
            try:
                updated = apply_draft_action(state, champion, role_hint=role_hint)
            except DraftRuleViolationError as exc:
                self._send_json(HTTPStatus.CONFLICT, {"error": str(exc)})
                return
            ctx.store.save_session(updated)
            last_action = updated.current_actions[-1]
            ctx.store.append_audit_event(
                session_id=updated.session_id,
                game_number=updated.current_game_number,
                action_index=last_action.order,
                event_type=f"DRAFT_{last_action.action_type}",
                payload=last_action.to_dict(),
            )
            self._send_json(HTTPStatus.OK, ctx.build_session_bundle(updated))

        def _handle_undo(self, state: FearlessSeriesState) -> None:
            try:
                updated = undo_last_action(state)
            except DraftRuleViolationError as exc:
                self._send_json(HTTPStatus.CONFLICT, {"error": str(exc)})
                return
            ctx.store.save_session(updated)
            self._send_json(HTTPStatus.OK, ctx.build_session_bundle(updated))

        def _handle_complete_game(self, state: FearlessSeriesState, body: dict[str, Any]) -> None:
            winner_raw = str(body.get("winner_side") or "").upper()
            if winner_raw not in ("BLUE", "RED"):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "winner_side must be BLUE or RED"})
                return
            winner: Side = "BLUE" if winner_raw == "BLUE" else "RED"
            swap_sides = bool(body.get("swap_sides", False))
            try:
                updated = complete_game_and_advance(state, winner_side=winner, swap_sides_next_game=swap_sides)
            except DraftRuleViolationError as exc:
                self._send_json(HTTPStatus.CONFLICT, {"error": str(exc)})
                return
            ctx.store.save_session(updated)
            ctx.store.append_audit_event(
                session_id=updated.session_id,
                game_number=state.current_game_number,
                action_index=21,
                event_type="GAME_COMPLETED",
                payload={
                    "winner_side": winner,
                    "swap_sides": swap_sides,
                    "locked_count": len(updated.fearless_lockout_records()),
                },
            )
            self._send_json(HTTPStatus.OK, ctx.build_session_bundle(updated))

        def _handle_what_if(self, state: FearlessSeriesState, body: dict[str, Any]) -> None:
            raw_champs = body.get("champions")
            if not isinstance(raw_champs, list) or not raw_champs or len(raw_champs) > 6:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Provide a list of 1 to 6 champion names"})
                return
            try:
                result = simulate_what_if(state, tuple(str(c) for c in raw_champs))
            except DraftRuleViolationError as exc:
                self._send_json(HTTPStatus.CONFLICT, {"error": str(exc)})
                return
            self._send_json(HTTPStatus.OK, {"simulation": result})

        def _parse_roster_payload(self, raw_list: Any) -> tuple[ActivePlayerSlot, ...]:
            if not isinstance(raw_list, list):
                return ()
            parsed: list[ActivePlayerSlot] = []
            seen_roles: set[Role] = set()
            for item in raw_list:
                if not isinstance(item, dict):
                    continue
                role_raw = str(item.get("role") or "").upper()
                if role_raw not in VALID_ROLES:
                    continue
                role: Role = role_raw  # type: ignore[assignment]
                if role in seen_roles:
                    continue
                seen_roles.add(role)
                pname = str(item.get("player_name") or "").strip()[:32]
                pool_raw = item.get("comfort_pool")
                if isinstance(pool_raw, str):
                    pool_items = [c.strip() for c in pool_raw.split(",") if c.strip()]
                elif isinstance(pool_raw, list):
                    pool_items = [str(c).strip() for c in pool_raw if str(c).strip()]
                else:
                    pool_items = []
                parsed.append(ActivePlayerSlot(role=role, player_name=pname or role.title(), comfort_pool=tuple(pool_items[:8])))
            return tuple(parsed)

        def _handle_update_roster(self, state: FearlessSeriesState, body: dict[str, Any]) -> None:
            blue_roster = self._parse_roster_payload(body.get("blue_roster")) or state.blue_roster
            red_roster = self._parse_roster_payload(body.get("red_roster")) or state.red_roster
            updated = update_active_rosters(state, blue_roster, red_roster)
            ctx.store.save_session(updated)
            self._send_json(HTTPStatus.OK, ctx.build_session_bundle(updated))

        def _handle_auto_step(self, state: FearlessSeriesState) -> None:
            if state.is_series_over or state.next_slot is None:
                self._send_json(HTTPStatus.CONFLICT, {"error": "No open draft turn available for auto-step"})
                return
            council = run_scouting_council(
                state,
                ctx.series,
                data_source=ctx.data_source,
                quarantined_games=ctx.quarantined_games,
                top_k=3,
            )
            if not council.recommendations:
                self._send_json(HTTPStatus.CONFLICT, {"error": "No legal recommendations available"})
                return
            top = council.recommendations[0]
            self._handle_draft_action(state, {"champion": top.champion, "role_hint": top.target_role})

        def _handle_import_session(self, body: dict[str, Any]) -> None:
            payload = body.get("session") if isinstance(body.get("session"), dict) else body
            if not isinstance(payload, dict) or not payload.get("blue_team") or not payload.get("red_team"):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid session snapshot JSON"})
                return
            try:
                imported = FearlessSeriesState.from_dict(
                    {
                        **payload,
                        "session_id": f"wr-{secrets.token_hex(4)}",
                    }
                )
            except (KeyError, ValueError, TypeError) as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": f"Snapshot import error: {exc}"})
                return
            ctx.store.save_session(imported)
            ctx.store.append_audit_event(
                session_id=imported.session_id,
                game_number=imported.current_game_number,
                action_index=0,
                event_type="SESSION_IMPORTED",
                payload={"blue_team": imported.blue_team, "red_team": imported.red_team},
            )
            self._send_json(HTTPStatus.CREATED, ctx.build_session_bundle(imported))

    return SkyDraftHandler


class HardenedThreadingHTTPServer(ThreadingHTTPServer):
    """Production-hardened stdlib ThreadingHTTPServer with Slowloris socket timeouts."""

    daemon_threads = True
    request_queue_size = 64
    client_socket_timeout_sec = 10.0

    def get_request(self) -> tuple[Any, Any]:
        conn, addr = super().get_request()
        conn.settimeout(self.client_socket_timeout_sec)
        return conn, addr


def create_server(
    host: str = "127.0.0.1",
    port: int = 8099,
    db_path: Path = DEFAULT_DB_PATH,
    sample_data_path: Path = DEFAULT_DATA_PATH,
    web_dir: Path = DEFAULT_WEB_DIR,
    prefer_live_grid: bool = False,
) -> tuple[ThreadingHTTPServer, SkyDraftAppContext]:
    ctx = SkyDraftAppContext(
        db_path=db_path,
        sample_data_path=sample_data_path,
        web_dir=web_dir,
        prefer_live_grid=prefer_live_grid,
    )
    server = HardenedThreadingHTTPServer((host, port), make_handler(ctx))
    return server, ctx


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SkyDraft AI — Fearless Draft War Room Server")
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8099")))
    parser.add_argument("--db-path", default=os.environ.get("SKYDRAFT_DB_PATH", str(DEFAULT_DB_PATH)))
    parser.add_argument("--prefer-live-grid", action="store_true")
    args = parser.parse_args(argv)

    server, ctx = create_server(
        host=args.host,
        port=args.port,
        db_path=Path(args.db_path),
        prefer_live_grid=args.prefer_live_grid or bool(os.environ.get("GRID_API_KEY", "").strip()),
    )

    def _shutdown(_signum: int, _frame: Any) -> None:
        server.shutdown()

    signal.signal(signal.SIGINT, _shutdown)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _shutdown)

    print(f"[SkyDraft AI] Listening on http://{args.host}:{args.port} | {ctx.data_status}", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
