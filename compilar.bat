@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call entorno.bat
".venv\Scripts\python.exe" herramientas\compilar.py %*
if errorlevel 1 (echo La compilacion ha fallado. & pause & exit /b 1)
echo Compilado en dist\FrenteSonoro
if not defined FRENTE_SIN_PAUSA pause
