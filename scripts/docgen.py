# -*- coding: utf-8 -*-
"""PlanTax 검토서용 python-docx 헬퍼 (visual-style-and-qa.md 반영)."""
from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# ── 브랜드 팔레트 ──
OLIVE, NAVY, INK   = '667D12', '16324A', '222222'
BG1, BG2           = 'F4F6F1', 'F1F4F6'
TEAL, CLAY, WARM   = '0E6B60', 'A2542C', 'F6EAE1'
MUTED, LINE        = '5C6675', 'C6CCD6'
FONT, BODY_MM      = '맑은 고딕', 160.0          # A4 210 − 여백 25×2

def _rgb(h): return RGBColor.from_string(h)

def _el(tag, **attrs):
    e = OxmlElement(tag)
    for k, v in attrs.items(): e.set(qn('w:' + k), str(v))
    return e

# ── 문단 수준 ──
def keep_next(p):         p._p.get_or_add_pPr().append(_el('w:keepNext'))
def page_break_before(p): p._p.get_or_add_pPr().append(_el('w:pageBreakBefore'))

def set_font(run, size=10, bold=False, color=INK, font=FONT):
    run.font.name = font; run.font.size = Pt(size)
    run.font.bold = bold; run.font.color.rgb = _rgb(color)
    rPr = run._r.get_or_add_rPr(); rF = rPr.find(qn('w:rFonts'))
    if rF is None: rF = _el('w:rFonts'); rPr.insert(0, rF)
    for a in ('ascii', 'hAnsi', 'eastAsia', 'cs'): rF.set(qn('w:' + a), font)

def para(container, text='', size=10, bold=False, color=INK, align=None,
         space_before=0, space_after=4, line=1.35, keep=False, pb=False, font=FONT):
    p = container.add_paragraph()
    if align is not None: p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before); pf.space_after = Pt(space_after)
    pf.line_spacing = line
    if text: set_font(p.add_run(text), size, bold, color, font)
    if keep: keep_next(p)
    if pb: page_break_before(p)
    return p

def runs_para(container, parts, size=10, align=None, space_before=0, space_after=4,
              line=1.35, keep=False):
    """parts: [(text, bold, color), ...]"""
    p = container.add_paragraph()
    if align is not None: p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(space_before); pf.space_after = Pt(space_after); pf.line_spacing = line
    for t, b, c in parts: set_font(p.add_run(t), size, b, c)
    if keep: keep_next(p)
    return p

# ── 표 수준 ──
def shade(cell, fill):
    cell._tc.get_or_add_tcPr().append(
        _el('w:shd', val='clear', color='auto', fill=fill))

def cell_margins(cell, top=60, bottom=60, left=110, right=110):
    m = OxmlElement('w:tcMar')
    for side, v in (('top', top), ('start', left), ('bottom', bottom), ('end', right)):
        m.append(_el('w:' + side, w=v, type='dxa'))
    cell._tc.get_or_add_tcPr().append(m)

def cant_split(row):  row._tr.get_or_add_trPr().append(_el('w:cantSplit'))
def header_row(row):  row._tr.get_or_add_trPr().append(_el('w:tblHeader'))

def set_borders(table, color=LINE, sz=4, none=False):
    tblPr = table._tbl.tblPr
    for old in tblPr.findall(qn('w:tblBorders')): tblPr.remove(old)
    b = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        b.append(_el('w:' + edge, val='none', sz=0) if none
                 else _el('w:' + edge, val='single', sz=sz, color=color, space=0))
    tblPr.append(b)

def _fill_cell(cell, text, size, bold, color, align, fill):
    cell.text = ''
    lines = str(text).split('\n')
    for i, ln in enumerate(lines):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(0); pf.space_after = Pt(0 if i == len(lines)-1 else 2)
        pf.line_spacing = 1.25
        p.alignment = align
        if ln: set_font(p.add_run(ln), size, bold, color)
    cell_margins(cell)
    if fill: shade(cell, fill)

NUM = lambda s: bool(__import__('re').fullmatch(r'[\d,().%~\-+원 ]*\d[\d,().%~\-+원 ]*', str(s)))

def fix_grid(t, widths_mm):
    """python-docx 는 tblGrid 를 균등폭으로 두므로 직접 써 준다.
    LibreOffice·워드 모두 레이아웃에 gridCol 을 쓰기 때문에 이게 없으면 폭 지정이 무시된다."""
    tbl = t._tbl
    grid = tbl.find(qn('w:tblGrid'))
    if grid is None:
        grid = OxmlElement('w:tblGrid'); tbl.insert(1, grid)
    for gc in list(grid): grid.remove(gc)
    for w in widths_mm:
        grid.append(_el('w:gridCol', w=int(Mm(w).twips)))
    tblPr = tbl.tblPr
    for tag in ('w:tblLayout', 'w:tblW'):
        for old in tblPr.findall(qn(tag)): tblPr.remove(old)
    tblPr.append(_el('w:tblW', w=int(Mm(sum(widths_mm)).twips), type='dxa'))
    tblPr.append(_el('w:tblLayout', type='fixed'))

