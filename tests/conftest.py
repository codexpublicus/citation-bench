import copy
import itertools
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bench"))
sys.path.insert(0, str(ROOT / "tools"))

MADE_UP = {"Engine C": 0.7, "Engine D": 0.55, "Engine E": 0.8, "Engine F": 0.45}


def grown(results, monkeypatch, made_up=MADE_UP):
    """A two-engine edition's results with made-up engines added, for layout tests only.

    It has what a third engine's edition needs: `found` and `any` for each type, and
    `pairs`. The numbers mean nothing and never go in editions/.
    """
    import charts

    r = copy.deepcopy(results)
    a, b = (e["name"] for e in r["engines"])
    for i, name in enumerate(made_up, 3):
        monkeypatch.setitem(charts.COLORS, name, i)
        r["engines"].append({"name": name, "version": "0.1", "role": "made up"})
    names = [e["name"] for e in r["engines"]]
    for c in r["agreement"]["corpora"]:
        for t in c["by_type"].values():
            t["found"] = {e: t["both"] + t["only"][e] for e in (a, b)}
            t["any"] = t["both"] + sum(t["only"].values())
            t["found"] |= {e: int(t["any"] * s) for e, s in made_up.items()}
        c["errors"] |= {e: i for i, e in enumerate(made_up)}
        c["pairs"] = [
            {
                "engines": [x, y],
                "both": c["both"]
                if (x, y) == (a, b)
                else int(c["either"] * made_up.get(x, 1) * made_up.get(y, 1)),
                "either": c["either"],
            }
            for x, y in itertools.combinations(names, 2)
        ]
    statutes = r["accuracy"]["statutes"]["engines"]
    for e, s in made_up.items():
        statutes[e] = copy.deepcopy(statutes[a])
        for score in (statutes[e]["all"], *statutes[e]["by_kind"].values()):
            score["found"]["recall"] = int(score["expected"] * s) / score["expected"]
        for kind in r["conformance"]["kinds"].values():
            kind["passed"][e] = int(kind["vectors"] * s)
        for x in r["accuracy"]["sets"]:
            x["passed"][e] = int(x["vectors"] * s)
    for runner in r["speed"]["runners"]:
        for e, s in made_up.items():
            row = copy.deepcopy(runner["rows"][0]) | {"engine": e}
            for k in ("ms_per_kb", "ms_max", "cold_start_s"):
                row[k] = round(row[k] / s**4, 4)
                row["spread"][k] = [row[k], row[k]]
            runner["rows"].append(row)
    return r
