@echo off
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py) || (set PY=python)
%PY% -m pip install -r requirements.txt pyinstaller || goto :fail
%PY% -m PyInstaller --noconfirm --clean --windowed --name CloudFlow --paths core --hidden-import env --hidden-import baselines --hidden-import dqn --hidden-import webview --add-data "static;static" --add-data "core\dqn_weights.pkl;core" app.py || goto :fail
echo.
echo BUILD OK:  dist\CloudFlow\CloudFlow.exe
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Desktop')+'\CloudFlow.lnk');$s.TargetPath=(Resolve-Path 'dist\CloudFlow\CloudFlow.exe').Path;$s.WorkingDirectory=(Resolve-Path 'dist\CloudFlow').Path;$s.Save()"
echo Desktop shortcut created.
pause
exit /b 0
:fail
echo BUILD FAILED - copy the messages above and send them to me.
pause
exit /b 1
