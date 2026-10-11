@echo off
REM JARVIS AI Assistant - Silent Launcher
REM This runs JARVIS without showing a command prompt window

cd /d "%~dp0"
start "" "venv\Scripts\pythonw.exe" main.py
