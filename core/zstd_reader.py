"""Zero-dependency streaming `.jsonl.zst` reader for GRID Hackathon feeds (100% Python stdlib).

Backend resolution order:
1. Python 3.14+ stdlib `compression.zstd`
2. Optional `zstandard` package (if installed in environment)
3. External `zstd` CLI (`ZSTD_BIN`, `PATH`, or sibling `tools/zstd[.exe]`) via `subprocess.Popen(..., shell=False)`

Hardened for production & fuzzing:
- Unified JSONL line decoder across all 3 tiers (consistent `JSONDecodeError` recovery).
- Per-line decompression-bomb cap (`MAX_LINE_BYTES`, default 16 MiB).
- Clean subprocess termination on early generator close (no Windows pipe hangs).
"""

from __future__ import annotations

import contextlib
import importlib
import json
import os
import shutil
import subprocess
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

MAX_LINE_BYTES = 16 * 1024 * 1024  # 16 MiB strict per-line decompression bomb guard


class ZstdUnavailableError(RuntimeError):
    """Raised when no `.zst` decompression backend is available on the host."""


def find_zstd_cli(extra_search_dirs: tuple[Path, ...] = ()) -> Path | None:
    """Locate a `zstd` CLI binary safely without shell execution."""
    env_bin = os.environ.get("ZSTD_BIN", "").strip()
    if env_bin:
        cand = Path(env_bin)
        if cand.is_file():
            return cand
    found = shutil.which("zstd")
    if found:
        return Path(found)
    exe_name = "zstd.exe" if os.name == "nt" else "zstd"
    for base in extra_search_dirs:
        for rel in (base / exe_name, base / "tools" / exe_name, base.parent / "tools" / exe_name):
            if rel.is_file():
                return rel
    return None


def detect_zstd_backend(extra_search_dirs: tuple[Path, ...] = ()) -> str | None:
    """Return active backend name (`stdlib`, `zstandard`, `cli`), or None if unavailable."""
    try:
        mod = importlib.import_module("compression.zstd")
        if hasattr(mod, "open"):
            return "stdlib"
    except ImportError:
        pass
    try:
        mod = importlib.import_module("zstandard")
        if hasattr(mod, "open"):
            return "zstandard"
    except ImportError:
        pass
    if find_zstd_cli(extra_search_dirs) is not None:
        return "cli"
    return None


def iter_filtered_json_lines(
    raw_lines: Iterable[bytes],
    byte_filter_tokens: tuple[bytes, ...] = (),
    max_line_bytes: int = MAX_LINE_BYTES,
) -> Iterator[dict[str, Any]]:
    """Decode filtered JSON object lines safely with decompression-bomb & corrupt-line guards."""
    for raw_line in raw_lines:
        if not raw_line:
            continue
        if len(raw_line) > max_line_bytes:
            continue
        if not raw_line.strip():
            continue
        if byte_filter_tokens and not any(tok in raw_line for tok in byte_filter_tokens):
            continue
        try:
            obj = json.loads(raw_line)
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        if isinstance(obj, dict):
            yield obj


def stream_jsonl_zst(
    path: Path,
    extra_search_dirs: tuple[Path, ...] = (),
    byte_filter_tokens: tuple[bytes, ...] = (),
    max_line_bytes: int = MAX_LINE_BYTES,
) -> Iterator[dict[str, Any]]:
    """Stream JSON envelopes from a single `.jsonl.zst` file without writing to disk."""
    if not path.is_file():
        raise FileNotFoundError(f"GRID feed not found: {path}")

    # Tier 1: Python 3.14+ stdlib compression.zstd
    try:
        zstd_mod = importlib.import_module("compression.zstd")
        if hasattr(zstd_mod, "open"):
            with zstd_mod.open(path, "rb") as fh:
                yield from iter_filtered_json_lines(fh, byte_filter_tokens, max_line_bytes)
            return
    except ImportError:
        pass

    # Tier 2: Optional `zstandard` library
    try:
        zstd_pkg = importlib.import_module("zstandard")
        if hasattr(zstd_pkg, "open"):
            with zstd_pkg.open(path, "rb") as fh:
                yield from iter_filtered_json_lines(fh, byte_filter_tokens, max_line_bytes)
            return
    except ImportError:
        pass

    # Tier 3: Official `zstd -dc` CLI pipe (shell=False)
    zstd_cli = find_zstd_cli(extra_search_dirs)
    if zstd_cli is None:
        raise ZstdUnavailableError(
            "No zstd decoder found (need Python 3.14+, `pip install zstandard`, or `zstd` binary on PATH/ZSTD_BIN)."
        )

    proc = subprocess.Popen(  # noqa: S603
        [str(zstd_cli), "-dc", str(path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=1 << 20,
    )
    assert proc.stdout is not None
    try:
        yield from iter_filtered_json_lines(proc.stdout, byte_filter_tokens, max_line_bytes)
    finally:
        with contextlib.suppress(OSError):
            proc.stdout.close()
        if proc.stderr is not None:
            with contextlib.suppress(OSError):
                proc.stderr.close()
        if proc.poll() is None:
            with contextlib.suppress(OSError):
                proc.terminate()
        try:
            proc.wait(timeout=3.0)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(OSError):
                proc.kill()
                proc.wait(timeout=2.0)
