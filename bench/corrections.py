"""The corrections file: check it, and check it against stare.pub's text and an engine.

Usage:
  uv run --with jsonschema bench/corrections.py check [--previous FILE]
  uv run bench/corrections.py text
  uv run bench/corrections.py output --adapter CMD

corrections/corrections.ndjson has one correction a line (schema/correction.schema.json,
corrections/README.md).

check needs no network. It fails on a schema error, ids out of order, a hash that isn't
the text's, a span that isn't the text's length, a correction that is `stale`, an active
or retired one without the vector its text and answer make, a misses-register link that
doesn't resolve, and, with --previous (the file as an earlier edition has it), a line
that is gone or whose ruled content changed.

text fetches each active correction's opinion from stare.pub and fails when the text at
the span isn't the recorded text. If the same text is in the opinion once, it prints the
span it's at now; a person changes the file.

output runs an engine over the text of each active correction and says where it now gives
the right answer (the correction is redundant) or a third one (the correction needs a
new look). Both fail.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

from run import compare, run_adapter

from misses import load, load_all_vectors, sequential
from misses import load as load_register

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "corrections" / "corrections.ndjson"
WINDOW = 80
IN_FORCE = ("active", "retired")
# What a ruling fixes. The rest (status, retired, links) can move on.
RULED = ("source", "span", "text", "text_sha256", "op", "expected", "engine_output")


def text_hash(text):
    whole = text["before"] + text["at"] + text["after"]
    return hashlib.sha256(whole.encode("utf-8")).hexdigest()


def shifted(citation, by):
    """A citation with its spans moved."""
    out = dict(citation)
    for k in ("span", "full_span"):
        if k in out:
            out[k] = [n + by for n in out[k]]
    return out


def vector_for(c):
    """The vector a correction makes: the text at its span, and the right answer for it.

    The window either side stays out of the input: it can hold citations of its own,
    which the correction doesn't rule on.
    """
    return {
        "id": f"corrections/find/{c['id']}/0",
        "kind": "find",
        "source": {**c["source"], "correction": c["id"], "offset": c["span"][0]},
        "provenance": {"status": "verified"},
        "input": {"text": c["text"]["at"], "format": "plain", "clean_steps": []},
        "options": {"remove_ambiguous": False},
        "expected": {"citations": [shifted(e, -c["span"][0]) for e in c["expected"]]},
    }


def check(corrections, vectors, misses, previous=()):
    """What's wrong with the file beyond its schema, one line each."""
    out = sequential(corrections, "C")
    for c in corrections:
        cid, (start, end) = c["id"], c["span"]
        if text_hash(c["text"]) != c["text_sha256"]:
            out.append(f"{cid}: text_sha256 isn't the text's")
        if end - start != len(c["text"]["at"]):
            out.append(f"{cid}: the span isn't as long as the text at it")
        for e in c["expected"]:
            for k in ("span", "full_span"):
                if k in e and not start <= e[k][0] <= e[k][1] <= end:
                    out.append(f"{cid}: an expected {k} is outside the correction's")
        if c["status"] == "stale":
            out.append(f"{cid}: stale; the text under it moved or changed")
        if c.get("miss") and c["miss"] not in misses:
            out.append(f"{cid}: no register entry {c['miss']}")
        if c["status"] in IN_FORCE:
            want = vector_for(c)
            got = vectors.get(want["id"])
            named = (c.get("retired") or {}).get("vector", want["id"])
            if got is None:
                out.append(f"{cid}: {c['status']} with no vector {want['id']}")
            elif got["input"] != want["input"] or got["expected"] != want["expected"]:
                out.append(f"{cid}: {want['id']} differs from the correction")
            elif named != want["id"]:
                out.append(f"{cid}: retired names {named}, not {want['id']}")
    ids = {c["id"] for c in corrections if c["status"] in IN_FORCE}
    for i, v in sorted(vectors.items()):
        if i.startswith("corrections/") and v["source"].get("correction") not in ids:
            out.append(f"{i}: no active or retired correction")
    now = {c["id"]: c for c in corrections}
    for old in previous:
        new = now.get(old["id"])
        if new is None:
            out.append(f"{old['id']}: in the last edition, gone now")
        elif old["status"] in IN_FORCE:
            for k in RULED:
                if new.get(k) != old.get(k) and new.get("ruled") == old.get("ruled"):
                    out.append(f"{old['id']}: {k} changed without a new ruling")
    return out


def moved(correction, opinion):
    """None if the opinion still has the text at the span, else what's wrong."""
    t = correction["text"]
    start, end = correction["span"]
    if (
        opinion[max(0, start - WINDOW) : start] == t["before"]
        and opinion[start:end] == t["at"]
        and opinion[end : end + WINDOW] == t["after"]
    ):
        return None
    whole = t["before"] + t["at"] + t["after"]
    if opinion.count(whole) == 1:
        at = opinion.index(whole) + len(t["before"])
        return f"the text moved to [{at}, {at + end - start}]"
    return "the text isn't in the opinion as recorded"


def within(citations, span):
    """The citations that touch a span."""
    return [
        c
        for c in citations
        if c.get("span") and c["span"][0] < span[1] and span[0] < c["span"][1]
    ]


def verdict(correction, citations):
    """What an engine's citations over the whole opinion mean for a correction."""
    got = {"citations": within(citations, correction["span"])}
    as_vector = {"kind": "find", "input": {"format": "plain"}}
    if not compare(
        {**as_vector, "expected": {"citations": correction["expected"]}}, got
    ):
        return "redundant: the engine gives the right answer now"
    recorded = {"citations": correction["engine_output"]["citations"]}
    if compare({**as_vector, "expected": recorded}, got):
        return (
            "review: the engine's answer is neither the recorded one nor the right one"
        )
    return None


def opinions(corrections):
    from fetch_stare import VERSION, Stare, source_case, source_text

    stare = Stare(VERSION)
    for c in corrections:
        record = json.loads(stare.case(source_case(c["source"])))
        yield c, source_text(c["source"], record)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="command", required=True)
    ch = sub.add_parser("check")
    ch.add_argument("--previous", type=Path)
    sub.add_parser("text")
    o = sub.add_parser("output")
    o.add_argument("--adapter", required=True)
    args = ap.parse_args()
    corrections = load(FILE)

    if args.command == "check":
        from schemas import problems, validator

        bad = problems(validator("correction"), corrections)
        bad = bad or check(
            corrections,
            load_all_vectors(),
            {e["id"] for e in load_register()},
            load(args.previous) if args.previous else (),
        )
        print("\n".join(bad) or f"{len(corrections)} corrections, all consistent")
        return 1 if bad else 0

    active = [c for c in corrections if c["status"] == "active"]
    if not active:
        print("no active corrections")
        return 0
    bad = []
    if args.command == "text":
        for c, text in opinions(active):
            if problem := moved(c, text):
                bad.append(f"{c['id']}: {problem}")
    else:
        vectors = [
            {
                "id": c["id"],
                "input": {"text": text, "format": "plain", "clean_steps": []},
            }
            for c, text in opinions(active)
        ]
        run = run_adapter(args.adapter, vectors)
        for c in active:
            res = run.responses.get(c["id"]) or {"error": "no response"}
            problem = res.get("error") or verdict(c, res["citations"])
            if problem:
                bad.append(f"{c['id']}: {problem}")
    print("\n".join(bad) or f"{len(active)} active corrections still hold")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
