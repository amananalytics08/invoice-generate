@echo off
cd /d "%~dp0"
python "invoice generate.py"
echo.
pause
