### 로또 번호 추첨기

로또 6/45 번호를 가설에 따라 랜덤 번호를 만들고, 실제로 구매한 번호를 매주 검증하는 프로젝트입니다.

2026-03-07(토) 1214회부터 매주 5장 안팎을 사서 검증 중

---

### 매주 할 일

토요일 추첨 후 당첨번호를 넣으면 채점, 리포트 갱신, 다음 회차 5장 생성까지 처리됩니다.

```
# 환경 세팅
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# 매주 실행
/lotto-weekly 1252 3 7 12 25 33 41 +9                        # 1) Claude Code
.venv/bin/python lotto.py weekly 1252 3 7 12 25 33 41 +9     # 2) 터미널
```

- 다른 번호를 샀다면 `data/번호.md`를 고칩니다.
- 변수를 바꿀 때는 `data/params.csv`에 새 줄을 추가합니다.

---

### 가설 및 한계

| 버전 | 가설 | 적용 기간 |
|---|---|---|
| [v1](docs/가설_v1.md) | 빈도-그룹(상·중·하) 조합 | 1214회~ (2026-03-07(토)~) |

### 가설 검증 결과
<!-- RESULTS:START -->
기준 회차 : 1251회 / 2026-11-21 (토) / 업데이트일 : 2026-11-27 (금)

| 지표 | 가설로 산 번호 | 무작위로 샀다면 |
|---|---|---|
| 구매 | 185장 | 185장 |
| 5등 이상 당첨 | 2장 (1.08%) | 4.4장 (2.38%) |
| 한 장당 맞힌 번호 수 | 0.78개 | 0.80개 |
| 회수율 (당첨금 ÷ 구매액) | 5.4% | 18.0% |

**결론: 무작위로 산 것과 차이 없음**

자세한 결과: [reports/REPORT.md](reports/REPORT.md)
<!-- RESULTS:END -->

---

### 폴더 구조

```
pj-lotto-analyzer/
├── lotto.py                 # CLI: weekly / update / generate / report
├── lotto_analyzer/          # 분석 패키지
│   ├── strategy_v1.py       #   현재 가설: 번호 생성, walk-forward 백테스트
│   ├── scoring.py           #   채점, 무작위 기준 확률
│   ├── report.py            #   리포트 생성
│   └── data.py, config.py   #   입출력, 경로·상수
├── data/                    # 입력
│   ├── draws.csv            #   역대 당첨번호
│   ├── params.csv           #   변수 이력
│   └── 번호.md               #   회차별 구매 번호
├── reports/                 # 출력 (자동 생성): REPORT.md, results.csv
├── docs/                    # 가설 문서
├── notebooks/               # 가설 탐색 노트북
└── .claude/skills/          # /lotto-weekly 스킬
```
