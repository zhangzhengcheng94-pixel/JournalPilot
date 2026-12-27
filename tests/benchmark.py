"""Reproduce panel results using a local engine. Does not read personal files or ranks."""

import argparse
import json
from collections import Counter
from pathlib import Path
import sys
from statistics import median

ROOT = Path(__file__).resolve().parents[1]


def retrieve(engine, doc):
    state = dict(stars=[], votes={}, history=[], drafts=[])
    try:
        context = engine.rank(dict(doc, learn=False), state)
    except ValueError:
        return []
    rows = engine.listing("match", {"size": 100}, context, state)["rows"]
    return [engine.cat[r["id"]].get("oid") for r in rows]


def panel(engine, name, fields):
    data = json.loads((ROOT / "tests" / (name + ".json")).read_text("utf-8"))
    total = Counter()
    hits = Counter()
    counts = Counter()
    for field, venue, title, year, doi in data:
        returned = retrieve(engine, {"title": title})
        rank = 1 + returned.index(venue) if venue in returned else 101
        for n in (1, 5, 10, 20, 50, 100):
            total[n] += int(rank <= n)
        counts[field] += 1
        hits[field] += int(rank <= 10)
    print(name, len(data), "titles / Top K", dict(total), flush=True)
    if fields:
        for field in sorted(counts):
            print(field, *engine.subjects[field][:2], hits[field], "/", counts[field])


def bilingual(engine):
    data = json.loads((ROOT / "ui/examples.json").read_text("utf-8"))
    overlap = []
    for row in data:
        zh, en = (set(retrieve(engine, row[key])[:10]) - {None} for key in ("zh", "en"))
        overlap.append(len(zh & en))
    print(
        "Example pairs",
        len(data),
        "with common top-10 venue",
        sum(bool(n) for n in overlap),
        "median shared venues",
        median(overlap),
    )


def main():
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--engine", type=Path, default=ROOT, help="Local checkout including the model")
    arg.add_argument(
        "--panel", choices=["balanced", "crossref", "examples", "all"], default="balanced"
    )
    arg.add_argument("--fields", action="store_true")
    args = arg.parse_args()
    sys.path.insert(0, str(args.engine.resolve()))
    from matcher import Engine

    engine = Engine(ranks={}, local=[], updates={})
    if not engine.semantic:
        raise SystemExit("This benchmark requires the local multilingual model and runtime.")
    if "titleVectors" in engine.meta and not (
        engine.meta["titleVectors"] and engine.meta["venueVectors"]
    ):
        raise SystemExit("The journal or title index is missing or stale.")
    for name in ["balanced", "crossref", "examples"]:
        if args.panel in ("all", name):
            if name == "examples":
                bilingual(engine)
            else:
                panel(engine, name, args.fields)


if __name__ == "__main__":
    main()
