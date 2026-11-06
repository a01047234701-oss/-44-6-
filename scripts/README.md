# 잠원동 44-6 검토서 생성 파이프라인

검토서의 모든 숫자는 `kortax.py` 한 곳에서 나옵니다. 전제가 바뀌면 그 파일만 고치고
다시 돌리면 문서 전체가 따라 바뀝니다.

| 파일 | 역할 |
|---|---|
| `kortax.py` | 세액 계산 엔진 (Decimal, 원 단위). 실행하면 회귀검증 10건을 돌리고 `key_values.txt`를 만듭니다. |
| `docgen.py` | python-docx 헬퍼 — A4 여백, 브랜드 팔레트, 표·색박스·절제목, 머리글 로고. |
| `timeline.py` | 공통시간축 타임라인 `timeline.png` 생성 (pymupdf). 사건 없는 구간은 압축하고 라벨은 실제 글꼴 폭으로 충돌검사합니다. |
| `build.py` | 본문 생성 → `.docx` 저장. |
| `verify.py` | 표 기하(gridCol 합·gridSpan·고정 레이아웃)와 핵심수치 등장 여부, 금지어 검사. |

## 실행

```bash
python3 kortax.py       # 회귀검증 + key_values.txt
python3 timeline.py     # timeline.png
python3 build.py        # .docx
python3 verify.py       # 검증
soffice --headless --convert-to pdf 잠원동44-6_양도세검토서_초안_20261106.docx
```

필요 패키지: `python-docx`, `pymupdf`, 나눔글꼴(`fonts-nanum`), LibreOffice.

## 주의

- `.docx`는 맑은 고딕으로 작성됩니다. 이 환경에서 만든 PDF는 나눔고딕으로 대체 렌더링되므로
  자간이 워드와 다를 수 있습니다. 최종본은 워드가 설치된 환경에서 PDF로 내보내는 편이 정확합니다.
- 로고는 `~/.claude/skills/plantax-tax-review-report/assets/plantax-logo.png` 를 참조합니다.
