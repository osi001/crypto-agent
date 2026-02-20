@echo off
REM Crypto Trench Researcher - Task Scheduler Runner
REM This batch file is called by Windows Task Scheduler every 30 minutes

cd /d "C:\Users\Public\crypto-agent"

REM Run a single research cycle
"C:\Program Files\Python313\python.exe" main.py --once >> "C:\Users\Public\crypto-agent\logs\scheduler.log" 2>&1
