"""Compare citare's citations with the citations CourtListener anchors in html_with_citations.

Usage:
  uv run python tools/cl_anchor_diff.py prepare OPINIONS_JSONL OUT_DIR
  uv run python tools/cl_anchor_diff.py compare OUT_DIR RUN_JSON
  uv run python tools/cl_anchor_diff.py sample OUT_DIR [--seed N] [--citare N] [--cl N]
  uv run python tools/cl_anchor_diff.py stats OUT_DIR JUDGMENTS_JSONL

prepare: OPINIONS_JSONL is tools/extract_cl_opinions.py's output (one CourtListener opinion
per line with its html_with_citations). Each opinion's html_with_citations becomes plain text,
with the span of every `<span class="citation ...">` CourtListener put in it recorded over
that text. Writes find.jsonl (plain-text find requests, no clean steps, so citare's spans are
offsets into the same text), anchors.jsonl and texts.jsonl.

compare: aligns a saved citare run over find.jsonl with the anchors by span overlap and
writes pairs.jsonl (every citation and anchor, matched or not) and compare.json (counts).

sample: draws the stratified samples of citare-only and CourtListener-only finds to judge,
with context, into to-judge.jsonl.

stats: reads the judgments and prints the estimates the write-up reports.
"""

import argparse
import html
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

# Block-level elements, as citare's clean::html lists them (crates/citare-core/src/clean.rs):
# a break goes on both sides of each.
BLOCK = frozenset(
    (
        "address",
        "article",
        "aside",
        "blockquote",
        "br",
        "caption",
        "center",
        "col",
        "colgroup",
        "dd",
        "details",
        "dialog",
        "dir",
        "div",
        "dl",
        "dt",
        "fieldset",
        "figcaption",
        "figure",
        "footer",
        "form",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "head",
        "header",
        "hgroup",
        "hr",
        "html",
        "legend",
        "li",
        "main",
        "menu",
        "nav",
        "ol",
        "option",
        "p",
        "pre",
        "section",
        "summary",
        "table",
        "tbody",
        "td",
        "tfoot",
        "th",
        "thead",
        "title",
        "tr",
        "ul",
        "casebody",
        "opinion",
        "author",
        "footnote",
        "parties",
        "docketnumber",
        "court",
        "decisiondate",
        "otherdate",
        "attorneys",
        "judges",
        "headnotes",
        "syllabus",
        "disposition",
        "history",
        "correction",
    )
)
# Elements whose own text eyecite and citare drop.
HIDDEN = {"style", "script", "head", "link", "page-number"}
VOID = {
    "br",
    "hr",
    "img",
    "meta",
    "input",
    "wbr",
    "col",
    "link",
    "area",
    "base",
    "source",
}
TAG = re.compile(
    r"<(/?)([a-zA-Z][a-zA-Z0-9_:-]*)([^>]*)>|<!--.*?-->|<![^>]*>|<\?.*?\?>", re.DOTALL
)
ATTR = re.compile(r'([a-zA-Z_:-]+)\s*=\s*"([^"]*)"')


def _hides(name, attrs):
    return name in HIDDEN or attrs.get("class") == "star-pagination"


def _marker(name, attrs):
    classes = attrs.get("class", "").split()
    return (
        name in ("sup", "footnotemark")
        or "footnotemark" in classes
        or "page-label" in classes
    )


