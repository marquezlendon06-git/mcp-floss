# mcp-floss

A local [Model Context Protocol (MCP)](https://modelcontextprotocol.io/) server that wraps [FLARE FLOSS](https://github.com/mandiant/flare-floss) for static binary string extraction inside Claude Code. Designed for SOC analysts who need fast, safe triage without leaving their AI-assisted workflow.

## What it does

FLOSS (FLARE Obfuscated String Solver) is Mandiant's tool for extracting strings from binaries — including strings that plain `strings.exe` misses. This server exposes FLOSS as two MCP tools that Claude Code can call directly on a sample.

**Static-only by design.** Emulation-based extraction (stack strings, tight strings, decoded strings) was deliberately removed because vivisect parses and emulates attacker-controlled bytes — a crafted sample could exploit parser or emulator bugs to achieve code execution in the Python process. This server is safe to run on untrusted samples on a production analyst workstation.

## Tools

| Tool | Description |
|---|---|
| `analyze_binary` | Triage report: file metadata + all static strings |
| `get_static_strings` | Static strings list only (ASCII + UTF-16LE) |

Both tools accept:

| Parameter | Default | Description |
|---|---|---|
| `file_path` | required | Absolute path to the binary |
| `minimum_length` | `4` | Minimum string length to include |
| `max_strings` | `5000` | Maximum strings returned; excess truncated with count |

**Limits:** 100 MB file size cap, 120-second timeout per call.

## Setup

### 1. Clone the repo

```powershell
git clone https://github.com/L3ndzsec/mcp-floss
cd mcp-floss
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

> **Note on `binary2strings`:** This is a C extension with pre-built wheels for Python 3.10–3.13. On Python 3.14+ it requires [Microsoft C++ Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/) to compile from source. If it fails, Rust-specific string extraction is silently skipped — all other functionality works normally.

### 3. Register the MCP server (once per machine)

Use the **full path** to your Python executable — `python` is often not on PATH.

```powershell
# Windows
claude mcp add floss "C:\Users\YourName\AppData\Local\Programs\Python\Python314\python.exe" "C:\path\to\mcp-floss\server.py"

# macOS / Linux
claude mcp add floss "/usr/bin/python3" "/path/to/mcp-floss/server.py"
```

Verify:

```powershell
claude mcp list
# floss: <python> <server.py> - Connected
```

A `setup.bat` is included for Windows users — edit the paths at the top and run it to install dependencies and register the server in one step.

## How it works

This is a **local stdio MCP server** — not a remote or cloud service. Claude Code spawns it as a child process and communicates over stdin/stdout. You do not start it manually.

Internally, each tool call runs:

```
python -m floss -j --disable-progress -n <min_length> --only static -- <file>
```

`--only static` is hardcoded in the server and cannot be overridden through the MCP interface. The bundled `floss/` package is used directly (not any system-installed version), making the server fully self-contained and offline after the initial `pip install`.

## Security

| Check | Finding |
|---|---|
| Command injection | Safe — subprocess uses a list, never `shell=True` |
| Path traversal | By design — accepts any local path for analyst use |
| Integer injection (`minimum_length`) | Safe — cast to `str()`, passed as a separate list element |
| Emulation attack surface | Removed — `--only static` is hardcoded |
| Network calls | None |

For emulation-based string recovery (stack strings, decoded strings), use an isolated sandbox (Cuckoo, Cape, any.run) rather than this server.

## Requirements

- Python 3.10+ (3.12 or 3.13 recommended for `binary2strings` wheel availability)
- Claude Code with `claude mcp add` support

## License

FLOSS is Apache 2.0 licensed (Mandiant/Google). The MCP server wrapper (`server.py`) is released under the MIT License.
