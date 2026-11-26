"""통계 리포트(reports/REPORT.md)와 채점 결과(reports/results.csv) 생성."""
from __future__ import annotations

from datetime import date

import pandas as pd

from . import strategy_v1 as strategy
from .config import NUM_COLS, README_MD, REPORT_MD, REPORTS_DIR, RESULTS_CSV
from .data import draw_date_of, fmt_date, load_draws, load_params, load_tickets, params_for
from .scoring import EXPECTED_MATCH, EXPECTED_RETURN, P_WIN, match_prob, score_tickets, summarize


def stats_by_params(scored: pd.DataFrame, df: pd.DataFrame, params: pd.DataFrame) -> pd.DataFrame:
    """변수 세트(기간)별 실적 + 조합 적중률(실제 vs 무작위)."""
    rows = []
    for _, g in scored[scored["일치"].notna()].groupby("변수세트", dropna=False):
        start, end = int(g["회차"].min()), int(g["회차"].max())
        p = params_for(start, params)
        hits = []
        if p.get("round_n"):
            for r in sorted(g["회차"].unique()):
                if h := strategy.combo_hit(df, int(r), p["round_n"], p["coverage"]):
                    hits.append(h)
        rows.append({
            "기간": f"{fmt_date(draw_date_of(start), True)}~{fmt_date(draw_date_of(end), True)}",
            "회차": f"{start}~{end}",
            "round_n": p.get("round_n"),
            "seed": p.get("seed"),
            "coverage": p.get("coverage"),
            **summarize(g),
            "조합적중": sum(h["hit"] for h in hits) if hits else None,
            "조합적중기대": sum(h["random_rate"] for h in hits) if hits else None,
            "조합평가회차": len(hits),
        })
    return pd.DataFrame(rows)


def _pct(x: float, d: int = 2) -> str:
    return "-" if pd.isna(x) else f"{x * 100:.{d}f}%"


