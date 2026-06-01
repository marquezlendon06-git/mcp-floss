# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Setup

**1. Install dependencies**

```powershell
pip install -r requirements.txt
```

> **Note on `binary2strings`:** This is a C extension with pre-built wheels for Python 3.10–3.13. On Python 3.14+ it requires [Microsoft C++ Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/) to compile from source. If it fails to install, Rust-specific string extraction is silently skipped — all other tools work normally. The patch is in `floss/language/rust/extract.py` (conditional import).

**2. Register the MCP server (once per machine)**

Always use the **full path** to your Python executable — `python` is often not on PATH.

```powershell
# Windows
claude mcp add floss "C:\Users\YourName\AppData\Local\Programs\Python\Python314\python.exe" "C:\path\to\mcp-floss\server.py"

# macOS / Linux
claude mcp add floss "/usr/bin/python3" "/path/to/mcp-floss/server.py"
```

Verify with:
```powershell
claude mcp list
# floss: <python> <server.py> - ✓ Connected
```

## Running the server

The server uses **stdio transport** — it is not a long-running HTTP process. Claude Code launches it as a child process and communicates over stdin/stdout. You do not need to start it manually.

## Security design

This server is hardened for use on SOC analyst workstations. All tools are **static-only** — no emulation, no code execution against the analyzed binary.

**Why emulation was removed:**

FLOSS supports stack string and decoded string extraction via vivisect CPU emulation. Both were deliberately removed because:

- vivisect parses and emulates untrusted binary input — a crafted sample could exploit parser or emulator bugs to achieve code execution in the Python process
- `binary2strings` is a native C extension; C code processing attacker-controlled bytes is a classic attack surface
- Decoded string emulation (deep function emulation) carries the highest risk and was removed first; stack/tight emulation was removed for the same reason

For emulation-based analysis, use a proper isolated sandbox (Cuckoo, Cape, any.run) — not this server.

**Remaining attack surface:**

- Static string extraction reads the binary as raw bytes — equivalent risk to `strings.exe`
- The 100 MB file size limit prevents resource exhaustion from oversized inputs
- The 120-second timeout bounds runaway subprocess execution
- `encoding="utf-8"` on subprocess output prevents silent mangling of non-ASCII strings on Windows (where the default encoding is CP1252)

## Architecture

This is a single-file MCP server (`server.py`) that wraps [FLARE FLOSS](https://github.com/mandiant/flare-floss) for static binary string extraction.

**Key design decisions:**

- `floss/` is bundled directly in the repo (not a pip dependency) so the server is fully self-contained and offline after initial `pip install`.
- FLOSS is invoked via `subprocess` using `python -m floss -j --only static` (JSON output, static scan only). `cwd=PROJECT_ROOT` is set so Python resolves the local `floss/` package rather than any system-installed version.
- `--only static` is hardcoded in `_run_floss()` — there is no way to trigger emulation through the MCP interface.
- Both tools call `_run_floss()`, which builds the CLI command, spawns the subprocess, and returns parsed JSON. Tool functions only handle formatting.

## FLOSS JSON output structure

Only the `static_strings` key is used. The full schema is shown for reference:

```
{
  "metadata": { "file_path", "version", "language", "min_length", ... },
  "strings": {
    "static_strings": [{ "string": str, "offset": int, "encoding": str }, ...],
    ...
  }
}
```

Every string entry has a `"string"` key for the actual value.

## MCP tools

| Tool | FLOSS flags | Returns |
|---|---|---|
| `analyze_binary` | `--only static --` | Triage report: metadata + static strings |
| `get_static_strings` | `--only static --` | Static strings list only |

Both tools accept:
- `file_path` — absolute local path to the binary (required)
- `minimum_length` — minimum string length to include (default 4)
- `max_strings` — maximum strings to return; excess are truncated with a count (default 5000)

**File size limit:** 100 MB. Files exceeding this are rejected immediately with a clear error.

**Timeout:** 120 seconds per call.

## Adding a new tool

1. Add a new `@mcp.tool()` function in `server.py`.
2. Call `_run_floss(file_path, minimum_length=minimum_length)` — this always runs `--only static`.
3. Pull `data["strings"]["static_strings"]` and format with `_format_strings()` or custom logic.

> If you need emulation-based string types (stack, tight, decoded), do not add them here.
> Use a sandboxed analysis environment instead.

## FLOSS string types reference

- **static** — plain strings in raw bytes (like `strings.exe`) — **used by this server**
- **stack** — strings built char-by-char on the stack at runtime — *removed (emulation risk)*
- **tight** — a variant of stack strings decoded in tight loops — *removed (emulation risk)*
- **decoded** — strings decoded by obfuscation routines via emulation — *removed (emulation risk)*