def html_to_text(doc):
    """Plain text of CourtListener HTML, and its citation anchors as spans over that text.

    The text follows citare's clean::html (the cleaning citation-bench's corpus runs give
    citare): text directly inside <page-number>, star-pagination spans, <style> and the
    like is dropped; a space goes in at block boundaries, on both sides of footnote marks
    and page labels, and where any other element opens. Then every run of whitespace,
    newlines included, collapses to one space, as eyecite's all_whitespace does before
    CourtListener annotates. Each anchor records whether its text crossed a line break
    before the collapse (`line_break`).
    """
    out = []  # text pieces
    length = 0
    anchors = []
    stack = []  # (name, attrs, anchor index or None)
    pending = False

    def add_text(raw):
        nonlocal pending, length
        text = html.unescape(raw)
        if not text:
            return
        if all(c in " \t\r\n" for c in text):
            pending = True
            return
        if stack and _hides(stack[-1][0], stack[-1][1]):
            return
        if pending and length:
            out.append(" ")
            length += 1
        pending = False
        out.append(text)
        length += len(text)

    pos = 0
    for m in TAG.finditer(doc):
        if m.start() > pos:
            add_text(doc[pos : m.start()])
        pos = m.end()
        if m.group(2) is None:  # comment, doctype or processing instruction
            continue
        closing, name = m.group(1), m.group(2).lower()
        attrs = dict(ATTR.findall(m.group(3)))
        if closing:
            for i in range(len(stack) - 1, -1, -1):
                if stack[i][0] == name:
                    for n, a, idx in reversed(stack[i:]):
                        if n in BLOCK or _marker(n, a):
                            pending = True
                        if idx is not None:
                            anchors[idx]["end"] = length
                    del stack[i:]
                    break
            continue
        if name in BLOCK or _marker(name, attrs) or not _hides(name, attrs):
            pending = True
        if name in VOID or m.group(3).rstrip().endswith("/"):
            continue
        idx = None
        if name == "span" and "citation" in attrs.get("class", "").split():
            idx = len(anchors)
            anchors.append(
                {
                    "start": length,
                    "end": None,
                    "class": attrs["class"],
                    "data_id": attrs.get("data-id"),
                }
            )
        elif name == "a" and "href" in attrs:
            for _, _, j in reversed(stack):
                if j is not None:
                    anchors[j].setdefault("href", html.unescape(attrs["href"]))
                    break
        stack.append((name, attrs, idx))
    if pos < len(doc):
        add_text(doc[pos:])
    raw = "".join(out)

    # collapse whitespace, keeping a map from old offsets to new
    chars = []
    new_at = [0] * (len(raw) + 1)
    prev_space = True
    for i, ch in enumerate(raw):
        new_at[i] = len(chars)
        if ch.isspace():
            if not prev_space:
                chars.append(" ")
            prev_space = True
        else:
            chars.append(ch)
            prev_space = False
    new_at[len(raw)] = len(chars)
    text = "".join(chars)
    result = []
    for a in anchors:
        end = length if a["end"] is None else a["end"]
        s, e = new_at[a["start"]], new_at[end]
        while s < e and text[s].isspace():
            s += 1
        while e > s and text[e - 1].isspace():
            e -= 1
        if e > s:
            line_break = "\n" in raw[a["start"] : end].strip()
            result.append(
                {**a, "start": s, "end": e, "text": text[s:e], "line_break": line_break}
            )
    return text, result


