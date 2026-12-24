"""Integration tests for SQLite WAL audit chain and live HTTP War Room server."""

from __future__ import annotations

import contextlib
import json
import sqlite3
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from core.fearless_engine import FearlessSeriesState
from core.storage import WarRoomStore
from server import create_server


def _http_json(
    base_url: str,
    path: str,
    method: str = "GET",
    payload: dict[str, Any] | None = None,
    raw_body: bytes | None = None,
) -> tuple[int, dict[str, Any], dict[str, str]]:
    data = raw_body if raw_body is not None else (json.dumps(payload).encode("utf-8") if payload is not None else None)
    headers = {"Content-Type": "application/json"} if data is not None else {}
    assert base_url.startswith("http://127.0.0.1:")
    req = urllib.request.Request(f"{base_url}{path}", data=data, headers=headers, method=method)  # noqa: S310
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:  # noqa: S310
            body = resp.read().decode("utf-8")
            parsed = json.loads(body) if resp.headers.get("Content-Type", "").startswith("application/json") else {"raw": body}
            return resp.status, parsed, dict(resp.headers.items())
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", "ignore")
            parsed = json.loads(body) if body.startswith("{") else {"raw": body}
            return exc.code, parsed, dict(exc.headers.items())
        finally:
            exc.close()


def test_sqlite_wal_idempotency_and_tamper_detection(tmp_path: Path) -> None:
    db_path = tmp_path / "audit.db"
    store = WarRoomStore(db_path)
    state = FearlessSeriesState(session_id="sess-wal", blue_team="Cloud9 Kia", red_team="Team Liquid")
    store.save_session(state)

    loaded = store.load_session("sess-wal")
    assert loaded == state
    assert len(store.list_sessions()) == 1

    inserted1, hash1 = store.append_audit_event("sess-wal", 1, 1, "DRAFT_BAN", {"champion": "Aurora"})
    inserted2, hash2 = store.append_audit_event("sess-wal", 1, 1, "DRAFT_BAN", {"champion": "Aurora"})
    assert inserted1 is True
    assert inserted2 is False
    assert hash1 == hash2

    inserted3, _ = store.append_audit_event("sess-wal", 1, 2, "DRAFT_BAN", {"champion": "Yone"})
    assert inserted3 is True
    ok, count = store.verify_audit_chain("sess-wal")
    assert ok is True
    assert count == 2

    # Tamper with stored payload directly -> SHA-256 chain MUST detect tampering!
    with contextlib.closing(sqlite3.connect(str(db_path))) as conn, conn:
        conn.execute("UPDATE audit_chain SET payload_json = '{\"champion\":\"Tampered\"}' WHERE action_index = 1")
    ok_after, _ = store.verify_audit_chain("sess-wal")
    assert ok_after is False


def test_live_http_server_end_to_end_and_negative_cases(tmp_path: Path) -> None:
    srv, _ctx = create_server(host="127.0.0.1", port=0, db_path=tmp_path / "server.db")
    port = srv.server_address[1]
    base_url = f"http://127.0.0.1:{port}"
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        # Health + Static UI + Security Headers
        code, health, headers = _http_json(base_url, "/health")
        assert code == 200
        assert health["status"] == "ok"
        assert headers.get("X-Content-Type-Options") == "nosniff"
        assert headers.get("X-Frame-Options") == "DENY"
        assert "default-src 'self'" in headers.get("Content-Security-Policy", "")
        assert health["champion_count"] >= 170

        code_meta, meta_resp, _ = _http_json(base_url, "/api/meta")
        assert code_meta == 200
        assert len(meta_resp["c9_ecosystem"]["roster_presets"]) == 3
        assert meta_resp["calibrated_model_summary"]["dataset_summary"]["valid_games"] == 1697

        code_html, html_resp, _ = _http_json(base_url, "/")
        assert code_html == 200
        assert "SkyDraft AI" in html_resp["raw"]

        # Create Game 2 Fearless Demo session
        code_c, created, _ = _http_json(
            base_url,
            "/api/sessions",
            method="POST",
            payload={
                "blue_team": "Cloud9 Kia",
                "red_team": "Team Liquid",
                "format_bo": 5,
                "mode": "HARD_FEARLESS",
                "preset_game2_demo": True,
            },
        )
        assert code_c == 201
        sid = created["session"]["session_id"]
        assert created["session"]["current_game_number"] == 2
        assert len(created["session"]["fearless_lockouts"]) == 10
        assert created["audit_chain"]["valid"] is True

        # Illegal Fearless action -> HTTP 409 Conflict
        locked_champ = created["session"]["fearless_lockouts"][0]["champion"]
        code_bad, err_bad, _ = _http_json(
            base_url,
            f"/api/sessions/{sid}/action",
            method="POST",
            payload={"champion": locked_champ},
        )
        assert code_bad == 409
        assert "Fearless Draft lockout" in err_bad["error"]

        # Legal action using top AI recommendation -> HTTP 200 OK
        top_champ = created["council"]["recommendations"][0]["champion"]
        code_ok, updated, _ = _http_json(
            base_url,
            f"/api/sessions/{sid}/action",
            method="POST",
            payload={"champion": top_champ},
        )
        assert code_ok == 200
        assert len(updated["session"]["current_actions"]) == 1
        assert updated["audit_chain"]["valid"] is True

        # What-If simulator does not mutate live session
        next_rec = updated["council"]["recommendations"][0]["champion"]
        code_sim, sim_resp, _ = _http_json(
            base_url,
            f"/api/sessions/{sid}/what-if",
            method="POST",
            payload={"champions": [next_rec]},
        )
        assert code_sim == 200
        assert len(sim_resp["simulation"]["applied_steps"]) == 1

        # Undo action
        code_undo, undone, _ = _http_json(base_url, f"/api/sessions/{sid}/undo", method="POST", payload={})
        assert code_undo == 200
        assert len(undone["session"]["current_actions"]) == 0

        # M10: Markdown Anti-Strat Briefing export
        code_md, md_resp, md_headers = _http_json(base_url, f"/api/sessions/{sid}/briefing.md")
        assert code_md == 200
        assert "text/markdown" in md_headers.get("Content-Type", "")
        assert "SkyDraft AI — Anti-Strat Coach Briefing" in md_resp["raw"]
        assert "Feats of Strength" in md_resp["raw"]

        # M20: Provenance Drill-Down endpoint using a live citation from the active dataset
        first_cit = None
        for rec in created["council"]["recommendations"]:
            if rec.get("verified_citations"):
                first_cit = rec["verified_citations"][0]
                break
        assert first_cit is not None
        code_prov, prov_resp, _ = _http_json(
            base_url,
            f"/api/series/{first_cit['series_id']}/games/{first_cit['game_number']}",
        )
        assert code_prov == 200
        assert prov_resp["series_id"] == first_cit["series_id"]
        assert prov_resp["game"]["game_number"] == first_cit["game_number"]

        code_prov_404, _, _ = _http_json(base_url, "/api/series/DOES-NOT-EXIST/games/99")
        assert code_prov_404 == 404

        # Negative cases: 404 unknown session, 400 malformed JSON, 413 oversized payload
        code_404, _, _ = _http_json(base_url, "/api/sessions/does-not-exist")
        assert code_404 == 404

        code_400, _, _ = _http_json(base_url, "/api/sessions", method="POST", raw_body=b"{not-json")
        assert code_400 == 400

        code_413, _, _ = _http_json(base_url, "/api/sessions", method="POST", raw_body=b" " * (70 * 1024))
        assert code_413 == 413
    finally:
        srv.shutdown()
        srv.server_close()
