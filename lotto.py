"""로또분석 CLI.

  python lotto.py weekly 1251 3 7 12 25 33 41 +9   # 매주 이것만: update + 다음 회차 generate --save
  python lotto.py update 1251 3 7 12 25 33 41 +9   # 당첨번호 입력 → 채점 → 통계 갱신
  python lotto.py generate [--save]                 # 다음 회차 번호 생성 (--save: data/번호.md에 추가)
  python lotto.py report                            # 채점/통계만 다시 계산
  python lotto.py suggest                           # 변수 변경 후보 보기
  python lotto.py set-params --round-n 100          # 다음 회차부터 변수 변경 (+ 번호 다시 생성)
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


def show_suggestion(force: bool = False) -> None:
    """현재 변수로 DRY_SPELL_ROUNDS회 이상 연속 무당첨이면 round_n 후보를 보여준다."""
    df = la.load_draws()
    scored = la.score_tickets(la.load_tickets(), df, la.load_params())
    d = la.dry_spell(scored)
    if d["회차수"] < la.DRY_SPELL_ROUNDS and not force:
        return
    cur = la.params_for(int(df["회차"].max()) + 1, la.load_params())
    tag = "[제안]" if d["회차수"] >= la.DRY_SPELL_ROUNDS else "[참고]"
    print(f"{tag} 현재 변수(round_n={cur['round_n']})로 {d['회차수']}회차 {d['장수']}장 연속 무당첨 "
          f"(기준 {la.DRY_SPELL_ROUNDS}회차). 무작위로 사도 이럴 확률 {d['무작위확률'] * 100:.0f}%.")
    cmp = la.compare_params(df, la.ROUND_N_CANDIDATES, cur["coverage"], la.SUGGEST_LOOKBACK)
    print(f"  최근 {la.SUGGEST_LOOKBACK}회 walk-forward 조합 적중률 (당첨 확률과는 무관, 차이는 대부분 우연):")
    for _, r in cmp.iterrows():
        mark = " ← 현재" if r["round_n"] == cur["round_n"] else ""
        print(f"    round_n={int(r['round_n']):>3}: {r['적중률'] * 100:5.1f}% (무작위 {r['무작위기대'] * 100:4.1f}%, "
              f"차이 {r['차이'] * 100:+5.1f}%p){mark}")
    best = cmp[cmp["round_n"] != cur["round_n"]].iloc[0]
    print(f"  바꾸려면 (번호를 사기 전에): lotto.py set-params --round-n {int(best['round_n'])} --replace")


def cmd_suggest(_):
    show_suggestion(force=True)


def cmd_set_params(a):
    df = la.load_draws()
    target = int(df["회차"].max()) + 1
    cur = la.params_for(target, la.load_params())
    rn = a.round_n or cur["round_n"]
    seed = a.seed if a.seed is not None else cur["seed"]
    cov = a.coverage or cur["coverage"]
    if (la.load_tickets()["회차"] == target).any() and not a.replace:
        raise ValueError(f"data/번호.md에 {target}회 번호가 이미 있습니다. 아직 사지 않았다면 --replace로 다시 만드세요.")
    la.add_params(target, rn, seed, cov, f"{la.fmt_date(date.today())} 변경")
    print(f"[저장] data/params.csv: {target}회부터 round_n={rn}, seed={seed}, coverage={cov}")
    if la.remove_tickets_md(target):
        print(f"[삭제] data/번호.md의 기존 {target}회 번호")
    a.games, a.round_n, a.seed, a.coverage, a.save = 5, None, None, None, True
    cmd_generate(a)


def cmd_weekly(a):
    cmd_update(a)
    show_suggestion()
    target = a.round + 1
    if (la.load_tickets()["회차"] == target).any():
        print(f"[건너뜀] data/번호.md에 이미 {target}회 번호가 있습니다.")
        return
    a.games, a.round_n, a.seed, a.coverage, a.save = 5, None, None, None, True
    cmd_generate(a)


def cmd_report(_):
    scored, _ = la.refresh()
    print_summary(scored)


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
    sub.add_parser("suggest", help="변수 변경 후보 보기").set_defaults(func=cmd_suggest)
    sp = sub.add_parser("set-params", help="다음 회차부터 변수 변경 후 번호 다시 생성")
    sp.add_argument("--round-n", type=int)
    sp.add_argument("--seed", type=int)
    sp.add_argument("--coverage", type=float)
    sp.add_argument("--replace", action="store_true", help="이미 만든 다음 회차 번호를 지우고 다시 생성 (사기 전에만)")
    sp.set_defaults(func=cmd_set_params)
    a = ap.parse_args()
    try:
        a.func(a)
    except ValueError as e:
        raise SystemExit(f"[오류] {e}")


if __name__ == "__main__":
    main()
