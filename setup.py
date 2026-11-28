# -*- coding: utf-8 -*-
"""윈도우 설치: 가상환경·python-hwpx·스킬 복사·폴더·작업 스케줄러(1분마다) 등록."""
import os, sys, shutil, subprocess, venv
from pathlib import Path
HERE = Path(__file__).resolve().parent
HOME = Path.home()
BASE = HOME / "claude-bridge"
DL = HOME / "Downloads"
def step(m): print("▶", m, flush=True)
step(f"설치 폴더: {BASE}")
BASE.mkdir(exist_ok=True)
if not (BASE / ".venv").exists():
    step("파이썬 가상환경 만드는 중"); venv.create(BASE / ".venv", with_pip=True)
py = BASE / ".venv" / "Scripts" / "python.exe"; pyw = py.with_name("pythonw.exe")
step("python-hwpx·rhwp 설치 중 (1~2분)")
subprocess.check_call([str(py), "-m", "pip", "install", "-q", "--disable-pip-version-check", "python-hwpx==6.9.0", "rhwp-python==0.8.1"])
step("스킬 복사 → %USERPROFILE%\\.claude\\skills\\hwpx-gian")
dst = HOME / ".claude" / "skills" / "hwpx-gian"
if dst.exists(): shutil.rmtree(dst)
shutil.copytree(HERE / "skill" / "hwpx-gian", dst)
shutil.copy2(HERE / "bridge" / "watcher.py", BASE / "watcher.py")
for d in ("클로드요청", "클로드완료"): (DL / d).mkdir(parents=True, exist_ok=True)
step("작업 스케줄러 등록 (1분마다, 로그인한 동안)")
tr = f'"{pyw}" "{BASE / "watcher.py"}"'
subprocess.check_call(["schtasks", "/Create", "/F", "/SC", "MINUTE", "/MO", "1", "/TN", "ClaudeHwpxBridge", "/TR", tr])
claude = shutil.which("claude") or shutil.which("claude.cmd") or shutil.which("claude.exe")
step("hwpx 생성 시험")
spec = BASE / "test.json"
spec.write_text('{"제목":"설치 시험 문서","본문":["이 문서가 열리면 설치 성공입니다."]}', encoding="utf-8")
subprocess.check_call([str(py), str(dst / "scripts" / "make_hwpx.py"), str(spec), str(DL / "클로드완료" / "설치시험.hwpx")])
print()
print("✅ 설치 완료")
print(f"   요청 넣는 곳: {DL / '클로드요청'}  (또는 다운로드 폴더에 클로드요청_이름.txt)")
print(f"   결과 나오는 곳: {DL / '클로드완료'}")
print("   클로드코드: " + (claude or "❌ 못 찾음 → 클로드코드를 먼저 설치·로그인하세요 (claude 명령)"))
