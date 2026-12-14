@echo off
title Instalador Money Midia
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar.ps1"
if errorlevel 1 (
  echo.
  echo Algo deu errado. Tire um print desta janela e mande para o Claude.
)
echo.
pause
