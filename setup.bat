@echo off
setlocal enabledelayedexpansion

echo.
echo  ==========================================
echo   mcp-floss Setup
echo  ==========================================
echo.

REM ── 1. Locate Python ──────────────────────────────────────────────────────
for /f "delims=" %%i in ('where python 2^>nul') do (
    set PYTHON_PATH=%%i
    goto :found_python
)
echo [ERROR] Python not found on PATH.
echo         Please install Python 3.10-3.13 from https://www.python.org
echo         and make sure it is added to PATH during installation.
pause
exit /b 1
:found_python
echo [OK] Python : %PYTHON_PATH%

REM ── 2. Warn on Python 3.14+ (binary2strings has no pre-built wheel) ───────
for /f "tokens=2 delims= " %%v in ('"%PYTHON_PATH%" --version 2^>^&1') do set PY_VER=%%v
for /f "tokens=1,2 delims=." %%a in ("%PY_VER%") do (
    set PY_MAJOR=%%a
    set PY_MINOR=%%b
)
if %PY_MAJOR% GEQ 3 if %PY_MINOR% GEQ 14 (
    echo [WARN] Python %PY_VER% detected. binary2strings has no pre-built wheel
    echo        for 3.14+. Rust string extraction will be silently skipped.
    echo        All other tools work normally. See CLAUDE.md for details.
    echo.
)

REM ── 3. Locate Claude Code CLI ─────────────────────────────────────────────
where claude >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Claude Code CLI not found on PATH.
    echo         Install it from: https://claude.ai/code
    pause
    exit /b 1
)
echo [OK] Claude : found

REM ── 4. Resolve repo root (directory this script lives in) ─────────────────
set REPO_DIR=%~dp0
REM Strip trailing backslash
if "%REPO_DIR:~-1%"=="\" set REPO_DIR=%REPO_DIR:~0,-1%
echo [OK] Repo   : %REPO_DIR%
echo.

REM ── 5. Install Python dependencies ────────────────────────────────────────
echo [1/2] Installing dependencies (pip install -r requirements.txt)...
echo.
"%PYTHON_PATH%" -m pip install -r "%REPO_DIR%\requirements.txt"
if errorlevel 1 (
    echo.
    echo [ERROR] pip install failed. Check the output above for details.
    pause
    exit /b 1
)
echo.

REM ── 6. Register the MCP server with Claude Code ───────────────────────────
echo [2/2] Registering MCP server with Claude Code...
claude mcp add floss "%PYTHON_PATH%" "%REPO_DIR%\server.py"
if errorlevel 1 (
    echo.
    echo [ERROR] MCP registration failed. Check the output above for details.
    pause
    exit /b 1
)

echo.
echo  ==========================================
echo   Setup complete!
echo  ==========================================
echo.
echo  Verify the server is connected by running:
echo    claude mcp list
echo.
echo  You should see:
echo    floss: %PYTHON_PATH% %REPO_DIR%\server.py - connected
echo.
pause
