# CLAUDE.md

로또 6/45 가설 검증 프로젝트. 사람용 설명은 README.md, 매주 절차는 `/lotto-weekly` 스킬에 있다.

## 실행
- Python은 항상 `.venv/bin/python`을 쓴다. 없으면 `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.
- 매주 처리: `.venv/bin/python lotto.py weekly <회차> <번호 6개> +<보너스>`
- 통계 재계산: `.venv/bin/python lotto.py report`
- 노트북 확인: `.venv/bin/jupyter nbconvert --to notebook --execute notebooks/로또분석_v1.ipynb --output <scratchpad 경로>`

## 데이터 규칙
- `data/`는 입력이다. `draws.csv`(당첨번호), `params.csv`(변수 이력), `번호.md`(구매 번호, 사용자 형식 유지).
- `reports/`는 `lotto.py`가 만드는 출력이다. 직접 고치지 말고 `lotto.py report`로 다시 만든다.
- 당첨번호는 사용자가 준 값만 쓴다. 지어내거나 추측해서 채우지 않는다.
- 테스트할 때 `data/` 파일을 바꿨다면 반드시 원래대로 되돌린다.
- 추첨일은 토요일이고 회차로 계산한다(1회 = 2002-12-07). 표에 쓰는 날짜는 `2026-11-21(토)` 형식이다.
- seed는 42를 쓴다. 변수(round_n, seed, coverage)를 바꿀 때는 `data/params.csv`에 적용 시작 회차와 함께 새 줄을 추가한다.

## 코드 구조
- `lotto_analyzer/strategy_v1.py`가 현재 가설이다. 가설을 바꿀 때는 `strategy_v2.py`를 새로 만들고 `__init__.py`의 import를 바꾼다. 기존 버전은 지우지 않는다.
- `scoring.py`와 `report.py`는 가설과 무관하게 공통으로 쓴다.
- 백테스트는 walk-forward다. N회차를 평가할 때는 N−1회차 이전 데이터만 쓴다.

## 결과 전달
- 모든 성과는 무작위로 샀을 때의 기대치와 함께 말한다. 이 방법이 당첨 확률을 높인다고 말하지 않는다.
- README의 가설과 한계 섹션은 짧게 유지한다(가설이 바뀔 수 있음).
- 커밋은 로컬에만 하고 push는 하지 않는다. `/lotto-weekly` 스킬 밖에서는 사용자가 요청할 때만 커밋한다.
