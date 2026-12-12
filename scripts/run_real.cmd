@echo off
rem Експеримент ЛР 1 з Gemini однією командою (потрібен GEMINI_API_KEY у manual-agent\.env і adk-agent\.env)
cd /d "%~dp0\.."
uv run --project manual-agent python scripts\run_real.py %*
