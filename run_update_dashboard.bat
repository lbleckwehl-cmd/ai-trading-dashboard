@echo off
REM Startet das PowerShell-Update-Skript mit gelockerten Richtlinien
powershell -ExecutionPolicy Bypass -File "%~dp0update_dashboard.ps1"
pause
