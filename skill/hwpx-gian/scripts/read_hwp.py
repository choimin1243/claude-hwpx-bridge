# -*- coding: utf-8 -*-
"""hwp/hwpx 읽기: 글자를 뽑고 쪽마다 그림(PNG)을 만든다. 한글 프로그램 불필요.
사용:  python read_hwp.py 문서.hwp [출력폴더]
출력:  <출력폴더>/본문.txt, <출력폴더>/쪽_1.png ...
"""
import sys
from pathlib import Path
import rhwp

src = Path(sys.argv[1]); out = Path(sys.argv[2]) if len(sys.argv) > 2 else src.parent
out.mkdir(parents=True, exist_ok=True)
doc = rhwp.parse(str(src))
text = doc.extract_text()
(out / "본문.txt").write_text(text, encoding="utf-8")
n = doc.page_count() if callable(doc.page_count) else doc.page_count
for i in range(min(n, 10)):
    (out / f"쪽_{i+1}.png").write_bytes(bytes(doc.render_png(page=i)))
print(f"OK {src.name}: {n}쪽, {len(text)}자 → {out/'본문.txt'}" + (" (그림은 앞 10쪽만)" if n > 10 else ""))
