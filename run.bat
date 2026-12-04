@echo off
REM ============================================================
REM  AuditPilot launcher — double-click to start. 100%% offline.
REM ============================================================
cd /d "%~dp0"

REM -- use venv if present, else system python
if exist ".venv\Scripts\activate.bat" call ".venv\Scripts\activate.bat"

REM -- check Ollama (optional — rules-only mode works without it)
curl -s --max-time 2 http://localhost:11434/api/tags >nul 2>&1
if errorlevel 1 (
    echo [!] Ollama is not running. AI fallback disabled - rule-based checks still work.
    echo     To enable AI: install from ollama.com, then run: ollama pull llama3.1:8b
) else (
    echo [OK] Ollama detected - local AI enabled.
)

echo Starting AuditPilot...
streamlit run app.py
pause
