# -*- coding: utf-8 -*-
"""양식(hwp/hwpx)을 '틀'로 두고 글자만 바꿔 새 hwpx 를 만든다. 서식·표·로고는 그대로.

사용:  python fill_template.py 채우기.json
채우기.json 예:
{
  "양식": "붙임_가정통신문.hwp",          # 원본 양식 파일
  "결과": "학예회_가정통신문.hwpx",
  "지울문단": [2],                          # (선택) 맨 바깥 문단 번호 — 2쪽 신청서 같은 통째 삭제
  "바꾸기": [["원본 문장 그대로", "새 문장"], ...],   # 원본 글자(본문.txt 에서 복사)를 새 글자로
  "표": [{"찾기": "반", "행": [["영역","약속"],["안전","물가 가지 않기"]]}]  # (선택) 첫 칸 글자로 표 찾아 칸 채우기
}
규칙: '바꾸기'의 원본 문장은 read_hwp.py 가 뽑은 본문.txt 의 한 줄(또는 그 일부)을 그대로 복사한다.
"""
import json, sys, warnings
warnings.filterwarnings("ignore")
from hwpx import HwpxDocument as D

def all_tables(tables):
    for t in tables:
        yield t
        for r in range(t.row_count):
            for c in range(t.column_count):
                try: cell = t.cell(r, c)
                except Exception: continue
                yield from all_tables(cell.tables)

def all_paras(doc):
    for p in doc.paragraphs: yield p
    for t in all_tables(doc.tables):
        for r in range(t.row_count):
            for c in range(t.column_count):
                try: cell = t.cell(r, c)
                except Exception: continue
                for p in cell.paragraphs: yield p

def swap(p, a, b):
    runs = [x for x in p.runs if (x.text or "")]
    for x in runs:
        if a in x.text:
            x.text = x.text.replace(a, b); return True
    full = "".join(x.text for x in runs)
    if not runs or a not in full: return False
    runs[0].text = full.replace(a, b)
    for x in runs[1:]: x.text = ""
    return True

def main(spec_path):
    s = json.load(open(spec_path, encoding="utf-8"))
    d = D.open(s["양식"])
    for i in sorted(s.get("지울문단", []), reverse=True):
        d.remove_paragraph(i)
    miss = []
    for a, b in s.get("바꾸기", []):
        if not any(swap(p, a, b) for p in all_paras(d) if a in (p.text or "")):
            miss.append(a)
    for spec in s.get("표", []):
        key = spec["찾기"]; rows = spec["행"]
        tgt = next((t for t in all_tables(d.tables)
                    if t.row_count and t.column_count and key in (t.cell(0, 0).text or "")), None)
        if tgt is None: miss.append(f"표:{key}"); continue
        for r, row in enumerate(rows[:tgt.row_count]):
            for c, v in enumerate(row[:tgt.column_count]):
                tgt.cell(r, c).text = str(v)
        for r in range(len(rows), tgt.row_count):      # 남는 행은 비움
            for c in range(tgt.column_count):
                tgt.cell(r, c).text = ""
    d.save_to_path(s["결과"])
    pv = ""
    try:
        import rhwp
        doc = rhwp.parse(s["결과"]); n = doc.page_count if not callable(doc.page_count) else doc.page_count()
        for i in range(min(n, 3)):
            png = s["결과"].rsplit(".", 1)[0] + f"_미리보기{i+1}.png"
            open(png, "wb").write(bytes(doc.render_png(page=i)))
        pv = f" 쪽수={n} 미리보기=*_미리보기N.png"
    except Exception as e:
        pv = f" (미리보기 생략 {e.__class__.__name__})"
    print("OK", s["결과"], pv)
    if miss: print("못찾음:", miss)

if __name__ == "__main__":
    main(sys.argv[1])
