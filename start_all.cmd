@echo off
REM =====================================================================
REM Start the whole local stack with one command:
REM   MySQL (3306) -> FastAPI (8000) -> open the browser
REM
REM Each service runs in its own window, so its log stays readable.
REM Close that window (or press Ctrl+C in it) to stop the service.
REM
REM NOTE: keep this file ASCII-only with CRLF line endings.
REM =====================================================================

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start_all.ps1"

if errorlevel 1 (
    echo.
    echo [FAILED] See the message above.
    pause
)
