@echo off
cd /d "%~dp0"
title CloudFlow
where py >nul 2>nul && (set PY=py) || (set PY=python)
%PY% -c "import numpy,flask,webview" >nul 2>nul
if errorlevel 1 (
  echo Installing required packages ^(first run only, needs internet^)...
  %PY% -m pip install -r requirements.txt
  if errorlevel 1 ( echo. & echo Package install failed. See README.md ^(Troubleshooting^). & pause & exit /b 1 )
)
start "" /B %PY% app.py
exit
