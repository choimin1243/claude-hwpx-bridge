# -*- coding: utf-8 -*-
"""JSON 명세 → 한글(hwpx) 문서. 한글 프로그램 없이 만든다.

사용:  python make_hwpx.py 명세.json 결과.hwpx
명세(JSON) 예:
{
  "수신": "내부결재",                 (선택) 넣으면 공문 머리 형식
  "제목": "2026학년도 학년 협의회 운영 계획",
  "본문": ["1. 관련: 2026학년도 교육과정 운영 계획",
          "2. 학년 협의회를 다음과 같이 운영하고자 합니다.",
          "  가. 일시: 2026. 12. 3.(목) 15:00",
          "  나. 장소: 3학년 연구실"],
  "표": {"머리": ["항목","단가","인원","금액"],
        "행": [["협의회비","15,000원","18명","270,000원"]]},   (선택, 여러 개면 "표들": [..])
  "본문2": ["3. 기타 사항은 담당자에게 문의"],                  (선택, 표 뒤 문단)
  "붙임": ["운영 계획서 1부."],                                  (선택)
  "끝": true                                                     (선택, 마지막 '끝.' 붙임)
}
"""
import json, sys
from hwpx import HwpxDocument

def main(spec_path, out_path):
    s = json.load(open(spec_path, encoding="utf-8"))
    doc = HwpxDocument.new()
    big = doc.styles.ensure_run(bold=True, size=16)
    bold = doc.styles.ensure_run(bold=True, size=11)
    normal = doc.styles.ensure_run(size=11)

    def para(text, cpr=normal, **fmt):
        doc.add_paragraph(text, char_pr_id_ref=cpr)
        idx = len(doc.paragraphs) - 1
        if fmt:
            doc.styles.apply_paragraph_format(paragraph_index=idx, **fmt)
        return idx

    if s.get("수신"):
        para(f"수신  {s['수신']}")
        if s.get("경유") is not None:
            para(f"(경유)  {s.get('경유','')}")
        para(f"제목  {s['제목']}", bold, bottom_border=True, spacing_after_pt=6)
    else:
        para(s["제목"], big, alignment="center", spacing_after_pt=12)

    for line in s.get("본문", []):
        para(line, line_spacing_percent=160)

    tables = s.get("표들") or ([s["표"]] if s.get("표") else [])
    for t in tables:
        head, rows = t.get("머리", []), t.get("행", [])
        n_rows, n_cols = len(rows) + (1 if head else 0), max(len(head), *(len(r) for r in rows)) if rows else len(head)
        tbl = doc.add_table(n_rows, n_cols, height=n_rows * 2400)
        try:
            tbl.set_treat_as_char(True)
        except Exception:
            pass
        r0 = 0
        if head:
            for c, v in enumerate(head):
                tbl.cell(0, c).text = str(v)
            r0 = 1
        for r, row in enumerate(rows):
            for c, v in enumerate(row):
                tbl.cell(r + r0, c).text = str(v)

    for line in s.get("본문2", []):
        para(line, line_spacing_percent=160)

    att = s.get("붙임") or []
    if att:
        para("")
        for i, a in enumerate(att):
            label = "붙임  " if i == 0 else "      "
            num = f"{i+1}. " if len(att) > 1 else ""
            text = label + num + a
            if s.get("끝") and i == len(att) - 1:
                text += "  끝."
            para(text)
    elif s.get("끝"):
        para("끝.", alignment="right")

    doc.save_to_path(out_path)
    # 검증: 다시 열어 글자 확인
    back = HwpxDocument.open(out_path).text.plain()
    assert s["제목"] in back, "검증 실패: 제목이 문서에 없음"
    preview = ""
    try:  # rhwp 로 1쪽을 그림으로 그려 눈으로 확인할 수 있게 한다
        import rhwp
        png = str(out_path).rsplit(".", 1)[0] + "_미리보기.png"
        open(png, "wb").write(bytes(rhwp.parse(str(out_path)).render_png(page=0)))
        preview = " 미리보기=" + png
    except Exception as e:
        preview = f" (미리보기 생략: {e.__class__.__name__})"
    print("OK", out_path, len(back), "자" + preview)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
