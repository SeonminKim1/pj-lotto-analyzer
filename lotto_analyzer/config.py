"""경로와 상수."""
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
REPORTS_DIR = ROOT / "reports"

# 입력 (사람이 관리)
DRAWS_CSV = DATA_DIR / "draws.csv"      # 역대 당첨번호
PARAMS_CSV = DATA_DIR / "params.csv"    # 변수 이력
TICKETS_MD = DATA_DIR / "번호.md"        # 구매 번호

# 출력 (자동 생성)
RESULTS_CSV = REPORTS_DIR / "results.csv"
REPORT_MD = REPORTS_DIR / "REPORT.md"
README_MD = ROOT / "README.md"          # <!-- RESULTS:START/END --> 구간만 자동 갱신

NUM_COLS = ["번호1", "번호2", "번호3", "번호4", "번호5", "번호6"]
TOTAL_COMBOS = comb(45, 6)  # 8,145,060
TICKET_PRICE = 1_000
FIXED_PRIZE = {4: 50_000, 5: 5_000}  # 1~3등은 회차마다 다름
DEFAULT_SEED = 42

# 변수 변경 제안: 현재 변수로 이 회차 수 이상 연속 무당첨이면 후보를 보여준다
DRY_SPELL_ROUNDS = 10
ROUND_N_CANDIDATES = (50, 75, 100, 125, 150, 200)
SUGGEST_LOOKBACK = 52  # 후보 비교에 쓰는 최근 회차 수 (walk-forward)
