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

SHEET_ID = "1-e3B0zFB2N_vIFFAWEXsF3wdxujUqJ42ep7C8pX8XzM"
NUM_COLS = ["번호1", "번호2", "번호3", "번호4", "번호5", "번호6"]
TOTAL_COMBOS = comb(45, 6)  # 8,145,060
TICKET_PRICE = 1_000
FIXED_PRIZE = {4: 50_000, 5: 5_000}  # 1~3등은 회차마다 다름
DEFAULT_SEED = 42
