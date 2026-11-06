# -*- coding: utf-8 -*-
"""공통시간축 타임라인 → timeline.png (결정적 렌더링).

본문 폭 160mm 에 넣었을 때 본문 글자가 7pt 안팎이 되도록 전체를 키웠다.
사건이 없는 구간은 압축하고 축 위에만 단절표시를 넣는다. 라벨 폭은 실제 글꼴로
재어 상자를 만들고, 가까운 마커는 단을 나눠 겹치지 않게 한다.
"""
import pymupdf, datetime as dt

FR = '/usr/share/fonts/truetype/nanum/NanumGothic.ttf'
FB = '/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf'
fr, fb = pymupdf.Font(fontfile=FR), pymupdf.Font(fontfile=FB)
OLIVE, NAVY, TEAL, CLAY, MUTED, LINE, INK = (
    (0.40,0.49,0.07), (0.09,0.20,0.29), (0.05,0.42,0.38),
    (0.64,0.33,0.17), (0.36,0.40,0.46), (0.80,0.82,0.86), (0.13,0.13,0.13))

S  = 1.95                       # 전체 배율
Z  = lambda v: v * S
W  = 2000
H  = int(Z(700))
d  = lambda s: dt.date(*map(int, s.split('.')))

AX0, AX1 = 320, 1940            # 축 양끝
LBL_R    = 290                  # 레인 이름이 끝나는 x
SEGS = [(d('2020.9.1'),  d('2021.8.1'),   AX0,  540),
        (d('2023.12.1'), d('2025.4.1'),   610,  880),
        (d('2026.1.1'),  d('2027.4.1'),   950, AX1)]
BREAKS = [(540, 610), (880, 950)]
def X(day):
    for a, b, x0, x1 in SEGS:
        if a <= day <= b: return x0 + (x1-x0) * ((day-a).days / (b-a).days)
    return SEGS[0][2]

LANES = [('규제 · 법령', Z(150), NAVY), ('물건 · 거래', Z(300), OLIVE), ('거주 · 임대', Z(440), TEAL)]
AX = Z(570)
EV = [
 (0,'2024.1.1','주택 구조요건 시행','소법 §88 7호 · 소령 §152의4', NAVY,  1),
 (0,'2025.2.28','소령 §154① 개정','용도변경 시 계약일 기준',       NAVY,  0),
 (0,'2026.1.15','상속주택 특례 만료','소령 §167의3',                MUTED, 1),
 (0,'2026.5.9','다주택 중과 부활','조정대상지역 주택',              CLAY,  0),
 (1,'2021.1.15','상속개시','취득일 · 공동상속주택 판정',            OLIVE, 1),
 (1,'2026.6.15','매매계약 50억','비과세 판정일',                    OLIVE, 0),
 (1,'2026.10.31','명도 기한','특약 제12조 (4)',                     CLAY,  0),
 (1,'2026.12.8','잔금 (권장)','양도일 · 중과 판정일',               OLIVE, 1),
 (1,'2027.2.28','신고기한','잔금 12.08. 기준',                      MUTED, 0),
 (2,'2021.6.23','김현수님 전입','장특 거주기간 기산',               TEAL,  0),
]
BANDS = [(2, '2021.6.23', '2026.12.8', TEAL, '거주 계속 (5년 5개월)')]

doc = pymupdf.open(); pg = doc.new_page(width=W, height=H)
pg.draw_rect(pymupdf.Rect(0, 0, W, H), color=None, fill=(1, 1, 1))

def tw(s, size, bold=False): return (fb if bold else fr).text_length(s, fontsize=size)
def put(x, y, s, size, col, bold=False, w=400, align=1):
    pg.insert_textbox(pymupdf.Rect(x-w/2, y, x+w/2, y+size*1.7), s, fontsize=size,
                      fontfile=(FB if bold else FR), fontname=('nb' if bold else 'nr'),
                      color=col, align=align)

for name, y, col in LANES:
    pg.draw_line(pymupdf.Point(AX0, y), pymupdf.Point(AX1, y), color=LINE, width=Z(1.4))
    pg.insert_textbox(pymupdf.Rect(0, y-Z(16), LBL_R, y+Z(16)), name, fontsize=Z(16.5),
                      fontfile=FB, fontname='nb', color=col, align=2)

