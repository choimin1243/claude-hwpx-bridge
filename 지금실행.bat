@echo off
chcp 65001 >nul
"%USERPROFILE%\claude-bridge\.venv\Scripts\python.exe" "%USERPROFILE%\claude-bridge\watcher.py"
type "%USERPROFILE%\claude-bridge\bridge.log" 2>nul
pause
