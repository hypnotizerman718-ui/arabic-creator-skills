"""reel-check / log.py
Our own calibration log: what we predicted before the numbers vs what the reel actually did.

  python log.py add --reel my-reel --predicted-hook 60 --avg-watch 20 --duration 60 \
                    --views 5000 --typical-views 4000 --non-followers 50 [--skip-rate 40] [--men 30] [--note "..."]
  python log.py report
Data: $REEL_CHECK_LOG (default ~/reel-check-data/log.csv)
"""
import argparse, csv, datetime, os, sys

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8", errors="replace")

LOG = os.environ.get("REEL_CHECK_LOG") or os.path.join(os.path.expanduser("~"), "reel-check-data", "log.csv")
COLS = ["date", "reel", "predicted_hook", "duration", "avg_watch", "watch_share", "skip_rate",
        "views", "typical_views", "views_vs_typical", "non_followers", "men", "note"]


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def corr(xs, ys):
    pts = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
    if len(pts) < 3:
        return None, len(pts)
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    sxy = sum((x - mx) * (y - my) for x, y in pts)
    sx = sum((x - mx) ** 2 for x, _ in pts) ** 0.5
    sy = sum((y - my) ** 2 for _, y in pts) ** 0.5
    return (round(sxy / (sx * sy), 2) if sx and sy else None), n


def add(a):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    new = not os.path.exists(LOG)
    row = {"date": datetime.date.today().isoformat(), "reel": a.reel, "predicted_hook": a.predicted_hook,
           "duration": a.duration, "avg_watch": a.avg_watch,
           "watch_share": round(a.avg_watch / a.duration * 100, 1) if a.avg_watch and a.duration else "",
           "skip_rate": a.skip_rate if a.skip_rate is not None else "", "views": a.views or "",
           "typical_views": a.typical_views or "",
           "views_vs_typical": round(a.views / a.typical_views, 2) if a.views and a.typical_views else "",
           "non_followers": a.non_followers if a.non_followers is not None else "",
           "men": a.men if a.men is not None else "", "note": a.note or ""}
    with open(LOG, "a", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, COLS)
        if new:
            w.writeheader()
        w.writerow(row)
    print("اتسجل:", row["reel"], "| ريلز في السجل:", sum(1 for _ in open(LOG, encoding="utf-8-sig")) - 1)


def report(_):
    if not os.path.exists(LOG):
        sys.exit("السجل فاضي.")
    rows = list(csv.DictReader(open(LOG, encoding="utf-8-sig")))
    print(f"عدد الريلز: {len(rows)}")
    hook = [num(r["predicted_hook"]) for r in rows]
    for col, label, sign in [("watch_share", "نسبة المشاهدة من الطول", 1), ("skip_rate", "نسبة التخطي", -1),
                             ("views_vs_typical", "المشاهدات مقارنة بالمعتاد", 1), ("non_followers", "نسبة غير المتابعين", 1)]:
        c, n = corr(hook, [num(r[col]) for r in rows])
        if c is None:
            print(f"- درجة الهوك مقابل {label}: محتاج 3 ريلز على الأقل فيها الرقم ده (عندنا {n})")
        else:
            ok = "بتتنبأ" if c * sign >= 0.4 else "ضعيفة" if c * sign >= 0.15 else "مش بتتنبأ"
            print(f"- درجة الهوك مقابل {label}: ارتباط {c} على {n} ريلز ({ok})")
    if len(rows) < 5:
        print("تنبيه: أقل من 5 ريلز، أي ارتباط هنا مؤشر مش حكم.")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add")
    p.add_argument("--reel", required=True)
    p.add_argument("--predicted-hook", type=float, required=True, help="درجة الهوك قبل ما نشوف الأرقام")
    p.add_argument("--duration", type=float)
    p.add_argument("--avg-watch", type=float)
    p.add_argument("--skip-rate", type=float)
    p.add_argument("--views", type=float)
    p.add_argument("--typical-views", type=float)
    p.add_argument("--non-followers", type=float)
    p.add_argument("--men", type=float)
    p.add_argument("--note")
    sub.add_parser("report")
    a = ap.parse_args()
    add(a) if a.cmd == "add" else report(a)


if __name__ == "__main__":
    main()
