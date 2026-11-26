"""로또분석 CLI.

  python lotto.py weekly 1251 3 7 12 25 33 41 +9   # 매주 이것만: update + 다음 회차 generate --save
  python lotto.py update 1251 3 7 12 25 33 41 +9   # 당첨번호 입력 → 채점 → 통계 갱신
  python lotto.py generate [--save]                 # 다음 회차 번호 생성 (--save: data/번호.md에 추가)
  python lotto.py report                            # 채점/통계만 다시 계산
  python lotto.py import-sheet                      # 구글 시트에서 당첨번호 전체를 다시 받기
"""
from __future__ import annotations

import argparse
from datetime import date

import lotto_analyzer as la


def cmd_update(a):
    nums = [int(x) for x in a.numbers]
    if len(nums) != 7:
        raise ValueError("번호 6개 + 보너스 1개를 입력하세요. 예: update 1251 3 7 12 25 33 41 +9")
    df = la.add_draw(la.load_draws(), a.round, nums[:6], nums[6], date.fromisoformat(a.date) if a.date else None)
    la.save_draws(df)
    d = df.iloc[0]
    print(f"[저장] {a.round}회 {la.fmt_date(d['추첨일'])}: {' '.join(str(int(d[c])) for c in la.NUM_COLS)} + {int(d['보너스'])}")
    scored, _ = la.refresh(df)
    show_round(scored, a.round)
    print_summary(scored)


def show_round(scored, round_no):
    g = scored[scored["회차"] == round_no]
    if g.empty:
        print(f"[채점] data/번호.md에 {round_no}회 구매 기록이 없습니다.")
        return
    print(f"[채점] {round_no}회 {len(g)}장")
    for _, r in g.iterrows():
        rank = "낙첨" if r["등수"] is None or str(r["등수"]) == "<NA>" else f"{int(r['등수'])}등"
        bonus = " +보너스" if r["보너스일치"] else ""
        print(f"  {r['게임']}: {r['번호']:<20} 일치 {int(r['일치'])}개{bonus} → {rank}")


def print_summary(scored):
    s = la.summarize(scored)
    print(
        f"[누적] {s['장수']}장 중 당첨 {s['당첨장수']}장 (기대 {s['기대당첨장수']:.1f}장) | "
        f"평균 일치 {s['평균일치']:.2f}개 (기대 {la.EXPECTED_MATCH:.2f}) | "
        f"회수율 {s['회수율'] * 100:.1f}% | reports/REPORT.md 갱신"
    )


def cmd_generate(a):
    df = la.load_draws()
    target = int(df["회차"].max()) + 1
    p = la.params_for(target, la.load_params())
    rec = la.generate(
        df,
        round_n=a.round_n or p["round_n"],
        seed=a.seed if a.seed is not None else p["seed"],
        coverage=a.coverage or p["coverage"],
        max_tickets=a.games,
        target_round=target,
    )
    print(f"===== {rec.target_round}회 {la.fmt_date(la.draw_date_of(rec.target_round))} | "
          f"round_n={rec.round_n}, seed={rec.seed}, coverage={rec.coverage} =====")
    for i, t in enumerate(rec.tickets):
        print(f"  {chr(65 + i)}: {', '.join(map(str, t.numbers)):<24} 조합 {t.combo}")
    if a.save:
        la.append_tickets_md(rec.target_round, [t.numbers for t in rec.tickets])
        la.refresh(df)
        print("[저장] data/번호.md 맨 위에 추가")


def cmd_weekly(a):
    cmd_update(a)
    target = a.round + 1
    if (la.load_tickets()["회차"] == target).any():
        print(f"[건너뜀] data/번호.md에 이미 {target}회 번호가 있습니다.")
        return
    a.games, a.round_n, a.seed, a.coverage, a.save = 5, None, None, None, True
    cmd_generate(a)


def cmd_report(_):
    scored, _ = la.refresh()
    print_summary(scored)


def cmd_import_sheet(_):
    df = la.import_sheet()
    la.save_draws(df)
    print(f"[저장] data/draws.csv: {len(df)}회차 (최신 {int(df['회차'].max())}회)")
    cmd_report(None)


def main():
    ap = argparse.ArgumentParser(description="로또분석")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, func, help_ in [
        ("weekly", cmd_weekly, "update + 다음 회차 generate --save"),
        ("update", cmd_update, "당첨번호 입력 → 채점 → 통계 갱신"),
    ]:
        p = sub.add_parser(name, help=help_)
        p.add_argument("round", type=int)
        p.add_argument("numbers", nargs="+", help="번호 6개와 보너스 (보너스 앞 + 는 선택)")
        p.add_argument("--date", help="추첨일 YYYY-MM-DD (생략 시 회차로 계산한 토요일)")
        p.set_defaults(func=func)
    g = sub.add_parser("generate", help="다음 회차 번호 생성 (변수는 data/params.csv 최신값)")
    g.add_argument("--games", type=int, default=5)
    g.add_argument("--round-n", type=int)
    g.add_argument("--seed", type=int)
    g.add_argument("--coverage", type=float)
    g.add_argument("--save", action="store_true", help="data/번호.md에 추가")
    g.set_defaults(func=cmd_generate)
    sub.add_parser("report", help="채점/통계 다시 계산").set_defaults(func=cmd_report)
    sub.add_parser("import-sheet", help="구글 시트에서 당첨번호 받기").set_defaults(func=cmd_import_sheet)
    a = ap.parse_args()
    try:
        a.func(a)
    except ValueError as e:
        raise SystemExit(f"[오류] {e}")


if __name__ == "__main__":
    main()
