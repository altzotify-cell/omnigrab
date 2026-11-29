@echo off
setlocal
cd /d "%~dp0"
title OmniGrab Setup
echo ==== OmniGrab: install / update (run now and then) ====

where python >nul 2>&1 || (
  echo Python not found - installing...
  winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
  call :refresh
)
where python >nul 2>&1 || (
  echo Python still not found. Install it from python.org ^(tick "Add to PATH"^), then run this again.
  pause & exit /b 1
)

echo.
echo [1/3] Installing / updating yt-dlp and gallery-dl...
python -m pip install -U --disable-pip-version-check "yt-dlp[default]" gallery-dl

echo.
echo [2/3] Checking ffmpeg...
where ffmpeg >nul 2>&1
if errorlevel 1 (
  winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
  call :refresh
) else (
  winget upgrade -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements >nul 2>&1
)
where ffmpeg >nul 2>&1
if errorlevel 1 (
  echo WARNING: ffmpeg not found yet - close this window and run setup.bat again.
) else (
  echo ffmpeg OK
)

echo.
echo [3/3] All set. From now on just double-click startui.bat to open OmniGrab.
pause
exit /b

:refresh
for /f "usebackq delims=" %%a in (`powershell -nop -c "[Environment]::GetEnvironmentVariable('Path','Machine')+';'+[Environment]::GetEnvironmentVariable('Path','User')"`) do set "PATH=%%a"
exit /b
