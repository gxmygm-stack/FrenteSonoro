@echo off
chcp 65001 >nul
cd /d "%~dp0"
".venv\Scripts\python.exe" -m pytest pruebas -q -p no:cacheprovider %*
if not defined FRENTE_SIN_PAUSA pause