def prepare(args):
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    n = empty = 0
    with (
        open(args.opinions, encoding="utf-8") as src,
        open(out / "find.jsonl", "w", encoding="utf-8") as find,
        open(out / "anchors.jsonl", "w", encoding="utf-8") as anc,
        open(out / "texts.jsonl", "w", encoding="utf-8") as texts,
    ):
        for line in src:
            row = json.loads(line)
            doc = row.get("html_with_citations") or ""
            n += 1
            if not doc.strip():
                empty += 1
                anc.write(
                    json.dumps({"opinion": row["id"], "has_html_with_citations": False})
                    + "\n"
                )
                continue
            text, anchors = html_to_text(doc)
            oid = row["id"]
            find.write(
                json.dumps(
                    {
                        "id": f"cl-anchor-diff/{oid}",
                        "kind": "find",
                        "source": {
                            "corpus": "courtlistener-10pct",
                            "opinion": oid,
                            "column": "html_with_citations",
                        },
                        "input": {"text": text, "format": "plain", "clean_steps": []},
                        "options": {"remove_ambiguous": False},
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
            anc.write(
                json.dumps(
                    {
                        "opinion": oid,
                        "has_html_with_citations": True,
                        "anchors": anchors,
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )
            texts.write(
                json.dumps({"opinion": oid, "text": text}, ensure_ascii=False) + "\n"
            )
    print(f"{n} opinions, {empty} without html_with_citations", file=sys.stderr)


# ---------------------------------------------------------------- compare

FORMS = (
    "full_case",
    "short_case",
    "id",
    "supra",
    "full_law",
    "full_journal",
    "reference",
    "unknown",
)
LAW = re.compile(
    r"§|U\.\s?S\.\s?C|C\.\s?F\.\s?R|Stat\.|Code|Rev\.\s?Stat|R\.\s?Civ|R\.\s?Crim|R\.\s?Evid|R\.\s?App",
    re.IGNORECASE,
)
JOURNAL = re.compile(
    r"L\.\s?Rev|L\.\s?J\b|Law Review|J\.\s?L\b|Yale L|Harv\.", re.IGNORECASE
)
CASE = re.compile(r"^(\d+)\s+(.+?)\s+(\d+)\b")


def anchor_form(text):
    """A guess at the citation form of an anchor's text, for anchors citare didn't match."""
    t = text.strip()
    tl = t.lower()
    if tl.startswith(("id.", "id ", "ibid")) or tl == "id":
        return "id"
    if "supra" in tl:
        return "supra"
    if not re.search(r"\d", t):
        return "reference"  # a bare case name, which CourtListener links to the case it names
    if LAW.search(t):
        return "full_law"
    if JOURNAL.search(t):
        return "full_journal"
    if re.search(r",?\s+at\s+\d", t):
        return "short_case"
    if CASE.match(t) or re.match(
        r"T\.\s?C\.\s?Memo|\d{4}\s+(WL|U\.S\. Dist\. LEXIS|.*LEXIS)\s", t
    ):
        return "full_case"
    return "unknown"


def anchor_reporter(text):
    m = CASE.match(text.strip())
    return re.sub(r"\s+", " ", m.group(2)) if m else None


def citation_key(c):
    g = c.get("groups") or {}
    return (
        g.get("volume"),
        c.get("reporter_normalized") or g.get("reporter"),
        g.get("page"),
    )


def overlap(a, b):
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def compare(args):
    out = Path(args.out_dir)
    run = json.loads(Path(args.run).read_text())
    responses = {}
    for item in run["inputs"]:
        oid = item["id"].split("/", 1)[1]
        resp = item.get("response") or {}
        responses[oid] = resp.get("citations")
    counts = Counter()
    by_form = defaultdict(Counter)
    with (
        open(out / "anchors.jsonl") as f,
        open(out / "pairs.jsonl", "w", encoding="utf-8") as pairs,
    ):
        for line in f:
            row = json.loads(line)
            oid = row["opinion"]
            if not row["has_html_with_citations"]:
                counts["opinions_without_html_with_citations"] += 1
                continue
            cites = responses.get(oid)
            if cites is None:
                counts["opinions_citare_failed"] += 1
                continue
            counts["opinions"] += 1
            anchors = row["anchors"]
            # every overlapping (citation, anchor) pair, best overlap first, one-to-one
            cand = []
            for i, c in enumerate(cites):
                cs = c["span"]
                for j, a in enumerate(anchors):
                    ov = overlap(cs, (a["start"], a["end"]))
                    if ov:
                        cand.append((-ov, i, j))
            cand.sort()
            cm, am = {}, {}
            for _, i, j in cand:
                if i not in cm and j not in am:
                    cm[i], am[j] = j, i
            for i, c in enumerate(cites):
                form = c["type"]
                rec = {
                    "opinion": oid,
                    "citare": {
                        "type": form,
                        "span": c["span"],
                        "key": citation_key(c),
                        "reporter_normalized": c.get("reporter_normalized"),
                    },
                }
                if i in cm:
                    a = anchors[cm[i]]
                    rec["cl"] = {
                        k: a.get(k)
                        for k in (
                            "start",
                            "end",
                            "text",
                            "class",
                            "data_id",
                            "href",
                            "line_break",
                        )
                    }
                    rec["bucket"] = "both"
                else:
                    rec["bucket"] = "citare_only"
                rec["form"] = form
                by_form[form][rec["bucket"]] += 1
                counts[rec["bucket"]] += 1
                pairs.write(json.dumps(rec, ensure_ascii=False) + "\n")
            for j, a in enumerate(anchors):
                if j in am:
                    continue
                form = anchor_form(a["text"])
                rec = {
                    "opinion": oid,
                    "bucket": "cl_only",
                    "form": form,
                    "cl": {
                        k: a.get(k)
                        for k in (
                            "start",
                            "end",
                            "text",
                            "class",
                            "data_id",
                            "href",
                            "line_break",
                        )
                    },
                }
                by_form[form]["cl_only"] += 1
                counts["cl_only"] += 1
                pairs.write(json.dumps(rec, ensure_ascii=False) + "\n")
    result = {
        "counts": dict(counts),
        "by_form": {k: dict(v) for k, v in by_form.items()},
    }
    (out / "compare.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))


# ---------------------------------------------------------------- sample

# Judging budget per citation form. Full case citations are the forms CourtListener anchors
# whether or not it resolves them, so they get most of the citare-only sample.
BUDGETS = {
    "citare_only": {
        "full_case": 110,
        "short_case": 30,
        "full_law": 25,
        "id": 15,
        "supra": 15,
        "full_journal": 5,
    },
    "cl_only": {
        "full_case": 40,
        "id": 30,
        "reference": 22,
        "short_case": 20,
        "supra": 10,
        "unknown": 20,
    },
}
TOP_REPORTERS = {"full_case": 12, "short_case": 6, "full_law": 6, "full_journal": 3}


def stratum(rec):
    """(form, reporter): the reporter or code for forms that have one, else ''."""
    form = rec["form"]
    if form not in TOP_REPORTERS:
        return form, ""
    rep = (rec.get("citare") or {}).get("reporter_normalized")
    if not rep and rec.get("cl"):
        rep = anchor_reporter(rec["cl"]["text"])
    return form, rep or "?"


def load_texts(out):
    texts = {}
    with open(out / "texts.jsonl") as f:
        for line in f:
            r = json.loads(line)
            texts[r["opinion"]] = r["text"]
    return texts


def collapse(groups, form):
    """Keep a form's largest reporter strata; fold the rest into '(other)'."""
    keep = TOP_REPORTERS.get(form, 0)
    ranked = sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    out = {}
    for n, (rep, items) in enumerate(ranked):
        key = rep if n < keep or not rep else "(other)"
        out.setdefault(key, []).extend(items)
    return out


def allocate(groups, total):
    """Proportional allocation over strata, at least one per stratum, at most its size."""
    size = sum(len(v) for v in groups.values())
    if size <= total:
        return {k: len(v) for k, v in groups.items()}
    return {
        k: min(len(v), max(1, round(total * len(v) / size))) for k, v in groups.items()
    }


def position(rec):
    return (
        rec["citare"]["span"]
        if rec.get("citare")
        else [rec["cl"]["start"], rec["cl"]["end"]]
    )


def sample(args):
    out = Path(args.out_dir)
    rng = random.Random(args.seed)
    texts = load_texts(out)
    pools = {b: defaultdict(lambda: defaultdict(list)) for b in BUDGETS}
    with open(out / "pairs.jsonl") as f:
        for line in f:
            rec = json.loads(line)
            if rec["bucket"] in pools:
                form, rep = stratum(rec)
                pools[rec["bucket"]][form][rep].append(rec)
    strata_out = {"seed": args.seed}
    with open(out / "to-judge.jsonl", "w", encoding="utf-8") as w:
        for bucket, budget in BUDGETS.items():
            prefix = "C" if bucket == "citare_only" else "L"
            strata_out[bucket] = {}
            n = 0
            for form in budget:
                groups = collapse(pools[bucket][form], form)
                alloc = allocate(groups, budget[form])
                for rep in sorted(groups):
                    key = f"{form}|{rep}"
                    strata_out[bucket][key] = {
                        "population": len(groups[rep]),
                        "sampled": alloc[rep],
                    }
                    items = sorted(
                        groups[rep], key=lambda r: (int(r["opinion"]), position(r)[0])
                    )
                    for rec in rng.sample(items, alloc[rep]):
                        n += 1
                        s, e = position(rec)
                        t = texts[rec["opinion"]]
                        w.write(
                            json.dumps(
                                {
                                    "sample_id": f"{prefix}{n:03d}",
                                    "stratum": key,
                                    **rec,
                                    "found_text": t[s:e],
                                    "context": t[max(0, s - 240) : s]
                                    + "[["
                                    + t[s:e]
                                    + "]]"
                                    + t[e : e + 160],
                                },
                                ensure_ascii=False,
                            )
                            + "\n"
                        )
    (out / "strata.json").write_text(json.dumps(strata_out, indent=1) + "\n")
    print(
        json.dumps(
            {b: sum(v["sampled"] for v in strata_out[b].values()) for b in BUDGETS}
        )
    )


# ---------------------------------------------------------------- stats

JUDGMENTS = ("correct", "misparsed", "not_citation")


def wilson(p, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def stratified(judgments, strata, good):
    """Stratified estimate of the share judged `good` among the strata given, with a Wilson
    interval on Kish's effective sample size (the plain sample size when every stratum is
    unanimous)."""
    pop = {k: v["population"] for k, v in strata.items()}
    by = defaultdict(list)
    for j in judgments:
        if j["stratum"] in pop:
            by[j["stratum"]].append(1 if j["judgment"] in good else 0)
    total = sum(pop[k] for k in by)
    p = var = 0.0
    for k, xs in by.items():
        w = pop[k] / total
        n = len(xs)
        ph = sum(xs) / n
        p += w * ph
        if n > 1:
            var += w * w * (ph * (1 - ph) * n / (n - 1)) / n * (1 - n / pop[k])
    n_all = sum(len(v) for v in by.values())
    n_eff = min(n_all, p * (1 - p) / var) if var > 0 else n_all
    lo, hi = wilson(p, n_eff)
    return p, lo, hi, n_eff, total


def stats(args):
    out = Path(args.out_dir)
    strata = json.loads((out / "strata.json").read_text())
    comp = json.loads((out / "compare.json").read_text())
    js = [json.loads(line) for line in Path(args.judgments).read_text().splitlines()]
    result = {
        "seed": strata["seed"],
        "counts": comp["counts"],
        "by_form": comp["by_form"],
    }
    for bucket, prefix in (("citare_only", "C"), ("cl_only", "L")):
        sel = [j for j in js if j["sample_id"].startswith(prefix)]
        forms = sorted({j["stratum"].split("|")[0] for j in sel})
        res = {
            "judged": len(sel),
            "judgments": dict(Counter(j["judgment"] for j in sel)),
            "forms": {},
        }
        for form in forms:
            fs = {k: v for k, v in strata[bucket].items() if k.split("|")[0] == form}
            fj = [j for j in sel if j["stratum"].split("|")[0] == form]
            entry = {
                "judged": len(fj),
                "judgments": dict(Counter(j["judgment"] for j in fj)),
            }
            for label, good in (
                ("correct", {"correct"}),
                ("real", {"correct", "misparsed"}),
            ):
                p, lo, hi, n_eff, pop = stratified(fj, fs, good)
                entry["population"] = pop
                entry[f"share_{label}"] = [
                    round(p, 4),
                    round(lo, 4),
                    round(hi, 4),
                    round(n_eff, 1),
                ]
                entry[f"estimated_{label}"] = [
                    round(p * pop),
                    round(lo * pop),
                    round(hi * pop),
                ]
            entry["by_stratum"] = {
                k: dict(Counter(j["judgment"] for j in fj if j["stratum"] == k))
                for k in sorted({j["stratum"] for j in fj})
            }
            res["forms"][form] = entry
        result[bucket] = res
    print(json.dumps(result, indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("opinions")
    p.add_argument("out_dir")
    p = sub.add_parser("compare")
    p.add_argument("out_dir")
    p.add_argument("run")
    p = sub.add_parser("sample")
    p.add_argument("out_dir")
    p.add_argument("--seed", type=int, default=20261130)
    p.add_argument("--citare", type=int, default=200)
    p.add_argument("--cl", type=int, default=100)
    p = sub.add_parser("stats")
    p.add_argument("out_dir")
    p.add_argument("judgments")
    args = ap.parse_args(argv)
    {"prepare": prepare, "compare": compare, "sample": sample, "stats": stats}[
        args.cmd
    ](args)


if __name__ == "__main__":
    main()
