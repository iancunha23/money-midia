@echo off
title API Money Midia
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 api\servidor.py
) else (
  python api\servidor.py
)
pause
