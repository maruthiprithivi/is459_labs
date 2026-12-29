@echo off
cd /d "%~dp0"
echo ==^> Velocity Showdown: cleanup
echo This stops the lab and DELETES all collected events.
set "confirm="
set /p confirm="Continue? [y/N] "
if /i not "%confirm%"=="y" (
    echo Cancelled.
    exit /b 0
)
docker compose down --volumes --remove-orphans --rmi local
echo Done. Run quickstart.bat to start fresh.
