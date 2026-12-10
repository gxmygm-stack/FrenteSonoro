@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo Frente Sonoro: publicar la version compilada en el servidor
".venv\Scripts\python.exe" herramientas\publicar.py %*
if errorlevel 1 (echo No se ha publicado. & if not defined FRENTE_SIN_PAUSA pause & exit /b 1)
if not defined FRENTE_SIN_PAUSA pause
