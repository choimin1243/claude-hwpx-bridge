# -*- coding: utf-8 -*-
"""클로드 hwpx 브리지 — 요청 파일을 보고 클로드코드가 한글 파일을 만든다.
작업 스케줄러가 1분마다 실행한다. 할 일이 없으면 바로 끝난다(클로드 사용량 0).

요청 넣는 곳(둘 중 아무 곳):
  다운로드\\클로드요청\\아무이름.txt
  다운로드\\클로드요청_아무이름.txt
결과 나오는 곳:  다운로드\\클로드완료\\<요청이름>\\*.hwpx  (+ 결과.txt)
읽기:  다운로드\\클로드요청\\ 에 .hwp/.hwpx 를 넣으면 → 요약.txt (같은 이름 .txt 를 같이 넣으면 추가 지시)
"""
import os, sys, time, shutil, subprocess, datetime
from pathlib import Path

HOME = Path.home()
BASE = Path(os.environ.get("CLAUDE_BRIDGE_HOME", HOME / "claude-bridge"))
DL = Path(os.environ.get("CLAUDE_BRIDGE_DOWNLOADS", HOME / "Downloads"))
REQ_DIR, OUT_DIR = DL / "클로드요청", DL / "클로드완료"
SKILL = HOME / ".claude" / "skills" / "hwpx-gian"
LOG, LOCK = BASE / "bridge.log", BASE / "bridge.lock"
PY = Path(sys.executable).with_name("python.exe" if os.name == "nt" else "python")

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S} {msg}\n")

def find_claude():
    for name in ("claude.exe", "claude.cmd", "claude"):
        p = shutil.which(name)
        if p: return p
    for p in [HOME / ".local" / "bin" / "claude.exe", HOME / "AppData/Roaming/npm/claude.cmd",
              HOME / ".npm-global/bin/claude", HOME / ".local/bin/claude"]:
        if p.exists(): return str(p)
    return None

def requests():
    items = []
    if REQ_DIR.exists(): items += [p for p in REQ_DIR.iterdir() if p.suffix.lower() in (".txt", ".hwp", ".hwpx")]
    if DL.exists(): items += [p for p in DL.glob("클로드요청_*.txt")]
    # 다운로드 중인 파일은 건너뜀(10초 이상 안 바뀐 것만)
    ok = []
    for p in items:
        age = time.time() - p.stat().st_mtime
        if p.suffix.lower() in (".hwp", ".hwpx"):
            if p.with_suffix(".txt").exists(): continue        # 짝 txt 가 있으면 txt 쪽에서 처리(양식 모드)
            if age < 60: continue                              # 짝 txt 가 곧 올 수 있으니 1분 기다림
        elif age < 10: continue
        ok.append(p)
    return sorted(ok, key=lambda p: p.stat().st_mtime)

def read_text(p):
    for enc in ("utf-8-sig", "cp949"):
        try: return p.read_text(encoding=enc)
        except UnicodeDecodeError: pass
    return p.read_bytes().decode("utf-8", "replace")

