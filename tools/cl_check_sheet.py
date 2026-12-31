"""Draw the owner's check of the CourtListener comparison's judgments, and score it.

Usage:
  uv run python tools/cl_check_sheet.py draw [--seed N]   write data/cl-anchor-diff/owner-check.md
  uv run python tools/cl_check_sheet.py score             compare the filled-in sheet with judgments.jsonl

The 301 judgments in data/cl-anchor-diff/judgments.jsonl were made by an AI agent. draw picks
30 of them for a person to judge: 20 CourtListener-only anchors, at least one from every
stratum, and 10 citare-only finds, at least one of each form. The rest of each budget is
shared out by how many judgments a stratum has. The sheet has what each judgment needs and a
blank `verdict:` line, and leaves out the agent's own answer.
"""

import argparse
import collections
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "cl-anchor-diff"
JUDGMENTS = DATA / "judgments.jsonl"
SHEET = DATA / "owner-check.md"
SEED = 20261229
BUDGETS = {"cl_only": 20, "citare_only": 10}
VERDICTS = ("correct", "misparsed", "not_citation")
ENTRY = re.compile(
    r"^### (\w+)$.*?^verdict:[ \t]*(\S*)[ \t]*$", re.MULTILINE | re.DOTALL
)

INTRO = """\
# Owner's check of the CourtListener comparison

30 of the 301 judgments behind
[`docs/courtlistener-anchor-diff.md`](../../docs/courtlistener-anchor-diff.md), for a person
to judge again. Drawn by `tools/cl_check_sheet.py draw --seed {seed}`: 20 CourtListener-only
anchors covering every stratum, and 10 citare-only finds covering every judged form. The
agent's own answers are in `judgments.jsonl` and left out here.

Write one of these after each `verdict:`, and anything worth saying after `note:`.

- `correct`: a real citation, and the marked text is all of it that matters (volume, reporter
  and page for a full citation; the name for a reference). For an anchor with a link, the
  linked case is the one the text means.
- `misparsed`: a real citation, but the marked text or the link gets it wrong or drops a piece.
- `not_citation`: not a citation to a legal authority. An id. or supra that points at a
  transcript, a brief, a complaint, an agreement or another record document is one of these.

The find is marked `[[like this]]` in its surrounding text. Judge it as written; the volume and
page don't need looking up. `uv run python tools/cl_check_sheet.py score` compares the result
with the agent's.
"""


def load(path=JUDGMENTS):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def group(j):
    """What the draw has to cover: a CourtListener-only stratum, or a citare-only form."""
    return j["stratum"] if j["bucket"] == "cl_only" else j["form"]


def allocate(sizes, budget):
    """At least one per group, then one at a time to the group furthest under its share."""
    if budget < len(sizes):
        raise ValueError(f"{budget} can't cover {len(sizes)} groups")
    total = sum(sizes.values())
    out = dict.fromkeys(sizes, 1)
    for _ in range(budget - len(sizes)):
        room = [k for k in sizes if out[k] < sizes[k]]
        best = max(room, key=lambda k: (budget * sizes[k] / total - out[k], k))
        out[best] += 1
    return out


def draw(judgments, seed=SEED):
    rng = random.Random(seed)
    picked = []
    for bucket, budget in BUDGETS.items():
        groups = collections.defaultdict(list)
        for j in judgments:
            if j["bucket"] == bucket:
                groups[group(j)].append(j)
        n = allocate({k: len(v) for k, v in groups.items()}, budget)
        for key in sorted(groups):
            items = sorted(groups[key], key=lambda j: j["sample_id"])
            picked += sorted(rng.sample(items, n[key]), key=lambda j: j["sample_id"])
    return picked


def entry(j):
    lines = [f"### {j['sample_id']}", ""]
    if j["bucket"] == "cl_only":
        a = j["courtlistener"]
        link = f"linked to `{a['href']}`" if a.get("href") else "not linked to a case"
        lines.append(f"CourtListener's anchor, {link}. citare found nothing here.")
    else:
        c = j["citare"]
        key = " ".join(p for p in c.get("key") or [] if p)
        lines.append(
            f"citare's find, read as `{c['type']}`"
            + (f" {key}" if key else "")
            + ". CourtListener has no anchor here."
        )
    lines += [
        f"CourtListener opinion {j['opinion']}.",
        "",
        "> " + " ".join(j["context"].split()),
        "",
        "verdict:",
        "note:",
        "",
    ]
    return "\n".join(lines)


def sheet(picked, seed):
    parts = [INTRO.format(seed=seed)]
    for bucket, title in (
        ("cl_only", "CourtListener-only anchors"),
        ("citare_only", "citare-only finds"),
    ):
        parts.append(f"## {title}\n")
        parts += [entry(j) for j in picked if j["bucket"] == bucket]
    return "\n".join(parts).rstrip() + "\n"


def score(text, judgments):
    """({id: (owner's, agent's)} for the filled-in entries, ids still blank)."""
    agent = {j["sample_id"]: j["judgment"] for j in judgments}
    done, blank = {}, []
    for sample_id, verdict in ENTRY.findall(text):
        if not verdict:
            blank.append(sample_id)
        elif verdict not in VERDICTS:
            raise ValueError(f"{sample_id}: {verdict!r} isn't one of {VERDICTS}")
        else:
            done[sample_id] = (verdict, agent[sample_id])
    return done, blank


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("draw")
    p.add_argument("--seed", type=int, default=SEED)
    p.add_argument("--force", action="store_true", help="replace a filled-in sheet")
    sub.add_parser("score")
    args = ap.parse_args(argv)
    judgments = load()
    if args.cmd == "draw":
        if SHEET.exists() and not args.force:
            done, _ = score(SHEET.read_text(encoding="utf-8"), judgments)
            if done:
                raise SystemExit(
                    f"{SHEET} has {len(done)} verdicts; --force replaces it"
                )
        picked = draw(judgments, args.seed)
        SHEET.write_text(sheet(picked, args.seed), encoding="utf-8")
        print(f"wrote {len(picked)} judgments to {SHEET.relative_to(ROOT)}")
        return 0
    done, blank = score(SHEET.read_text(encoding="utf-8"), judgments)
    differ = {k: v for k, v in done.items() if v[0] != v[1]}
    print(
        f"{len(done)} judged, {len(blank)} blank, {len(differ)} differ from the agent's"
    )
    for sample_id, (owner, agent) in sorted(differ.items()):
        print(f"  {sample_id}: owner {owner}, agent {agent}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
