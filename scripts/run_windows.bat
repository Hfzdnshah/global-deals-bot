@echo off
REM Optional: run the bot from your Windows PC instead of (or as well as) GitHub Actions.
REM Task Scheduler: Action = Start a program -> this .bat file, Trigger = Daily 8:00 AM.
cd /d "%~dp0.."
if not exist .venv ( python -m venv .venv && .venv\Scripts\pip install -r requirements.txt )
.venv\Scripts\python -m src.main >> run_log.txt 2>&1
