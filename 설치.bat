@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === 클로드 hwpx 브리지 설치 ===
where py >nul 2>nul && (py -3 setup.py & goto end)
where python >nul 2>nul && (python setup.py & goto end)
echo [!] 파이썬이 없습니다. https://www.python.org/downloads/ 에서 설치할 때 "Add python.exe to PATH" 를 꼭 체크하세요.
:end
pause
