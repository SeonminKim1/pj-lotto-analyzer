"""로또분석. `import lotto_analyzer as la`로 쓴다.

- config.py       경로, 상수
- data.py         당첨번호 / 변수 이력 / 구매 번호 입출력
- strategy_v1.py  현재 가설 (번호 생성, 백테스트)
- scoring.py      채점, 무작위 기준 확률
- report.py       reports/ 생성
"""
from .config import *  # noqa: F401,F403
from .data import *  # noqa: F401,F403
from .report import build_report, refresh, stats_by_params  # noqa: F401
from .scoring import *  # noqa: F401,F403

# 현재 가설. 가설을 바꾸면 이 줄만 strategy_v2로 교체한다.
from .strategy_v1 import *  # noqa: F401,F403
from . import strategy_v1 as strategy  # noqa: F401