def handle(req, claude):
    stem = req.stem.replace("클로드요청_", "")[:40] or "요청"
    work = OUT_DIR / f"{datetime.datetime.now():%m%d-%H%M}_{stem}"
    work.mkdir(parents=True, exist_ok=True)
    is_doc = req.suffix.lower() in (".hwp", ".hwpx"); tpl = None
    if is_doc:
        dst = work / req.name; shutil.move(str(req), dst)
        side = req.with_suffix(".txt")  # 같은 이름 .txt 가 있으면 추가 지시로 사용
        extra = read_text(side) if side.exists() else ""
        if side.exists(): shutil.move(str(side), work / "요청.txt")
    else:
        text = read_text(req)
        tpl = next((req.with_suffix(e) for e in (".hwpx", ".hwp") if req.with_suffix(e).exists()), None)
        if tpl is None:
            for line in text.splitlines():
                if line.strip().startswith("양식:"):
                    cand = Path(line.split(":", 1)[1].strip().strip('"'))
                    for c in (cand, req.parent / cand.name, DL / cand.name):
                        if c.exists(): tpl = c; break
        shutil.move(str(req), work / "요청.txt")
        if tpl is not None:
            tdst = work / ("양식" + tpl.suffix.lower()); shutil.copy2(tpl, tdst)
            if tpl.parent in (REQ_DIR, DL): tpl.unlink()
    (work / "처리중.txt").write_text("클로드가 한글 파일을 만드는 중입니다. 1~3분 기다려 주세요.", encoding="utf-8")
    if is_doc:
        prompt = f"""한글 문서 '{dst.name}' 를 읽고 정리해라.
1. 실행: python "{SKILL / 'scripts' / 'read_hwp.py'}" "{dst.name}" 읽기
2. 읽기/본문.txt 를 읽고, 필요하면 읽기/쪽_N.png 를 Read 로 열어 표·서식을 확인한다.
3. 현재 폴더에 '요약.txt' 를 쓴다(UTF-8): 
   - 한 줄 요약
   - 기한(날짜·시각) / 제출물 / 대상 / 담당·문의 / 해야 할 일(체크리스트)
   - 빈칸으로 남은 양식 칸 목록(있으면)
   없는 항목은 '없음'. 지어내지 말 것.
{('[추가 지시]' + chr(10) + extra) if extra else ''}
"""
    elif tpl is not None:
        prompt = f"""양식 파일 '{tdst.name}' 를 '틀'로 그대로 두고, 아래 요청대로 내용만 바꾼 새 한글 문서(hwpx)를 만들어라.
스킬 설명서: {SKILL / 'SKILL.md'} 의 '양식 모드' 절차를 먼저 읽고 그대로 따른다.
1. python "{SKILL / 'scripts' / 'read_hwp.py'}" "{tdst.name}" 양식읽기  → 양식읽기/본문.txt, 쪽_N.png 확인
2. 가정통신문 작성 가이드대로 새 글을 쓰고, 채우기.json 작성 → python "{SKILL / 'scripts' / 'fill_template.py'}" 채우기.json
3. *_미리보기N.png 를 Read 로 열어 넘침·빈 공간·옛 내용 남음을 검사하고 고칠 것이 있으면 다시 실행(최대 3번)
결과 파일 이름은 요청에 맞는 짧은 한국어 제목 .hwpx. 현재 폴더({work})에 만든다.

[요청]
{text}
"""
    else:
        prompt = f"""아래 요청으로 한글(hwpx) 문서를 만들어라.
스킬 설명서: {SKILL / 'SKILL.md'} 를 먼저 읽고 그대로 따른다.
생성 스크립트: {SKILL / 'scripts' / 'make_hwpx.py'}
명세.json 과 결과 .hwpx 는 현재 폴더({work})에 만든다. python 명령은 python-hwpx 가 깔린 파이썬이다.
요청이 여러 문서를 원하면 각각 만든다.

[요청]
{text}
"""
    env = dict(os.environ)
    env["PATH"] = str(PY.parent) + os.pathsep + env.get("PATH", "")
    cmd = [claude, "-p", "--permission-mode", "acceptEdits",
           "--allowedTools", "Read", "Write", "Edit", "Glob", "Bash(python:*)", "Bash(python.exe:*)", "Bash(ls:*)", "Bash(dir:*)"]
    log(f"시작 {work.name}")
    try:
        r = subprocess.run(cmd, input=prompt, cwd=work, env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=900,
                           creationflags=0x08000000 if os.name == "nt" else 0)
        out = (r.stdout or "") + ("\n[오류]\n" + r.stderr if r.returncode else "")
    except subprocess.TimeoutExpired:
        out = "시간 초과(15분)"
    (work / "처리중.txt").unlink(missing_ok=True)
    files = sorted(p for p in work.glob("*.hwpx") if not (is_doc and p.name == dst.name) and not p.name.startswith("양식"))
    if is_doc:
        files = [work / "요약.txt"] if (work / "요약.txt").exists() else []
    status = "완료" if files else "실패"
    (work / "결과.txt").write_text(f"{status}\n" + "\n".join(f.name for f in files) + "\n\n" + out.strip()[-3000:], encoding="utf-8")
    log(f"{status} {work.name} {[f.name for f in files]}")

def main():
    BASE.mkdir(parents=True, exist_ok=True); REQ_DIR.mkdir(parents=True, exist_ok=True); OUT_DIR.mkdir(parents=True, exist_ok=True)
    reqs = requests()
    if not reqs: return
    if LOCK.exists() and time.time() - LOCK.stat().st_mtime < 1800: return
    LOCK.write_text(str(os.getpid()))
    try:
        claude = find_claude()
        if not claude:
            log("오류: claude 명령을 못 찾음"); return
        for req in reqs:
            try: handle(req, claude)
            except Exception as e: log(f"오류 {req.name}: {e!r}")
    finally:
        LOCK.unlink(missing_ok=True)

if __name__ == "__main__":
    main()
