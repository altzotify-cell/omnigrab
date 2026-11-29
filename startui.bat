@echo off
cd /d "%~dp0"
title OmniGrab Studio (close this window to stop)
python server.py
if errorlevel 1 pause
