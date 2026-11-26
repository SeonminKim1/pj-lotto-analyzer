"""가설 v1: 빈도-그룹(상/중/하) 조합.

최근 round_n회 빈도로 번호를 상/중/하(15개씩)로 나누고, 과거에 자주 나온 (상,중,하) 조합에서 번호를 뽑는다.
가설을 바꿀 때는 이 파일을 복사해 strategy_v2.py를 만들고 __init__.py의 generate를 교체한다.
"""
from __future__ import annotations

import random
import secrets
from collections import Counter
from dataclasses import dataclass, field
from math import comb

import pandas as pd

from .config import NUM_COLS, TOTAL_COMBOS
from .data import history_before

GROUPS = ("상", "중", "하")
GROUP_SIZE = 15


# --------------------------------------------------------------------------- 그룹/조합
def build_group_map(history: pd.DataFrame) -> dict[int, str]:
    """1~45 번호를 출현 빈도 순위로 상/중/하에 배정한다. 동점은 작은 번호 우선."""
    counter = Counter(history[NUM_COLS].to_numpy().ravel().tolist())
    ranked = sorted(range(1, 46), key=lambda n: (-counter.get(n, 0), n))
    return {n: GROUPS[i // GROUP_SIZE] for i, n in enumerate(ranked)}


def frequency_table(history: pd.DataFrame) -> pd.DataFrame:
    counter = Counter(history[NUM_COLS].to_numpy().ravel().tolist())
    gmap = build_group_map(history)
    rows = [{"number": n, "count": counter.get(n, 0), "group": gmap[n]} for n in range(1, 46)]
    out = pd.DataFrame(rows).sort_values(["count", "number"], ascending=[False, True])
    out["rank"] = range(1, 46)
    return out.reset_index(drop=True)


def combo_of(numbers, group_map: dict[int, str]) -> tuple[int, int, int]:
    groups = [group_map[int(n)] for n in numbers]
    return tuple(groups.count(g) for g in GROUPS)


def random_combo_prob(combo: tuple[int, int, int]) -> float:
    """완전 무작위 추첨에서 해당 (상,중,하) 조합이 나올 이론 확률(초기하분포)."""
    a, b, c = combo
    return comb(GROUP_SIZE, a) * comb(GROUP_SIZE, b) * comb(GROUP_SIZE, c) / TOTAL_COMBOS


def combo_table(history: pd.DataFrame, group_map: dict[int, str]) -> pd.DataFrame:
    """과거 회차의 조합별 출현 횟수 + 무작위 기대 횟수."""
    combos = history[NUM_COLS].apply(lambda r: combo_of(r, group_map), axis=1)
    out = combos.value_counts().rename_axis("조합").reset_index(name="count")
    out = out.sort_values(["count", "조합"], ascending=[False, False]).reset_index(drop=True)
    out["cumsum"] = out["count"].cumsum()
    out["무작위기대"] = out["조합"].map(random_combo_prob) * len(history)
    return out


def top_combos(history: pd.DataFrame, group_map: dict[int, str], coverage: float = 0.5) -> pd.DataFrame:
    """누적 출현이 coverage 비율을 처음 넘는 조합까지 선택한다."""
    table = combo_table(history, group_map)
    cut_idx = int(table["cumsum"].gt(len(history) * coverage).idxmax())
    return table.loc[:cut_idx].reset_index(drop=True)


# --------------------------------------------------------------------------- 번호 생성
@dataclass
class Ticket:
    combo: tuple[int, int, int]
    numbers: list[int]


@dataclass
class Recommendation:
    target_round: int
    round_n: int
    seed: int
    coverage: float
    tickets: list[Ticket] = field(default_factory=list)


def generate(
    df: pd.DataFrame,
    round_n: int = 150,
    seed: int | None = None,
    coverage: float = 0.5,
    per_combo: int = 1,
    max_tickets: int | None = None,
    target_round: int | None = None,
) -> Recommendation:
    """target_round(기본: 다음 회차) 추천 번호. seed를 안 주면 새로 만들어 기록한다."""
    if target_round is None:
        target_round = int(df["회차"].max()) + 1
    if seed is None:
        seed = secrets.randbelow(2**32)
    rng = random.Random(seed)

    hist = history_before(df, target_round, round_n)
    gmap = build_group_map(hist)
    pools = {g: sorted(n for n, v in gmap.items() if v == g) for g in GROUPS}

    rec = Recommendation(target_round, round_n, seed, coverage)
    for combo in top_combos(hist, gmap, coverage)["조합"]:
        for _ in range(per_combo):
            nums = [n for g, k in zip(GROUPS, combo) for n in rng.sample(pools[g], k)]
            rec.tickets.append(Ticket(combo=combo, numbers=sorted(nums)))
    if max_tickets is not None:
        rec.tickets = rec.tickets[:max_tickets]
    return rec


# --------------------------------------------------------------------------- 백테스트
def combo_hit(df: pd.DataFrame, round_no: int, round_n: int, coverage: float) -> dict | None:
    """round_no 당첨번호의 조합이 (그 이전 데이터로 만든) 상위 조합에 들어갔는지."""
    actual = df[df["회차"] == round_no]
    hist = history_before(df, round_no, round_n)
    if actual.empty or len(hist) < round_n:
        return None
    gmap = build_group_map(hist)
    top_set = set(top_combos(hist, gmap, coverage)["조합"])
    combo = combo_of(actual.iloc[0][NUM_COLS], gmap)
    return {
        "회차": round_no,
        "조합": combo,
        "hit": combo in top_set,
        "상위조합수": len(top_set),
        "random_rate": sum(random_combo_prob(c) for c in top_set),
    }


def walk_forward(df: pd.DataFrame, start: int, end: int, round_n: int = 150, coverage: float = 0.5) -> pd.DataFrame:
    """start~end 회차를 각각 그 이전 데이터만으로 평가한다."""
    rows = [combo_hit(df, t, round_n, coverage) for t in range(start, end + 1)]
    return pd.DataFrame([r for r in rows if r])


def summarize_backtest(bt: pd.DataFrame) -> dict:
    n = len(bt)
    return {
        "회차수": n,
        "실제적중률": bt["hit"].mean() if n else float("nan"),
        "무작위기대적중률": bt["random_rate"].mean() if n else float("nan"),
    }


def compare_params(df: pd.DataFrame, candidates, coverage: float = 0.5, lookback: int = 52) -> pd.DataFrame:
    """최근 lookback회를 walk-forward로 평가해 round_n 후보별 조합 적중률을 비교한다.
    조합 적중은 당첨과 다르며, 후보 간 차이는 대부분 우연 범위다."""
    end = int(df["회차"].max())
    rows = []
    for rn in candidates:
        bt = walk_forward(df, end - lookback + 1, end, rn, coverage)
        sm = summarize_backtest(bt)
        rows.append({"round_n": rn, "회차수": sm["회차수"], "적중률": sm["실제적중률"],
                     "무작위기대": sm["무작위기대적중률"], "차이": sm["실제적중률"] - sm["무작위기대적중률"]})
    return pd.DataFrame(rows).sort_values("차이", ascending=False).reset_index(drop=True)
