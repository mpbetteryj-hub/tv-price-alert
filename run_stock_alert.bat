@echo off
REM Stock Alert System - Windows Batch File
REM Run this file to start the stock monitoring script

cd /d "%~dp0"
echo Starting Stock Alert System...
echo Press Ctrl+C to stop
python stock_alert.py
pause
