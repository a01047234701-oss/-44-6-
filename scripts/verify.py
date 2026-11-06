# -*- coding: utf-8 -*-
"""검토서 기하·수치 검증."""
import sys, re
from docx import Document
from docx.shared import Mm
from docx.oxml.ns import qn

DOC = sys.argv[1] if len(sys.argv) > 1 else '잠원동44-6_양도세검토서_초안_20261106.docx'
d = Document(DOC)
BODY = Mm(160).twips
bad = []

def tbl_iter(doc):
    for i, t in enumerate(doc.tables):
        yield i, t

for i, t in tbl_iter(d):
    grid = t._tbl.find(qn('w:tblGrid'))
    cols = [int(g.get(qn('w:w'))) for g in grid.findall(qn('w:gridCol'))] if grid is not None else []
    tot = sum(cols)
    if cols and abs(tot - BODY) > 30:
        bad.append(f'표 {i}: gridCol 합 {tot} twips ≠ 본문폭 {BODY}')
    for ci, c in enumerate(cols):
        if c < 280:
            bad.append(f'표 {i} 열 {ci}: 폭 {c} twips (약 {c/56.7:.0f}mm) — 너무 좁습니다')
    lay = t._tbl.tblPr.find(qn('w:tblLayout'))
    if lay is None or lay.get(qn('w:type')) != 'fixed':
        bad.append(f'표 {i}: tblLayout fixed 아님')
    ncol = len(cols)
    for ri, r in enumerate(t.rows):
        tcs = r._tr.findall(qn('w:tc'))
        span = 0
        for tc in tcs:
            pr = tc.find(qn('w:tcPr'))
            gs = pr.find(qn('w:gridSpan')) if pr is not None else None
            span += int(gs.get(qn('w:val'))) if gs is not None else 1
        if span != ncol:
            bad.append(f'표 {i} 행 {ri}: gridSpan 합 {span} ≠ 열 수 {ncol}')

txt = '\n'.join(p.text for p in d.paragraphs)
for t in d.tables:
    for r in t.rows:
        for c in r.cells:
            txt += '\n' + c.text
hdr = d.sections[0].header
txt += '\n' + '\n'.join(p.text for p in hdr.paragraphs)
flat = txt.replace('−', '-')

need = [l.strip() for l in open('key_values.txt', encoding='utf-8') if l.strip()]
miss = [v for v in need if v not in flat]

imgs = len(d.inline_shapes)
print(f'표 {len(d.tables)}개 · 문단 {len(d.paragraphs)}개 · 이미지 {imgs}개')
print('기하검증:', '통과' if not bad else '실패')
for b in bad: print('   ', b)
print('핵심수치:', '전부 등장' if not miss else '누락 ' + ', '.join(miss))
# 금지어
BAN = ['특용비', '미신고', '신고를 안', '무신고']
hit = [w for w in BAN if w in flat]
print('금지어:', '없음' if not hit else '발견 ' + ', '.join(hit))
sys.exit(1 if (bad or miss or hit) else 0)
