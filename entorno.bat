@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Frente Sonoro: preparar el entorno de desarrollo con Python 3.15
py -3.15 --version >nul 2>&1
if errorlevel 1 (echo No se encuentra Python 3.15. Instalalo desde python.org. & if not defined FRENTE_SIN_PAUSA pause & exit /b 1)
if not exist ".venv\Scripts\python.exe" py -3.15 -m venv .venv
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements-dev.txt
if errorlevel 1 (echo Fallo al instalar las dependencias. & if not defined FRENTE_SIN_PAUSA pause & exit /b 1)
echo Entorno listo.
if not defined FRENTE_SIN_PAUSA pause