# 단절구간은 지우고, 단절표시는 각 레인선과 축 위에만 짧게 긋는다
for x0, x1 in BREAKS:
    pg.draw_rect(pymupdf.Rect(x0+4, Z(40), x1-4, AX+Z(4)), color=None, fill=(1,1,1))
for x0, x1 in BREAKS:
    for yy in [l[1] for l in LANES] + [AX]:
        for xb in (x0+Z(16), x0+Z(26)):
            pg.draw_line(pymupdf.Point(xb-Z(7), yy+Z(10)), pymupdf.Point(xb+Z(7), yy-Z(10)),
                         color=MUTED, width=Z(1.6))

for lane, a, b, col, lbl in BANDS:
    y = LANES[lane][1]
    pg.draw_rect(pymupdf.Rect(X(d(a)), y-Z(8), X(d(b)), y+Z(8)), color=None, fill=col, fill_opacity=0.16)
    put((X(d(a))+X(d(b)))/2, y+Z(13), lbl, Z(12.5), col, w=Z(500))

# 라벨 배치: 상자와 보조설명을 하나의 사각형으로 보고 레인 구분 없이 전역 충돌검사
items = []
for lane, day, label, sub, col, up in EV:
    x, y = X(d(day)), LANES[lane][1]
    bw  = max(tw(label, Z(15), True) + Z(26), Z(92))
    sw  = tw(sub, Z(12.5)) + Z(16)
    items.append(dict(x=x, y=y, label=label, sub=sub, col=col, up=bool(up), bw=bw, w=max(bw, sw)))

def rect_of(it, lvl):
    oy = Z(-62 - 40*lvl) if it['up'] else Z(28 + 40*lvl)
    top    = it['y'] + oy - (Z(23) if it['up'] else 0)
    bottom = it['y'] + oy + (Z(31) if it['up'] else Z(52))
    return oy, pymupdf.Rect(it['x']-it['w']/2, top, it['x']+it['w']/2, bottom)

placed = []
for it in sorted(items, key=lambda z: z['x']):
    for lvl in range(3):
        oy, r = rect_of(it, lvl)
        if not any(r.intersects(q) for q in placed):
            break
    placed.append(r)
    x, y, col = it['x'], it['y'], it['col']
    pg.draw_line(pymupdf.Point(x, Z(42)), pymupdf.Point(x, AX), color=LINE, width=Z(0.6))
    pg.draw_circle(pymupdf.Point(x, y), Z(7.5), color=col, fill=col)
    pg.draw_rect(pymupdf.Rect(x-it['bw']/2, y+oy, x+it['bw']/2, y+oy+Z(31)),
                 color=col, fill=(1, 1, 1), width=Z(1.3), radius=0.2)
    put(x, y+oy+Z(7), it['label'], Z(15), col, True, w=it['bw'])
    put(x, (y+oy-Z(21)) if it['up'] else (y+oy+Z(33)), it['sub'], Z(12.5), MUTED, w=it['w'])

# 날짜축 — 가까우면 두 단으로 엇갈려 찍는다
pg.draw_line(pymupdf.Point(AX0, AX), pymupdf.Point(AX1, AX), color=MUTED, width=Z(1.6))
rows = [[], []]
for lane, day, *_ in sorted(EV, key=lambda e: X(d(e[1]))):
    x, s = X(d(day)), day
    half = tw(s, Z(13), True)/2 + Z(10)
    for ri in (0, 1):
        if all(abs(x-px) > half+ph for px, ph in rows[ri]):
            rows[ri].append((x, half))
            put(x, AX + (Z(12) if ri == 0 else Z(40)), s, Z(13), INK, True, w=Z(220))
            break

put(W/2, AX+Z(80), '조정대상지역은 2016.11.03. 지정 이후 해제 이력 없이 유지됩니다.  '
    '명도 완료 이후 일정은 2026.11.06. 현재 진행상황이 확인되지 않아 계획값입니다.',
    Z(13), MUTED, w=1800)
pg.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5)).save('timeline.png')
print('timeline.png 생성')
