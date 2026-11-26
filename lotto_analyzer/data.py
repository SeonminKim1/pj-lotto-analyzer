"""데이터 입출력: 당첨번호, 변수 이력, 구매 번호."""
from __future__ import annotations

import re
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from .config import DEFAULT_SEED, DRAWS_CSV, NUM_COLS, PARAMS_CSV, TICKETS_MD

WEEKDAYS = "월화수목금토일"


# --------------------------------------------------------------------------- 날짜
def draw_date_of(round_no: int) -> date:
    """회차 번호로 추첨일(토)을 계산한다. 1회 = 2002-12-07(토)."""
    return date(2002, 12, 7) + timedelta(weeks=int(round_no) - 1)


def fmt_date(d, short: bool = False) -> str:
    """'2026-11-21(토)' 또는 short=True면 '11/21(토)'."""
    d = pd.Timestamp(d).date()
    return f"{d:%m/%d}({WEEKDAYS[d.weekday()]})" if short else f"{d:%Y-%m-%d}({WEEKDAYS[d.weekday()]})"


# --------------------------------------------------------------------------- 당첨번호
def load_draws(path: Path | str = DRAWS_CSV) -> pd.DataFrame:
    """당첨번호를 회차 내림차순으로 반환한다."""
    df = pd.read_csv(path, parse_dates=["추첨일"])
    return df.drop(columns=["요일"], errors="ignore").sort_values("회차", ascending=False).reset_index(drop=True)


def save_draws(df: pd.DataFrame, path: Path | str = DRAWS_CSV) -> None:
    out = df.sort_values("회차")[["회차", "추첨일", *NUM_COLS, "보너스"]].copy()
    out["추첨일"] = pd.to_datetime(out["추첨일"])
    out.insert(2, "요일", out["추첨일"].map(lambda d: WEEKDAYS[d.weekday()]))
    out["추첨일"] = out["추첨일"].dt.strftime("%Y-%m-%d")
    out.to_csv(path, index=False)


def add_draw(df: pd.DataFrame, round_no: int, numbers: list[int], bonus: int, draw_date: date | None = None) -> pd.DataFrame:
    """당첨번호 1회차를 추가한다. 다음 회차만, 토요일 추첨일만 허용한다."""
    nums = sorted(int(n) for n in numbers)
    if len(nums) != 6 or len(set(nums + [bonus])) != 7 or not all(1 <= n <= 45 for n in nums + [bonus]):
        raise ValueError(f"번호 오류: {nums} + 보너스 {bonus} (1~45, 중복 없이 6개 + 보너스 1개)")
    last = int(df["회차"].max())
    if round_no in set(df["회차"]):
        raise ValueError(f"{round_no}회는 이미 있습니다.")
    if round_no != last + 1:
        raise ValueError(f"다음 회차는 {last + 1}회입니다 (입력: {round_no}회).")
    expected = draw_date_of(round_no)
    if draw_date is not None and draw_date != expected:
        raise ValueError(f"{round_no}회 추첨일은 {fmt_date(expected)}입니다 (입력: {fmt_date(draw_date)}).")
    row = {"회차": round_no, "추첨일": pd.Timestamp(expected), **dict(zip(NUM_COLS, nums)), "보너스": bonus}
    return pd.concat([pd.DataFrame([row]), df], ignore_index=True)


def history_before(df: pd.DataFrame, target_round: int, round_n: int) -> pd.DataFrame:
    """target_round '이전' 회차 중 최근 round_n개만 반환한다(미래 데이터 차단)."""
    return df[df["회차"] < target_round].head(round_n)


# --------------------------------------------------------------------------- 변수 이력
def load_params(path: Path | str = PARAMS_CSV) -> pd.DataFrame:
    return pd.read_csv(path).sort_values("적용시작회차").reset_index(drop=True)


def params_for(round_no: int, params: pd.DataFrame) -> dict:
    """해당 회차 구매 때 쓴 변수. 기록 이전이면 빈 dict, seed가 비어 있으면 42."""
    applied = params[params["적용시작회차"] <= round_no]
    if applied.empty:
        return {}
    row = applied.iloc[-1]
    return {
        "set_id": int(row["적용시작회차"]),
        "round_n": None if pd.isna(row["round_n"]) else int(row["round_n"]),
        "seed": DEFAULT_SEED if pd.isna(row["seed"]) else int(row["seed"]),
        "coverage": float(row["coverage"]),
    }


# --------------------------------------------------------------------------- 구매 번호
def load_tickets(path: Path | str = TICKETS_MD) -> pd.DataFrame:
    """번호.md를 표로 읽는다. 형식: 'NNNN회' 줄 다음에 '• A: 1, 2, 3, 4, 5, 6' 줄들."""
    rows, current = [], None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if m := re.fullmatch(r"#*\s*(\d+)회.*", line):
            current = int(m.group(1))
        elif current and (m := re.match(r"^[•\-*]?\s*([A-Z])\s*:\s*(.+)$", line)):
            nums = [int(x) for x in re.findall(r"\d+", m.group(2))]
            if len(nums) != 6 or len(set(nums)) != 6 or not all(1 <= n <= 45 for n in nums):
                raise ValueError(f"{current}회 {m.group(1)} 번호 오류: {nums}")
            rows.append({"회차": current, "게임": m.group(1), **dict(zip(NUM_COLS, sorted(nums)))})
    return pd.DataFrame(rows).sort_values(["회차", "게임"], ascending=[False, True]).reset_index(drop=True)


def append_tickets_md(target_round: int, tickets: list[list[int]], path: Path | str = TICKETS_MD) -> None:
    """번호를 번호.md 맨 위에 기존 형식으로 추가한다."""
    path = Path(path)
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    if re.search(rf"^\s*#*\s*{target_round}회", old, flags=re.M):
        raise ValueError(f"번호.md에 이미 {target_round}회가 있습니다.")
    lines = [f"{target_round}회", ""]
    lines += [f"• {chr(65 + i)}: {', '.join(map(str, nums))}" for i, nums in enumerate(tickets)]
    path.write_text("\n".join(lines) + "\n\n" + old.lstrip("\n"), encoding="utf-8")


def remove_tickets_md(target_round: int, path: Path | str = TICKETS_MD) -> bool:
    """번호.md에서 target_round 블록을 지운다(아직 추첨 전 번호를 다시 만들 때)."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    new = re.sub(rf"^[^\S\n]*#*[^\S\n]*{target_round}회[^\n]*\n(?:(?![^\S\n]*#*[^\S\n]*\d+회)[^\n]*\n)*", "", text, count=1, flags=re.M)
    if new == text:
        return False
    path.write_text(new.lstrip("\n"), encoding="utf-8")
    return True


def add_params(start_round: int, round_n: int, seed: int, coverage: float, memo: str, path: Path | str = PARAMS_CSV) -> None:
    """변수 이력에 새 줄을 추가한다. 이미 그 회차 줄이 있으면 오류."""
    params = load_params(path)
    if start_round <= int(params["적용시작회차"].max()):
        raise ValueError(f"params.csv에 {start_round}회 이후 적용 기록이 이미 있습니다.")
    row = {"적용시작회차": start_round, "적용시작일": fmt_date(draw_date_of(start_round)),
           "round_n": round_n, "seed": seed, "coverage": coverage, "메모": memo}
    pd.concat([params, pd.DataFrame([row])]).to_csv(path, index=False)
