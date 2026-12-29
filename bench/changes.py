"""What changed between two editions: the register, the corrections and the numbers.

bench/edition.py writes the result as editions/<version>/changes.json. An entry's `opened`
and `history` are filled in here, from the copy the last edition published, so the register
itself never has to be edited when an edition comes out.
"""

import collections

STATUSES = (
    "open",
    "reported-upstream",
    "divergence",
    "fixed",
    "fixed-upstream",
    "wont-fix",
    "exception",
    "not-affected",
)
FIXED = ("fixed", "fixed-upstream")


def by_id(items):
    return {i["id"]: i for i in items}


def statuses(entry):
    return {b["name"]: b["status"] for b in entry["engines"]}


def stamp(entries, previous, edition):
    """Copies of the entries with the edition each opened in and its status changes."""
    before = by_id(previous)
    out = []
    for e in entries:
        old = before.get(e["id"])
        e = {**e, "opened": old["opened"] if old else edition, "history": []}
        if old:
            was = statuses(old)
            e["history"] = old["history"] + [
                {"edition": edition, "engine": n, "from": was.get(n), "to": s}
                for n, s in statuses(e).items()
                if was.get(n) != s
            ]
        out.append(e)
    return out


def tally(entries):
    """{engine: {status: entries}} over the entries still standing."""
    out = collections.defaultdict(collections.Counter)
    for e in entries:
        if not e.get("withdrawn"):
            for name, status in statuses(e).items():
                out[name][status] += 1
    return {
        name: {s: counts[s] for s in STATUSES if counts[s]}
        for name, counts in sorted(out.items())
    }


def fixed_in(block):
    return {"engine": block["name"], "version": block["fixed_in"]}


def diff_misses(old, new):
    """old and new are the registers two editions published, new already stamped."""
    before = by_id(old)
    out = {"opened": [], "fixed": [], "status_changes": [], "withdrawn": []}
    for e in new:
        was = before.get(e["id"])
        if was is None:
            out["opened"].append(e["id"])
        if e.get("withdrawn") and not (was or {}).get("withdrawn"):
            out["withdrawn"].append({"id": e["id"], "reason": e["withdrawn"]["reason"]})
        earlier = statuses(was) if was else {}
        for b in e["engines"]:
            if b["status"] == earlier.get(b["name"]):
                continue
            if b["status"] in FIXED:
                out["fixed"].append({"id": e["id"], **fixed_in(b)})
            elif was:
                out["status_changes"].append(
                    {
                        "id": e["id"],
                        "engine": b["name"],
                        "from": earlier.get(b["name"]),
                        "to": b["status"],
                    }
                )
    gone = sorted(before.keys() - {e["id"] for e in new})
    if gone:
        raise SystemExit(
            "entries the last edition published are missing from this one: "
            + ", ".join(gone)
        )
    return out


def diff_corrections(old, new):
    before = by_id(old)
    out = {"added": [], "retired": [], "status_changes": []}
    for c in new:
        was = before.get(c["id"])
        if was is None:
            out["added"].append(c["id"])
        elif was["status"] != c["status"] and c["status"] != "retired":
            out["status_changes"].append(
                {"id": c["id"], "from": was["status"], "to": c["status"]}
            )
        if c["status"] == "retired" and (was or {}).get("status") != "retired":
            out["retired"].append({"id": c["id"], "version": c["retired"]["version"]})
    return out


def numbers(results):
    """The figures two editions can be compared on, by a readable name."""
    out = {}
    c = results["conformance"]
    for kind, row in c["kinds"].items():
        for name, passed in row["passed"].items():
            out[f"conformance, {kind}, {name}"] = [passed, row["vectors"]]
    for name, k in c["known_failures"].items():
        out[f"known failures, {name}"] = len(k["vectors"])
    for a in results["agreement"]["corpora"]:
        out[f"agreement, {a['corpus']}"] = a["agreement"]
    return out


def diff_numbers(old, new):
    before, after = numbers(old) if old else {}, numbers(new)
    return [
        {"what": k, "from": before.get(k), "to": after.get(k)}
        for k in [*after, *(k for k in before if k not in after)]
        if old and before.get(k) != after.get(k)
    ]


def changes(edition, previous, misses, corrections, results):
    """previous is an earlier edition's {edition, misses, corrections, results}, or None."""
    p = previous or {"edition": None, "misses": [], "corrections": [], "results": None}
    return {
        "from": p["edition"],
        "to": edition,
        "misses": diff_misses(p["misses"], misses),
        "corrections": diff_corrections(p["corrections"], corrections),
        "results": diff_numbers(p["results"], results),
        "tally": tally(misses),
    }
