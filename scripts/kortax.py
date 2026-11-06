# -*- coding: utf-8 -*-
"""잠원동 44-6 세액 계산 엔진 (Decimal, 원 단위).

전제가 바뀌면 이 파일만 고쳐 다시 돌린다. 문서의 숫자는 전부 여기서 나온다.
실행하면 회귀검증이 돌고 key_values.txt 를 만든다.
"""
from decimal import Decimal as D, getcontext
getcontext().prec = 40
f = lambda v: format(int(v), ',')

# ── 세율표 (2026) ──
BR_INCOME = [(D('14000000'), D('.06'), D('0')), (D('50000000'), D('.15'), D('1260000')),
             (D('88000000'), D('.24'), D('5760000')), (D('150000000'), D('.35'), D('15440000')),
             (D('300000000'), D('.38'), D('19940000')), (D('500000000'), D('.40'), D('25940000')),
             (D('1000000000'), D('.42'), D('35940000')), (None, D('.45'), D('65940000'))]
BR_GIFT = [(D('100000000'), D('.10'), D('0')), (D('500000000'), D('.20'), D('10000000')),
           (D('1000000000'), D('.30'), D('60000000')), (D('3000000000'), D('.40'), D('160000000')),
           (None, D('.50'), D('460000000'))]

def _apply(br, base):
    base = D(base)
    if base <= 0: return D('0')
    for lim, r, ded in br:
        if lim is None or base <= lim: return base * r - ded

income_tax = lambda b: _apply(BR_INCOME, b)
gift_tax   = lambda b: _apply(BR_GIFT, b)
won        = lambda v: int(v)

def with_local(raw):
    """소득세 원미만 절사 + 지방소득세. 실무계산기와 맞추기 위해 (raw*1.1) 절사 방식."""
    raw = D(raw); nat = won(raw); tot = won(raw * D('1.1'))
    return nat, tot - nat, tot

# ── 물건 기초 ──
CONTRACT = D('5000000000')          # 매매대금 (부가세 별도)
HVAC     = D('5000000')             # 냉난방시설 (별지 구분)
RE       = CONTRACT - HVAC          # 부동산 양도가액 4,995,000,000

AREA_H, AREA_S, AREA_LAND = D('260.55'), D('362.30'), D('234.0')   # ㎡
KS_H = D('931000000')                               # 주택 개별주택가격
KS_B = AREA_S * D('405000')                         # 상가건물 기준시가
KS_L = D('136.12') * D('8584000')                   # 상가부속토지
KS   = KS_H + KS_B + KS_L

# 취득가액 (상속세 신고 평가액 + 취득세 지분안분)
EV_H, EV_S = D('707000000'), D('792490640') + D('140598330')
ACQTAX = D('52004450') / 5
ACQ_H = EV_H/5 + ACQTAX * EV_H/(EV_H+EV_S)
ACQ_S = EV_S/5 + ACQTAX * EV_S/(EV_H+EV_S)

expensive_ratio = lambda h: (D(h) - D('1200000000')) / D(h)

def five(house_total, ded_h2=D('.40'), ded_t1=D('.10'), surtax=D('0')):
    """주택 전체 양도가액 → (비과세1인, 일반1인, 중과1인, 5인합계)"""
    h, s = D(house_total)/5, (RE - D(house_total))/5
    gh, gs = h - ACQ_H, s - ACQ_S
    r = expensive_ratio(house_total)
    _, _, ex = with_local(income_tax(gh*r*(1-ded_h2) + gs*(1-ded_t1) - D('2500000')))
    _, _, pl = with_local(income_tax((gh+gs)*(1-ded_t1) - D('2500000')))
    hv = None
    if surtax:
        # 중과는 주택분에만 걸린다. 주택분은 장특 배제(소법 §95 ②), 상가분은 표1 유지.
        # 가산세율도 주택분 양도차익에만 곱한다.
        base = gh + gs*(1-ded_t1) - D('2500000')
        _, _, hv = with_local(income_tax(base) + gh*surtax)
    return ex, pl, hv, ex*3 + pl*2

H1 = RE * KS_H / KS                 # 안① 기준시가 안분
H2 = H1 * D('1.3')                  # 안② 주택 130% 조정

