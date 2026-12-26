"""Check recovery of known venues. Not an acceptance or generalization test."""

import argparse

from matcher import Engine


def check(n, semantic):
    engine = Engine()
    if not engine.meta["scie"]:
        raise SystemExit("先在数据管理安装分区快照。")
    if semantic and not engine.semantic:
        raise SystemExit("缺少语义模型或依赖")
    ranks = []
    sources = [
        r for r in engine.cat.values() if r.get("oid") in engine.papers and not r["review"] and r["scie"]
    ]
    for r in sources:
        for title, year, doi in engine.papers[r["oid"]][:n]:
            try:
                ctx = engine.rank(dict(title=title, learn=False, semantic=semantic), {})
                rows = engine.listing("match", {"index": "SCIE", "size": 100}, ctx, {"stars": []})[
                    "rows"
                ]
                ranks.append(next((i for i, x in enumerate(rows, 1) if x["id"] == r["id"]), 101))
            except ValueError:
                ranks.append(101)
    print(len(sources), "journals,", len(ranks), "titles.")
    for k in [1, 5, 10, 20, 50, 100]:
        found = sum(i <= k for i in ranks)
        print(f"Top {k}   {found}/{len(ranks)}    {100 * found / len(ranks):.1f}%")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--count", default=4, type=int)
    p.add_argument("--lexical", action="store_true")
    args = p.parse_args()
    check(args.count, not args.lexical)
