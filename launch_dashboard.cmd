@echo off
setlocal
cd /d "%~dp0"
echo Selangor Grid Flood Exposure Monitor
echo Open http://127.0.0.1:8765 in your browser.
echo This serves the saved real-data snapshot. Close this window to stop.
py -3 -m http.server 8765 --bind 127.0.0.1 --directory web
pause
