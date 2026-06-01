# STATE.md

Project state notes and future considerations.

---

## Security Review

Reviewed on 2026-05-31. No malicious code or backdoors found. Safe for SOC production use.

### server.py

| Check | Finding |
|---|---|
| Command injection | Safe — subprocess uses a list, never `shell=True`. File path passed as a separate list element |
| Path traversal | By design — accepts any local path for analyst use. FLOSS fails gracefully on non-PE/ELF files |
| Integer injection (`minimum_length`) | Safe — cast to `str()`, passed as separate list element |
| `only` values | Safe — hardcoded in each tool function, not user-controlled |
| Network calls | None |
| Timeout | Set — 300s prevents indefinite hangs |

### floss/ (bundled Mandiant/Google code)

| Check | Finding |
|---|---|
| Source | Legitimate OSS from Mandiant/Google, Apache 2.0 licensed |
| Network calls | None — purely local analysis |
| Malware execution | None — vivisect emulates in a virtual workspace, never executes the binary |
| File system writes | Controlled by `FLOSS_SAVE_WORKSPACE` env var, default OFF |
| eval/exec | None |

### Dependencies

All PyPI packages with known, legitimate maintainers: `mcp` (Anthropic), `vivisect` / `viv-utils` / `dncil` (Mandiant), `pefile` (standard malware analysis tool), `pydantic` / `rich` / `tqdm` / `networkx` / `tabulate` (mainstream Python ecosystem).

### Fixes applied from review

- Removed unused `import os` from `server.py` (line 4)

### SOC Production recommendations

1. **Set `FLOSS_SAVE_WORKSPACE=0`** as a system environment variable on analysis machines to prevent FLOSS from writing workspace files to disk.
2. **`rich.traceback.install(show_locals=True)`** in `floss/main.py` shows local variables in error tracebacks — only affects error output, not normal operation. No action needed unless strict log hygiene is required.

---

## Known Gaps

### binary2strings — Rust string extraction unavailable

**Status:** Not installed (Python 3.14 has no pre-built wheel; requires Microsoft C++ Build Tools to compile from source)

**Impact:** Rust-specific UTF-8 string blob extraction is silently skipped. All other tools — static, stack, tight, and decoded strings — work normally. Only affects Rust-compiled binaries.

**Workaround in place:** `floss/language/rust/extract.py` patched to make the import conditional — FLOSS starts and runs without it.

**Future options:**
1. Install [Microsoft C++ Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/) then `pip install binary2strings`
2. Implement a pure Python fallback in `floss/language/rust/extract.py` using the existing regex extractor in `floss/strings.py` (covers ASCII/UTF-16LE, misses multi-byte UTF-8)
3. Switch to Python 3.12 or 3.13 which have pre-built wheels for `binary2strings`
