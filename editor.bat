@echo off
chcp 65001 >nul
rem Editor de contenidos de Frente Sonoro: abre y guarda los datos del juego, protegidos o legibles.
cd /d "%~dp0"
if exist ".venv\Scripts\pythonw.exe" (
	start "" ".venv\Scripts\pythonw.exe" editor.py %*
	exit /b 0
)
if exist ".venv\Scripts\python.exe" (
	".venv\Scripts\python.exe" editor.py %*
	exit /b %errorlevel%
)
echo No se encuentra el entorno virtual .venv. Créalo e instala wxPython antes de abrir el editor.
pause
exit /b 1
