@echo off
chcp 65001 >nul
schtasks /Delete /F /TN ClaudeHwpxBridge
echo 자동 실행을 껐습니다. (%%USERPROFILE%%\claude-bridge 폴더는 직접 지워도 됩니다)
pause