# ── 부가가치세 안분 (기준시가 기준) ──
KS_LAND_ALL = AREA_LAND * D('8584000')          # 토지 전체 공시지가
KS_BLDG_ALL = D('622.85') * D('405000')         # 건물 전체 기준시가 (연면적)
BLDG   = RE * KS_BLDG_ALL / (KS_LAND_ALL + KS_BLDG_ALL)     # 건물분 공급가액
LAND   = RE - BLDG                                          # 토지분 (면세)
BLDG_H = RE * (AREA_H * D('405000')) / (KS_LAND_ALL + KS_BLDG_ALL)   # 건물 중 주택분
VAT_FULL = won(BLDG * D('.1')) + won(HVAC * D('.1'))        # 전액 과세
VAT_14   = won((BLDG - BLDG_H) * D('.1')) + won(HVAC * D('.1'))      # 부가법 §14② 적용

# ── 비거주자 원천징수 (소법 §156 ① 5호) ──
GAIN_ALL = (CONTRACT/5) - (ACQ_H + ACQ_S)
WHT_P10  = won(CONTRACT/5 * D('.1'))            # 양도가액 10%
WHT_G20  = won(GAIN_ALL * D('.2'))              # 양도차익 20%
WHT      = min(WHT_P10, WHT_G20)

# ── 멸실안 (나대지 양도 · 전원 일반과세) ──
_, _, DEMOLISH = with_local(income_tax(GAIN_ALL*(1-D('.10')) - D('2500000')))

def gsplit(total, n):
    """증여재산 total 을 n 명이 나눠 증여할 때 (1인세액, 총액). 신고세액공제 3% 반영."""
    each, ded = D(total)/n, D('50000000')/n
    per = won(gift_tax(each - ded) * D('.97'))
    return per, per*n

if __name__ == '__main__':
    out = []
    A = five(H1); B = five(H2)
    _, _, HV30, _ = five(H2, surtax=D('.30'))
    _, _, HV10, _ = five(H2, surtax=D('.10'))
    # 멸실안: 50억 전액 부동산, 전원 일반과세
    DM = DEMOLISH

    chk = {'안①비과세': (A[0], 155519092), '안①일반': (A[1], 233980711), '안①5인': (A[3], 934518698),
           '안②비과세': (B[0], 133970626), '안②일반': (B[1], 233980711), '안②5인': (B[3], 869873300),
           '중과+30': (HV30, 381602418), '중과+10': (HV10, 295273934),
           '멸실1인': (DM, 234396511), '멸실5인': (DM*5, 1171982555)}
    bad = [k for k, (g, e) in chk.items() if g != e]
    for k, (g, e) in chk.items():
        print(f'  {k:10s} {f(g):>15s}  (기대 {f(e):>15s})  {"OK" if g==e else "*** 불일치"}')
    print('\n회귀검증', '통과' if not bad else '실패: ' + ','.join(bad))

    # 부가가치세
    bldg, vat_full, vat_14, wht = BLDG, VAT_FULL, VAT_14, WHT

    lines = [
        ('부동산 양도가액', RE), ('주택 기준시가', KS_H), ('기준시가 합계', KS),
        ('안① 주택 안분액', H1), ('안② 주택 130% 상한', H2),
        ('안① 과세비율', expensive_ratio(H1)*100), ('안② 과세비율', expensive_ratio(H2)*100),
        ('취득가액 주택(1인)', ACQ_H), ('취득가액 상가(1인)', ACQ_S),
        ('안② 비과세 1인', B[0]), ('안② 일반 1인', B[1]), ('안② 5인 합계', B[3]),
        ('안① 5인 합계', A[3]), ('멸실안 5인 합계', DM*5),
        ('중과 시 김정연', HV30), ('중과 시 5인 합계', B[0]*3 + B[1] + HV30),
        ('중과 노출액', HV30 - B[1]), ('중과완화안 김정연', HV10),
        ('부가세 건물 공급가액', bldg), ('부가세 전액과세', vat_full), ('부가세 §14② 적용', vat_14),
        ('비거주자 원천징수', wht),
        ('증여 5인분산 총액', gsplit(D('500000000'), 5)[1]),
        ('증여 1인집중 총액', gsplit(D('500000000'), 1)[1]),
    ]
    with open('key_values.txt', 'w', encoding='utf-8') as fp:
        for k, v in lines:
            s = f'{v:.4f}'.rstrip('0').rstrip('.') if '비율' in k else format(int(D(v).quantize(D('1'))), ',')
            fp.write(s + '\n'); out.append((k, s))
    print('\n[key_values.txt]')
    for k, s in out: print(f'  {k:22s} {s:>18s}')
