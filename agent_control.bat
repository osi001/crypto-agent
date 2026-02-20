@echo off
REM Crypto Trench Researcher - Control Panel
REM Usage: agent_control.bat [command]
REM Commands: status, start, stop, run, review, logs

cd /d "C:\Users\Public\crypto-agent"

if "%1"=="" goto menu
if "%1"=="status" goto status
if "%1"=="start" goto start
if "%1"=="stop" goto stop
if "%1"=="run" goto run
if "%1"=="review" goto review
if "%1"=="logs" goto logs
goto menu

:menu
echo.
echo  ===================================
echo   Crypto Trench Researcher Control
echo  ===================================
echo.
echo   1. Status  - Check if scheduler is running
echo   2. Start   - Enable the scheduled task
echo   3. Stop    - Disable the scheduled task
echo   4. Run     - Run one cycle right now
echo   5. Review  - Open manual review queue
echo   6. Logs    - View recent logs
echo.
set /p choice="Choose (1-6): "
if "%choice%"=="1" goto status
if "%choice%"=="2" goto start
if "%choice%"=="3" goto stop
if "%choice%"=="4" goto run
if "%choice%"=="5" goto review
if "%choice%"=="6" goto logs
goto menu

:status
echo.
echo Checking scheduler status...
powershell -Command "Get-ScheduledTask -TaskName 'CryptoTrenchResearcher' -ErrorAction SilentlyContinue | Select-Object TaskName,State | Format-Table -AutoSize"
echo.
echo Posts today:
"C:\Program Files\Python313\python.exe" -c "import sys; sys.path.insert(0,'.'); from approval_queue import init_db, get_posts_today; init_db(); print(f'  Posted today: {get_posts_today()}/10')"
echo.
echo Pending in queue:
"C:\Program Files\Python313\python.exe" -c "import sys,sqlite3; sys.path.insert(0,'.'); conn=sqlite3.connect('crypto_agent.db'); c=conn.cursor(); c.execute('SELECT COUNT(*) FROM queue WHERE status=\"pending\"'); print(f'  Pending: {c.fetchone()[0]}'); conn.close()"
goto end

:start
echo Enabling scheduler...
powershell -Command "Enable-ScheduledTask -TaskName 'CryptoTrenchResearcher'"
echo Done! Agent will run every 30 minutes.
goto end

:stop
echo Disabling scheduler...
powershell -Command "Disable-ScheduledTask -TaskName 'CryptoTrenchResearcher'"
echo Done! Agent is paused.
goto end

:run
echo Running one cycle now...
"C:\Program Files\Python313\python.exe" main.py --once
goto end

:review
echo Opening manual review...
"C:\Program Files\Python313\python.exe" review.py
goto end

:logs
echo.
echo === Recent Logs ===
if exist "logs\scheduler.log" (
    powershell -Command "Get-Content 'logs\scheduler.log' -Tail 50"
) else (
    echo No scheduler logs yet.
)
goto end

:end
echo.
pause
