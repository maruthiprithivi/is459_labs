@echo off
cd /d "%~dp0"
echo ==^> Velocity Showdown: quick start
docker compose up --build -d
if errorlevel 1 (
    echo Start failed. The lines above say why. If a port is in use, stop the weekly lab and try again.
    exit /b 1
)
echo.
echo   Dashboard   http://localhost:3001
echo   Kafka UI    http://localhost:8080
echo   ClickHouse  http://localhost:8123/play
echo   Collector   http://localhost:8000/docs
echo.
echo Open the dashboard and click Start Collection when the broker shows connected.
