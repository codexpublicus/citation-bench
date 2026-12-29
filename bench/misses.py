"""The misses register: check it, and run its inputs through the engines.

Usage:
  uv run --with jsonschema bench/misses.py check
  uv run bench/misses.py run --adapter CMD [--engine NAME@VERSION] [--write]
  uv run bench/misses.py list [--gate]

misses/register.ndjson has one entry a line (schema/miss.schema.json, misses/README.md).

check fails when an entry doesn't match the schema, ids aren't M-0001, M-0002, ... in
order, an entry's first vector doesn't hold its input and expected answer, a vector under
vectors/misses/ has no entry, an entry says `fixed` while one of its vectors is still in
that engine's baseline, a baseline line has no entry for that engine, or a status
contradicts what the engine returned.

run sends every entry's input to an adapter and compares the answers with the ones the
register records for that engine. With --write it records them, with the version and
commit the adapter reports. Without it, an answer that differs from the recorded one
fails when the version and commit are the recorded ones, and is only reported when they
aren't. --engine is for an adapter whose probe reply doesn't name its engine. `returned` and `correct` are only ever written this way.

list prints the entries; --gate prints what an edition would leave out, and why.
"""

import argparse
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from run import canonical_resolution, compare, load_vectors, run_adapter

ROOT = Path(__file__).resolve().parent.parent
REGISTER = ROOT / "misses" / "register.ndjson"
VECTORS = ROOT / "vectors"
# Engine name -> the file listing the vectors it's known to fail.
BASELINES = {
    "citare": ROOT / "baselines" / "citare.known-failures",
    "eyecite": ROOT / "baselines" / "eyecite.known-differences",
}
# Baseline lines that aren't misses: eyecite's adapter doesn't report the optional
# cap_slug field, and that's all these vectors catch it on.
EXEMPT = {"eyecite": ("cap-slugs/", "curated/find/ohio_reports/0")}
OWN = "citare"  # this project's engine; every other name belongs to someone else
WRONG = {"open", "wont-fix", "exception", "reported-upstream"}
RIGHT = {"fixed", "fixed-upstream", "not-affected"}


