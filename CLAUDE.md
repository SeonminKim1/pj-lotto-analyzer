# CLAUDE.md

로또 6/45 가설 검증 프로젝트. 사람용 설명은 README.md, 매주 절차는 `/lotto-weekly` 스킬에 있다.

## 실행
- Python은 항상 `.venv/bin/python`을 쓴다. 없으면 `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`.
- 매주 처리: `.venv/bin/python lotto.py weekly <회차> <번호 6개> +<보너스>`
- 통계 재계산: `.venv/bin/python lotto.py report`
- 노트북 확인: `.venv/bin/jupyter nbconvert --to notebook --execute notebooks/로또분석_v1.ipynb --output <scratchpad 경로>`

## 데이터 규칙
- `data/`는 입력이다. `draws.csv`(당첨번호), `params.csv`(변수 이력), `번호.md`(구매 번호, 사용자 형식 유지).
- `reports/`와 README의 `<!-- RESULTS:START -->`~`END` 구간은 `lotto.py`가 만드는 출력이다. 직접 고치지 말고 `lotto.py report`로 다시 만든다.
- 당첨번호는 사용자가 준 값만 쓴다. 지어내거나 추측해서 채우지 않는다.
- 테스트할 때 `data/` 파일을 바꿨다면 반드시 원래대로 되돌린다.
- 추첨일은 토요일이고 회차로 계산한다(1회 = 2002-12-07). 표에 쓰는 날짜는 `2026-11-21(토)` 형식이다.
- seed는 42를 쓴다. 변수(round_n, seed, coverage)는 `lotto.py set-params`로 바꾼다(`data/params.csv`에 적용 시작 회차와 함께 새 줄 추가). 이미 산 회차 번호는 `--replace`로 지우지 않는다.
- 현재 변수로 `DRY_SPELL_ROUNDS`(config.py, 10)회차 연속 무당첨이면 `weekly`가 `[제안]`을 낸다. 변경은 사용자가 정한다.

## 코드 구조
- `lotto_analyzer/strategy_v1.py`가 현재 가설이다. 가설을 바꿀 때는 `strategy_v2.py`와 `docs/가설_v2.md`를 새로 만들고, `__init__.py`의 import와 README 가설 표를 바꾼다. 기존 버전은 지우지 않는다.
- `scoring.py`와 `report.py`는 가설과 무관하게 공통으로 쓴다.
- 백테스트는 walk-forward다. N회차를 평가할 때는 N−1회차 이전 데이터만 쓴다.

## 결과 전달
- 모든 성과는 무작위로 샀을 때의 기대치와 함께 말한다. 이 방법이 당첨 확률을 높인다고 말하지 않는다.
- 가설 설명과 한계는 `docs/가설_vN.md`에 쓰고, README에는 버전·적용 기간·링크만 둔다.
- `/lotto-weekly` 스킬은 커밋 후 `origin main`에 push까지 한다. 스킬 밖에서는 사용자가 요청할 때만 커밋·push한다.
