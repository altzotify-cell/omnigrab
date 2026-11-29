@echo off
setlocal
set "HERE=%~dp0"
echo Creating OmniGrab shortcut on your Desktop...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$d=[Environment]::GetFolderPath('Desktop'); $s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'OmniGrab.lnk')); $s.TargetPath=(Join-Path $env:HERE 'startui.bat'); $s.WorkingDirectory=$env:HERE; $s.IconLocation=((Join-Path $env:HERE 'omnigrab.ico')+',0'); $s.WindowStyle=7; $s.Description='OmniGrab Studio'; $s.Save()"
if errorlevel 1 (
  echo Something went wrong. Right-click startui.bat ^> Send to ^> Desktop ^(create shortcut^) instead.
) else (
  echo Done! Look for "OmniGrab" on your Desktop.
  echo It starts minimized - close its taskbar window to stop the server.
)
if /i not "%~1"=="silent" pause
