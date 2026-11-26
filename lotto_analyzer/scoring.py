"""채점과 무작위 기준 확률. 가설과 무관하게 공통으로 쓴다."""
from __future__ import annotations

from math import comb

import pandas as pd

from .config import FIXED_PRIZE, NUM_COLS, TICKET_PRICE, TOTAL_COMBOS
from .data import draw_date_of, params_for


def match_prob(k: int) -> float:
    """무작위 한 장이 당첨번호 6개 중 정확히 k개 맞을 확률."""
    return comb(6, k) * comb(39, 6 - k) / TOTAL_COMBOS


P_WIN = sum(match_prob(k) for k in range(3, 7))  # 5등 이상 ≈ 2.38%
EXPECTED_MATCH = 6 * 6 / 45  # 0.8개
EXPECTED_RETURN = sum(match_prob(k) * FIXED_PRIZE[r] for k, r in [(3, 5), (4, 4)]) / TICKET_PRICE  # ≈ 18%


def binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k), X ~ Binomial(n, p)."""
    return sum(comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(0, k + 1))


def prize_rank(ticket: list[int], draw: list[int], bonus: int) -> int | None:
    """1~5등이면 등수, 낙첨이면 None."""
    match = len(set(ticket) & set(draw))
    if match == 6:
        return 1
    if match == 5:
        return 2 if bonus in ticket else 3
    return {4: 4, 3: 5}.get(match)


def score_tickets(tickets: pd.DataFrame, df: pd.DataFrame, params: pd.DataFrame) -> pd.DataFrame:
    """구매 번호마다 변수, 일치 개수, 등수, 고정 당첨금을 붙인다. 미추첨 회차는 일치=NaN."""
    draws = df.set_index("회차")
    rows = []
    for _, t in tickets.iterrows():
        r = int(t["회차"])
        p = params_for(r, params)
        row = {
            "회차": r,
            "추첨일": draw_date_of(r).isoformat(),
            "게임": t["게임"],
            "번호": " ".join(str(int(t[c])) for c in NUM_COLS),
            "변수세트": p.get("set_id"),
            "round_n": p.get("round_n"),
            "seed": p.get("seed"),
            "coverage": p.get("coverage"),
            "일치": None,
            "보너스일치": None,
            "등수": None,
            "당첨금": None,
        }
        if r in draws.index:
            draw = draws.loc[r, NUM_COLS].astype(int).tolist()
            bonus = int(draws.loc[r, "보너스"])
            nums = [int(t[c]) for c in NUM_COLS]
            rank = prize_rank(nums, draw, bonus)
            row.update(
                일치=len(set(nums) & set(draw)),
                보너스일치=bonus in nums,
                등수=rank,
                당첨금=FIXED_PRIZE.get(rank, 0) if rank is None or rank >= 4 else None,
            )
        rows.append(row)
    out = pd.DataFrame(rows)
    for c in ["변수세트", "round_n", "seed", "일치", "등수", "당첨금"]:
        out[c] = out[c].astype("Int64")
    return out


def summarize(scored: pd.DataFrame) -> dict:
    """채점된 구매 기록 요약 (실제 vs 무작위 기대)."""
    done = scored[scored["일치"].notna()]
    n = len(done)
    wins = int(done["등수"].notna().sum())
    prize = done["당첨금"].fillna(0).sum()
    return {
        "회차수": done["회차"].nunique(),
        "장수": n,
        "구매액": n * TICKET_PRICE,
        "고정당첨금": int(prize),
        "회수율": prize / (n * TICKET_PRICE) if n else float("nan"),
        "당첨장수": wins,
        "당첨률": wins / n if n else float("nan"),
        "기대당첨장수": n * P_WIN,
        "평균일치": done["일치"].mean() if n else float("nan"),
        "이하확률": binom_cdf(wins, n, P_WIN) if n else float("nan"),
    }


def dry_spell(scored: pd.DataFrame) -> dict:
    """현재 변수 세트에서 최근부터 거슬러 연속 무당첨 회차 수와, 무작위로도 그만큼 무당첨일 확률."""
    done = scored[scored["일치"].notna()]
    if done.empty:
        return {"회차수": 0, "장수": 0, "무작위확률": 1.0, "변수세트": None}
    cur = done.loc[done["회차"].idxmax(), "변수세트"]
    rounds, tickets = 0, 0
    for _, g in done[done["변수세트"] == cur].groupby("회차", sort=False):
        if g["등수"].notna().any():
            break
        rounds, tickets = rounds + 1, tickets + len(g)
    return {"회차수": rounds, "장수": tickets, "무작위확률": (1 - P_WIN) ** tickets, "변수세트": cur}