def load(path=REGISTER):
    return [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def dump(entries, path=REGISTER):
    Path(path).write_text(
        "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries),
        encoding="utf-8",
    )


def load_all_vectors(root=VECTORS):
    return {
        v["id"]: v
        for f in sorted(Path(root).glob("*/*.jsonl"))
        for v in load_vectors(f)
    }


def load_baselines(files=BASELINES):
    return {name: set(path.read_text().split()) for name, path in files.items()}


def sequential(items, prefix):
    """Ids run PREFIX-0001, PREFIX-0002, ... in file order, so none is reused or dropped."""
    return [
        f"{item.get('id')}: expected {prefix}-{n:04d} on line {n}"
        for n, item in enumerate(items, 1)
        if item.get("id") != f"{prefix}-{n:04d}"
    ]


def check(entries, vectors, baselines, exempt=EXEMPT):
    """What's wrong with the register beyond its schema, one line each."""
    out = sequential(entries, "M")
    listed = collections.defaultdict(set)  # engine -> vectors some entry covers
    in_entry = set()
    for e in entries:
        eid = e["id"]
        in_entry.update(e["vectors"])
        for i in e["vectors"]:
            if i not in vectors:
                out.append(f"{eid}: no vector {i}")
        first = vectors.get(e["vectors"][0])
        if first:
            request = e["input"]
            if (
                first.get("kind", "find") != request["kind"]
                or first["input"] != request["input"]
                or first.get("options", {}) != request.get("options", {})
            ):
                out.append(f"{eid}: input isn't the input of {first['id']}")
            if first.get("expected") != e["expected"]:
                out.append(f"{eid}: expected isn't the answer of {first['id']}")
        names = [b["name"] for b in e["engines"]]
        out += [
            f"{eid}: {n} listed twice" for n in sorted(set(names)) if names.count(n) > 1
        ]
        for b in e["engines"]:
            listed[b["name"]].update(e["vectors"])
            if e.get("withdrawn"):
                continue
            stuck = sorted(baselines.get(b["name"], set()) & set(e["vectors"]))
            if b["status"] in ("fixed", "fixed-upstream") and stuck:
                out.append(
                    f"{eid}: {b['name']} is {b['status']} but {stuck[0]} is still in its baseline"
                )
            if b["status"] in WRONG and b.get("correct"):
                out.append(f"{eid}: {b['name']} is {b['status']} but answered right")
            if b["status"] in RIGHT and b.get("correct") is False:
                out.append(f"{eid}: {b['name']} is {b['status']} but answered wrong")
            if b["status"] == "exception" and not e["links"].get("corrections"):
                out.append(f"{eid}: {b['name']} is exception with no correction linked")
    for i in sorted(vectors):
        if i.startswith("misses/") and i not in in_entry:
            out.append(f"{i}: no register entry")
    for name, lines in baselines.items():
        for i in sorted(lines - listed[name]):
            if not i.startswith(exempt.get(name, ())):
                out.append(f"{i}: in {name}'s baseline, but no entry covers it")
    return out


def answer(response):
    """A response as the register records it, or None for an error or no response."""
    if not response or "error" in response:
        return None
    out = {"citations": response.get("citations", [])}
    if "resolution" in response:
        out["resolution"] = canonical_resolution(response["resolution"])
    return out


def as_vectors(entries):
    return [
        {
            "id": e["id"],
            "kind": e["input"]["kind"],
            "input": e["input"]["input"],
            "options": e["input"].get("options", {}),
            "expected": e["expected"],
        }
        for e in entries
    ]


def replay(entries, engine, responses, write=False):
    """Compare an engine's answers with the recorded ones: (failures, notes).

    write puts them in the entries instead of comparing.
    """
    failures, notes = [], []
    for e, v in zip(entries, as_vectors(entries)):
        block = next((b for b in e["engines"] if b["name"] == engine["name"]), None)
        if block is None or e.get("withdrawn"):
            continue
        got = answer(responses.get(e["id"]))
        if got is None:
            failures.append(f"{e['id']}: {responses.get(e['id'])}")
            continue
        right = not compare(v, responses[e["id"]])
        if write:
            block["version"] = engine["version"]
            block.pop("commit", None)
            if engine.get("commit"):
                block["commit"] = engine["commit"]
            block["returned"], block["correct"] = got, right
            continue
        if got == block.get("returned"):
            continue
        same = block["version"] == engine["version"] and block.get(
            "commit"
        ) == engine.get("commit")
        if same:
            failures.append(f"{e['id']}: the answer isn't the recorded one")
        elif right != block["correct"]:
            now = "right" if right else "wrong"
            notes.append(f"{e['id']}: {now} now, {block['status']} in the register")
    return failures, notes


def publishable(entries, draft):
    """What an edition may print: (entries, withheld, unchecked).

    docs/plans/publishing.md, P4 and P13. A block that says another project's tool gets
    something wrong is left out until an upstream issue is linked. An entry whose citare
    block is a divergence, or fine, is about the other tool and is left out with it.
    Counts marked `held`, and links that lead to a finding nobody has reported, go too.
    unchecked has the entries that name another tool on an agent's judgment alone: a
    draft prints them, and any other edition can't be built until the owner has checked.
    """
    kept, withheld, unchecked = [], [], []
    for e in entries:
        blocks, dropped = [], []
        for b in e["engines"]:
            unreported = (
                b["name"] != OWN
                and b["status"] not in ("not-affected",)
                and not b.get("issue")
            )
            (dropped if unreported else blocks).append(b)
        own_miss = any(
            b["name"] == OWN and b["status"] in WRONG | {"fixed"} for b in blocks
        )
        named = any(b["name"] != OWN and b["status"] != "not-affected" for b in blocks)
        if dropped:
            names = ", ".join(b["name"] for b in dropped)
            withheld.append(
                {"id": e["id"], "engines": names, "whole": not (own_miss or named)}
            )
        if not (own_miss or named) and not e.get("withdrawn"):
            if not dropped:
                withheld.append({"id": e["id"], "engines": "", "whole": True})
            continue
        if named and e["judged_by"]["who"] != "owner":
            unchecked.append(e["id"])
        out = {**e, "engines": blocks}
        links = {k: v for k, v in e["links"].items() if k != "upstream_draft"}
        if dropped and not named:
            links.pop("divergence", None)
        out["links"] = links
        counts = [p for p in e.get("prevalence", []) if not p.get("held")]
        out.pop("prevalence", None)
        if counts:
            out["prevalence"] = counts
        kept.append(out)
    if unchecked and not draft:
        raise SystemExit(
            "the owner hasn't checked these entries, which name another project's tool: "
            + ", ".join(unchecked)
        )
    return kept, withheld, unchecked


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    r = sub.add_parser("run")
    r.add_argument("--adapter", required=True)
    r.add_argument("--engine", help="NAME@VERSION, if the adapter doesn't say")
    r.add_argument("--write", action="store_true")
    ls = sub.add_parser("list")
    ls.add_argument("--gate", action="store_true")
    args = ap.parse_args()
    entries = load()

    if args.command == "check":
        from schemas import problems, validator

        bad = problems(validator("miss"), entries)
        bad = bad or check(entries, load_all_vectors(), load_baselines())
        print("\n".join(bad) or f"{len(entries)} entries, all consistent")
        return 1 if bad else 0

    if args.command == "run":
        run = run_adapter(args.adapter, as_vectors(entries))
        engine = run.engine
        if not engine:
            name, _, version = (args.engine or "").partition("@")
            if not version:
                raise SystemExit("the adapter doesn't name its engine; pass --engine")
            engine = {"name": name, "version": version}
        failures, notes = replay(entries, engine, run.responses, args.write)
        if args.write and not failures:
            dump(entries)
        name = " ".join(
            str(engine[k]) for k in ("name", "version", "commit") if engine.get(k)
        )
        print("\n".join([f"{len(entries)} inputs through {name}", *failures, *notes]))
        return 1 if failures else 0

    if args.gate:
        _, withheld, unchecked = publishable(entries, draft=True)
        titles = {e["id"]: e["title"] for e in entries}
        for w in withheld:
            what = "entry" if w["whole"] else f"{w['engines']} block"
            print(f"{w['id']} {what} left out: {titles[w['id']]}")
        for i in unchecked:
            print(f"{i} needs the owner's check: {titles[i]}")
        return 0
    for e in entries:
        states = ", ".join(f"{b['name']} {b['status']}" for b in e["engines"])
        print(f"{e['id']} {e['kind']:11} {e['title']} ({states})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
