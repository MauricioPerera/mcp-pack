@echo off
setlocal
cd /d "%~dp0"
python publish.py
if errorlevel 1 echo No se pudo lanzar la conversion. Revisa el mensaje anterior.
pause