def build_report(df: pd.DataFrame, scored: pd.DataFrame, params: pd.DataFrame) -> str:
    s = summarize(scored)
    done = scored[scored["일치"].notna()]
    by = stats_by_params(scored, df, params)
    L = [
        "# 로또분석 리포트",
        "",
        f"> 자동 생성 (`python lotto.py report`). 당첨번호 최신 {int(df['회차'].max())}회 "
        f"({fmt_date(df['추첨일'].max())}) 기준. 모든 '기대'는 무작위로 샀을 때의 값입니다.",
        "",
        "## 전체 요약",
        "",
        "| 항목 | 실제 | 무작위 기대 |",
        "|---|---|---|",
        f"| 구매 | {s['회차수']}회차 · {s['장수']}장 · {s['구매액']:,}원 | |",
        f"| 5등 이상 당첨 | {s['당첨장수']}장 ({_pct(s['당첨률'])}) | {s['기대당첨장수']:.1f}장 ({_pct(P_WIN)}) |",
        f"| 한 장당 평균 일치 | {s['평균일치']:.2f}개 | {EXPECTED_MATCH:.2f}개 |",
        f"| 고정 당첨금 (4·5등) | {s['고정당첨금']:,}원 (회수율 {_pct(s['회수율'], 1)}) | 회수율 약 {_pct(EXPECTED_RETURN, 1)} |",
        "",
        f"무작위로 사도 당첨이 {s['당첨장수']}장 이하일 확률: **{_pct(s['이하확률'], 1)}** "
        "(5% 미만이면 무작위보다 나쁘고, 95% 초과면 좋은 편으로 봅니다).",
        "",
        "## 일치 개수 분포",
        "",
        "| 일치 | 실제 장수 | 실제 비율 | 무작위 비율 | 기대 장수 |",
        "|---|---|---|---|---|",
    ]
    for k in range(7):
        c = int((done["일치"] == k).sum())
        L.append(f"| {k}개 | {c} | {_pct(c / len(done)) if len(done) else '-'} | {_pct(match_prob(k), 3)} | {len(done) * match_prob(k):.2f} |")
    L += [
        "",
        "## 변수 세트별",
        "",
        "조합적중은 당첨번호의 (상,중,하) 조합이 그 회차 이전 데이터로 만든 상위 조합에 들어간 횟수입니다.",
        "",
        "| 기간 | 회차 | round_n | seed | coverage | 장수 | 당첨 (기대) | 당첨률 | 평균일치 | 조합적중 (기대) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for _, r in by.iterrows():
        rn = "기록 없음" if pd.isna(r["round_n"]) else int(r["round_n"])
        ch = "-" if pd.isna(r["조합적중"]) else f"{int(r['조합적중'])}/{r['조합평가회차']} ({r['조합적중기대']:.1f})"
        L.append(
            f"| {r['기간']} | {r['회차']} | {rn} | {int(r['seed'])} | {r['coverage']} | {r['장수']} | "
            f"{r['당첨장수']} ({r['기대당첨장수']:.1f}) | {_pct(r['당첨률'])} | {r['평균일치']:.2f} | {ch} |"
        )
    L += ["", "## 회차별 결과", "", "| 회차 | 추첨일 | 당첨번호 + 보너스 | 장수 | 일치 | 당첨 |", "|---|---|---|---|---|---|"]
    draws = df.set_index("회차")
    for r, g in scored.groupby("회차", sort=False):
        if r in draws.index:
            d = draws.loc[r]
            win = " ".join(str(int(d[c])) for c in NUM_COLS) + f" + {int(d['보너스'])}"
            match = " ".join(str(int(x)) for x in g["일치"])
            ranks = ", ".join(f"{gm} {int(rk)}등" for gm, rk in zip(g["게임"], g["등수"]) if pd.notna(rk)) or "-"
        else:
            win, match, ranks = "추첨 전", "-", "-"
        L.append(f"| {r} | {fmt_date(draw_date_of(int(r)))} | {win} | {len(g)} | {match} | {ranks} |")
    return "\n".join(L) + "\n"


README_START, README_END = "<!-- RESULTS:START -->", "<!-- RESULTS:END -->"


def build_readme_results(df: pd.DataFrame, scored: pd.DataFrame) -> str:
    """README '가설 검증 결과' 구간."""
    s = summarize(scored)
    p = s["이하확률"]
    verdict = "무작위보다 나쁨" if p < 0.05 else "무작위보다 좋음" if p > 0.95 else "무작위로 산 것과 차이 없음"
    sp = lambda d: fmt_date(d).replace("(", " (")  # README는 '2026-11-21 (토)' 형식
    return "\n".join([
        f"기준 회차 : {int(df['회차'].max())}회 / {sp(df['추첨일'].max())} / 업데이트일 : {sp(date.today())}",
        "",
        "| 지표 | 가설로 산 번호 | 무작위로 샀다면 |",
        "|---|---|---|",
        f"| 구매 | {s['장수']}장 | {s['장수']}장 |",
        f"| 5등 이상 당첨 | {s['당첨장수']}장 ({_pct(s['당첨률'])}) | {s['기대당첨장수']:.1f}장 ({_pct(P_WIN)}) |",
        f"| 한 장당 맞힌 번호 수 | {s['평균일치']:.2f}개 | {EXPECTED_MATCH:.2f}개 |",
        f"| 회수율 (당첨금 ÷ 구매액) | {_pct(s['회수율'], 1)} | {_pct(EXPECTED_RETURN, 1)} |",
        "",
        f"**결론: {verdict}**",
        "",
        "자세한 결과: [reports/REPORT.md](reports/REPORT.md)",
    ])


def update_readme(df: pd.DataFrame, scored: pd.DataFrame) -> None:
    """README의 RESULTS 구간만 바꾼다. 표시가 없으면 건드리지 않는다."""
    if not README_MD.exists():
        return
    text = README_MD.read_text(encoding="utf-8")
    if README_START not in text or README_END not in text:
        return
    head, rest = text.split(README_START, 1)
    _, tail = rest.split(README_END, 1)
    README_MD.write_text(f"{head}{README_START}\n{build_readme_results(df, scored)}\n{README_END}{tail}", encoding="utf-8")


def refresh(df: pd.DataFrame | None = None) -> tuple[pd.DataFrame, str]:
    """번호.md 채점 → reports/results.csv, reports/REPORT.md, README 성과 구간 갱신."""
    df = load_draws() if df is None else df
    params = load_params()
    scored = score_tickets(load_tickets(), df, params)
    REPORTS_DIR.mkdir(exist_ok=True)
    scored.to_csv(RESULTS_CSV, index=False)
    report = build_report(df, scored, params)
    REPORT_MD.write_text(report, encoding="utf-8")
    update_readme(df, scored)
    return scored, report
