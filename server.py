import json
import subprocess
import sys
from pathlib import Path

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("floss-mcp")

# Project root is the directory containing this file.
# The bundled floss/ package lives here, so we set cwd=PROJECT_ROOT
# when spawning the subprocess so Python picks it up from sys.path.
PROJECT_ROOT = Path(__file__).parent

MAX_FILE_SIZE_BYTES = 100 * 1024 * 1024   # 100 MB hard limit
STATIC_TIMEOUT      = 120                  # seconds — static scan only, no emulation


def _run_floss(file_path: str, minimum_length: int = 4) -> dict:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    if not path.is_file():
        raise ValueError(f"Path is not a file: {file_path}")

    size = path.stat().st_size
    if size > MAX_FILE_SIZE_BYTES:
        raise ValueError(
            f"File too large: {size / 1024 / 1024:.1f} MB "
            f"(limit: {MAX_FILE_SIZE_BYTES // 1024 // 1024} MB)"
        )

    cmd = [
        sys.executable, "-m", "floss",
        "-j",
        "--disable-progress",
        "-n", str(minimum_length),
        "--only", "static", "--",
        str(path.resolve()),
    ]

    result = subprocess.run(
        cmd,
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        stdin=subprocess.DEVNULL,
        timeout=STATIC_TIMEOUT,
    )

    if result.returncode != 0:
        raise RuntimeError(f"FLOSS failed:\n{result.stderr.strip()}")

    return json.loads(result.stdout)


def _format_strings(label: str, items: list[dict], max_strings: int = 5000) -> str:
    if not items:
        return f"No {label} found."
    total = len(items)
    display = items[:max_strings]
    lines = [f"[{label}] ({total} strings)", ""]
    lines.extend(s["string"] for s in display)
    if total > max_strings:
        lines.append(
            f"\n... {total - max_strings} more strings truncated "
            f"(increase max_strings or raise minimum_length to filter)"
        )
    return "\n".join(lines)


@mcp.tool()
def analyze_binary(file_path: str, minimum_length: int = 4, max_strings: int = 5000) -> str:
    """
    Safe triage analysis: extracts static strings only (no emulation).
    Scans raw bytes for ASCII and UTF-16LE strings with no code execution
    or emulation risk. Use this as the first step on any sample.

    Args:
        file_path: Absolute path to the binary file to analyze.
        minimum_length: Minimum string length to include (default 4).
        max_strings: Maximum strings to return (default 5000).
    """
    data = _run_floss(file_path, minimum_length=minimum_length)
    strings = data.get("strings", {})
    metadata = data.get("metadata", {})

    sections = [
        f"File: {metadata.get('file_path', file_path)}",
        f"FLOSS version: {metadata.get('version', 'unknown')}",
        f"Language: {metadata.get('language', 'unknown') or 'unknown'}",
        "",
    ]

    items = strings.get("static_strings", [])
    total = len(items)
    sections.append(f"=== STATIC STRINGS ({total}) ===")
    if items:
        display = items[:max_strings]
        sections.extend(s["string"] for s in display)
        if total > max_strings:
            sections.append(
                f"... {total - max_strings} more strings truncated "
                f"(increase max_strings or raise minimum_length to filter)"
            )
    else:
        sections.append("(none)")

    return "\n".join(sections)


@mcp.tool()
def get_static_strings(file_path: str, minimum_length: int = 4, max_strings: int = 5000) -> str:
    """
    Extract static strings (ASCII and UTF-16LE) from a binary file.
    Scans raw bytes only — no emulation, safe to run on any sample.

    Args:
        file_path: Absolute path to the binary file to analyze.
        minimum_length: Minimum string length to include (default 4).
        max_strings: Maximum number of strings to return (default 5000).
    """
    data = _run_floss(file_path, minimum_length=minimum_length)
    items = data.get("strings", {}).get("static_strings", [])
    return _format_strings("static strings", items, max_strings=max_strings)


if __name__ == "__main__":
    mcp.run()
