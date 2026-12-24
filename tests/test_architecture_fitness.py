"""Architectural fitness functions & MIT clean-room security checks."""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_core_and_server_are_100_percent_python_stdlib() -> None:
    """Enforce zero third-party runtime dependencies in core/ and server.py."""
    stdlib = set(sys.stdlib_module_names)
    allowed_local = {"core", "server"}
    targets = list((REPO_ROOT / "core").glob("*.py")) + [REPO_ROOT / "server.py"]

    for py_file in targets:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    assert top in stdlib or top in allowed_local, f"Disallowed import '{top}' in {py_file.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                top = node.module.split(".")[0]
                assert top in stdlib or top in allowed_local, f"Disallowed import '{top}' in {py_file.name}"


def test_web_client_has_zero_xss_sinks() -> None:
    """Enforce zero innerHTML / outerHTML / eval XSS sinks in web/app.js."""
    js = (REPO_ROOT / "web" / "app.js").read_text(encoding="utf-8")
    forbidden = ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(")
    for token in forbidden:
        assert token not in js, f"Forbidden XSS sink '{token}' found in web/app.js"


def test_mit_clean_room_zero_private_leaks_and_zero_cjk() -> None:
    """Verify zero local absolute paths, internal sync leaks, or stray CJK characters."""
    cjk_re = re.compile(r"[\u4e00-\u9fff]")
    leak_patterns = (
        re.compile(r"[A-Za-z]:\\Users\\"),
        re.compile(r"[A-Za-z]:\\Hackathon_Strike_Lab"),
        re.compile(r"\.local_sync"),
        re.compile(r"@gmail\.com"),
    )
    skip_dirs = {".git", ".pytest_cache", ".mypy_cache", ".ruff_cache", "__pycache__", ".runtime", ".venv"}
    for path in REPO_ROOT.rglob("*"):
        if any(part in skip_dirs for part in path.parts) or not path.is_file():
            continue
        if path.suffix.lower() not in {".py", ".js", ".css", ".html", ".md", ".json", ".yml", ".yaml", ".xml", ".txt"}:
            continue
        if path.name == "test_architecture_fitness.py":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        assert not cjk_re.search(text), f"CJK character found in {path.relative_to(REPO_ROOT)}"
        for pat in leak_patterns:
            assert not pat.search(text), f"Clean-room leak '{pat.pattern}' found in {path.relative_to(REPO_ROOT)}"


def test_no_fake_assertions_or_xfail_in_test_suite() -> None:
    """Anti-cheat gate preventing trivial pass-through tests."""
    for test_file in (REPO_ROOT / "tests").glob("test_*.py"):
        if test_file.name == "test_architecture_fitness.py":
            continue
        text = test_file.read_text(encoding="utf-8")
        assert "assert True" not in text, f"Trivial 'assert True' found in {test_file.name}"
        assert "pytest.mark.xfail" not in text, f"Disallowed xfail found in {test_file.name}"


def test_cloud9_grid_proprietary_data_never_inside_project_repo() -> None:
    """Enforce Cloud9 LICENSE.md rule: zero .zst/.jsonl/.parquet/starter CSVs in project repo."""
    forbidden_suffixes = {".zst", ".jsonl", ".parquet", ".duckdb"}
    skip_dirs = {".git", ".pytest_cache", ".mypy_cache", ".ruff_cache", "__pycache__", ".runtime", ".venv"}
    for path in REPO_ROOT.rglob("*"):
        if any(part in skip_dirs for part in path.parts) or not path.is_file():
            continue
        assert path.suffix.lower() not in forbidden_suffixes, f"Prohibited GRID file in repo: {path}"
        assert "stl-hackathon-2026-grid-starter" not in path.parts, f"Starter repo nested inside project: {path}"
        assert path.name != "series.csv", f"Prohibited GRID series.csv inside repo: {path}"