def table(doc, widths_mm, rows, header=None, size=8.5, head_fill=OLIVE, zebra=None):
    """rows: 각 행은 문자열 또는 {'t','b','c','fill','al'} 의 리스트."""
    ncol = len(widths_mm)
    t = doc.add_table(rows=0, cols=ncol)
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    t.autofit = False
    fix_grid(t, widths_mm)
    set_borders(t)
    if header:
        r = t.add_row(); cant_split(r); header_row(r)
        for i, h in enumerate(header):
            c = r.cells[i]; c.width = Mm(widths_mm[i])
            _fill_cell(c, h, size, True, 'FFFFFF', AL.CENTER, head_fill)
    for ri, row in enumerate(rows):
        r = t.add_row(); cant_split(r)
        col = 0
        for spec in row:
            d = spec if isinstance(spec, dict) else {'t': spec}
            span = d.get('span', 1)
            c = r.cells[col]
            if span > 1:
                c = c.merge(r.cells[col + span - 1])
            c.width = Mm(sum(widths_mm[col:col+span]))
            txt = d.get('t', '')
            al = d.get('al') or (AL.RIGHT if NUM(str(txt).split('\n')[0]) else AL.LEFT)
            fill = d.get('fill') or (zebra if zebra and ri % 2 == 1 else None)
            _fill_cell(c, txt, d.get('size', size), d.get('b', False),
                       d.get('c', INK), al, fill)
            col += span
    return t

def box(doc, title, items, tone='teal', size=9.5):
    """1칸 표 강조밴드. items: 문자열 또는 (소제목, 내용)."""
    fill, acc = (BG1, OLIVE) if tone == 'teal' else (WARM, CLAY)
    if tone == 'navy': fill, acc = BG2, NAVY
    gap = para(doc, '', size=1, space_after=0, line=1.0)      # 표끼리 병합 방지
    t = doc.add_table(rows=1, cols=1); t.autofit = False
    fix_grid(t, [BODY_MM])
    set_borders(t, none=True)
    c = t.rows[0].cells[0]; c.width = Mm(BODY_MM)
    if len(items) < 5: cant_split(t.rows[0])
    shade(c, fill)
    cell_margins(c, top=130, bottom=130, left=170, right=170)
    c.text = ''
    first = c.paragraphs[0]
    first.paragraph_format.space_after = Pt(4); first.paragraph_format.line_spacing = 1.3
    set_font(first.add_run(title), size + 1.5, True, acc)
    for i, it in enumerate(items):
        p = c.add_paragraph()
        p.paragraph_format.space_after = Pt(0 if i == len(items)-1 else 4)
        p.paragraph_format.line_spacing = 1.35
        if isinstance(it, (tuple, list)):
            set_font(p.add_run(it[0] + '   '), size - 0.5, True, INK)
            set_font(p.add_run(it[1]), size, False, INK)
        else:
            set_font(p.add_run(it), size, False, INK)
    para(doc, '', size=1, space_after=0, line=1.0)
    return t

def h1(doc, text, pb=True):
    p = para(doc, text, size=15, bold=True, color=NAVY,
             space_before=0 if pb else 14, space_after=7, keep=True, pb=pb)
    pPr = p._p.get_or_add_pPr(); b = OxmlElement('w:pBdr')
    b.append(_el('w:bottom', val='single', sz=10, color=OLIVE, space=4))
    pPr.append(b)
    return p

def h2(doc, text):
    return para(doc, text, size=11.5, bold=True, color=OLIVE,
                space_before=11, space_after=4, keep=True)

def cap(doc, text):
    return para(doc, text, size=8, color=MUTED, space_after=3, keep=True)

def note(doc, text):
    return para(doc, text, size=8, color=MUTED, space_before=3, space_after=8, line=1.3)

def hr(doc):
    p = doc.add_paragraph(); p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(6)
    pPr = p._p.get_or_add_pPr(); b = OxmlElement('w:pBdr')
    b.append(_el('w:bottom', val='single', sz=6, color=LINE, space=1)); pPr.append(b)
    return p

def setup(doc, header_text, logo=None, first_page_header=False):
    from docx.enum.text import WD_TAB_ALIGNMENT
    s = doc.sections[0]
    s.different_first_page_header_footer = not first_page_header
    s.page_width, s.page_height = Mm(210), Mm(297)
    s.top_margin = Mm(28); s.bottom_margin = Mm(25)
    s.left_margin = s.right_margin = Mm(25)
    s.header_distance = s.footer_distance = Mm(12)
    hp = s.header.paragraphs[0]; hp.text = ''
    hp.alignment = AL.LEFT
    hp.paragraph_format.tab_stops.add_tab_stop(Mm(BODY_MM), WD_TAB_ALIGNMENT.RIGHT)
    set_font(hp.add_run(header_text), 7.5, False, MUTED)
    if logo:
        set_font(hp.add_run('\t'), 7.5, False, MUTED)
        hp.add_run().add_picture(logo, width=Mm(16))
    pPr = hp._p.get_or_add_pPr(); b = OxmlElement('w:pBdr')
    b.append(_el('w:bottom', val='single', sz=4, color=LINE, space=3)); pPr.append(b)
    fp = s.footer.paragraphs[0]; fp.text = ''; fp.alignment = AL.CENTER
    r = fp.add_run(); set_font(r, 8, False, MUTED)
    fld = OxmlElement('w:fldSimple'); fld.set(qn('w:instr'), 'PAGE')
    fp._p.append(fld)
    ffp = s.first_page_footer.paragraphs[0]; ffp.text = ''; ffp.alignment = AL.CENTER
    r2 = ffp.add_run(); set_font(r2, 8, False, MUTED)
    fld2 = OxmlElement('w:fldSimple'); fld2.set(qn('w:instr'), 'PAGE')
    ffp._p.append(fld2)
    return s
