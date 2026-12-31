"""Render the editions as a static site: one page per report, no scripts, no build step.

Usage: python bench/render.py [--editions editions] [--drafts] --out _site

Every edition gets five pages under editions/<version>/ (the report, details, misses,
corrections, changes) beside the JSON they were rendered from. The front page is the
newest edition's report (bench/charts.py) and a list of the editions. A draft is left out
unless --drafts is given; it's never in latest.json, and every page of it says it's a
draft. site/ holds the CSS, fonts and icons.
"""

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from charts import TITLE, acknowledgement, report_page
from markup import esc, link, num

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
REPO = "https://github.com/codexpublicus/citation-bench"
FILES = {
    "manifest.json": "what was run, with checksums",
    "results.json": "every number in the report and its details",
    "misses.ndjson": "the misses register, one entry a line",
    "corrections.ndjson": "the corrections, one a line",
    "changes.json": "what changed since the previous edition",
}
PAGES = [
    ("index", "Report"),
    ("results", "Details"),
    ("misses", "Errors"),
    ("corrections", "Corrections"),
    ("changes", "Changes"),
]
KINDS = {
    "missed": ("Missed", "A real citation the engine didn't return."),
    "spurious": ("Spurious", "Something returned that isn't a citation."),
    "misparsed": ("Misparsed", "A real citation returned with a wrong field or span."),
    "misresolved": (
        "Misresolved",
        "A citation matched to the wrong authority, or to none.",
    ),
}
STATUS = {
    "open": "open",
    "fixed": "fixed",
    "reported-upstream": "reported upstream",
    "fixed-upstream": "fixed upstream",
    "divergence": "answers differently on purpose",
    "wont-fix": "won't fix",
    "exception": "handled by a correction",
    "not-affected": "not affected",
}
JUDGES = {
    "agent": "Judged by an AI agent on {date}; no person has checked it.",
    "owner": "Checked by the project's owner on {date}.",
}
COUNTED = {
    "agent": "judged by AI agents, not by a person",
    "owner": "judged by the project's owner",
    "count": "counted by a script",
}
PROVENANCE = {
    "verified": "verified (reviewed by the maintainer)",
    "hand-checked": "hand-checked (read by hand, not yet reviewed by the maintainer)",
    "proposed": "proposed (not fully checked)",
    "engine-tests": "engine-tests (eyecite's own test suite)",
    "engine-output": "engine-output (an engine's own answers)",
}
TYPES = {
    "full_case": "Full case citation",
    "short_case": "Short case citation",
    "supra": "Supra",
    "id": "Id. and ibid.",
    "reference": "Case named again in prose",
    "full_law": "Statute, rule or regulation",
    "full_journal": "Journal",
    "unknown": "Bare section sign (§), nothing else read",
}
NOUNS = {
    "full_case": "full case citation",
    "short_case": "short case citation",
    "supra": "supra citation",
    "id": "id. citation",
    "reference": "case named again",
    "full_law": "statute, rule or regulation",
    "full_journal": "journal citation",
    "unknown": "bare section sign",
}
OPEN = ("open", "reported-upstream", "exception")


def prose(text):
    """Escaped text, with `backticks` as code."""
    parts = re.split(r"`([^`]*)`", text)
    return "".join(
        f"<code>{esc(p)}</code>" if i % 2 else esc(p) for i, p in enumerate(parts)
    )


def issue(url):
    """`citare#150` for a GitHub issue or pull request, linked."""
    m = re.fullmatch(r"https://github\.com/[^/]+/([^/]+)/(?:issues|pull)/(\d+)", url)
    return link(url, esc(f"{m[1]}#{m[2]}" if m else url))


def pct(share):
    return "n/a" if share is None else f"{100 * share:.1f}%"


def measured(counts, engine):
    return num(counts[engine]) if engine in counts else "not measured"


def ms(value):
    return (
        "n/a" if value is None else f"{value:,.2f}" if value < 100 else f"{value:,.0f}"
    )


def seconds(value):
    return "n/a" if value is None else f"{value:,.2f}"


def table(caption, head, rows, foot="", text=()):
    """A table that scrolls sideways on a narrow screen. The first column is the header.

    text has the numbers of the other columns that hold words, which align left.
    """
    align = [' class="words"' if i in text else "" for i in range(len(head))]
    cols = "".join(f'<th scope="col"{align[i]}>{h}</th>' for i, h in enumerate(head))
    body = "\n".join(
        f'<tr><th scope="row">{r[0]}</th>'
        + "".join(f"<td{a}>{c}</td>" for a, c in zip(align[1:], r[1:], strict=True))
        + "</tr>"
        for r in rows
    )
    note = f'<p class="note">{foot}</p>\n' if foot else ""
    return (
        f'<div class="scroll" role="region" tabindex="0" aria-label="{esc(caption)}">\n'
        f"<table>\n<caption>{esc(caption)}</caption>\n"
        f"<thead><tr>{cols}</tr></thead>\n<tbody>\n{body}\n</tbody>\n</table>\n</div>\n{note}"
    )


def page(title, body, here="", edition=None, draft=False, root="", front=False):
    """here is the page's key; edition is the version, or None for a page outside one.
    root is what links to the site's files start with outside an edition. front is for the
    front page, which is an edition's report at the site's root."""
    up = "../../" if edition and not front else root
    nav = ""
    if edition:
        base = f"editions/{edition}/" if front else ""
        items = "".join(
            f'<li><a href="{key}.html" aria-current="page">{esc(name)}</a></li>'
            if key == here
            else f'<li><a href="{base}{key}.html">{esc(name)}</a></li>'
            for key, name in PAGES
        )
        nav = f'<nav aria-label="Edition"><ul>{items}</ul></nav>\n'
    banner = ""
    if draft:
        banner = (
            '<p class="draft"><strong>Draft.</strong> Not a published edition. Its numbers '
            "and entries can change, and nothing here should be cited.</p>\n"
        )
    # The report's own heading is the site's name.
    name = ""
    if here != "index":
        where = f' <span class="edition">{esc(edition)}</span>' if edition else ""
        name = f'<p class="name"><a href="{up}index.html">{TITLE}</a>{where}</p>\n'
    robots = '<meta name="robots" content="noindex">\n' if draft else ""
    footer = (SITE / "footer.html").read_text(encoding="utf-8")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{robots}<title>{esc(title)}</title>
<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
<link rel="icon" href="{up}favicon-32.png" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="{up}apple-touch-icon.png">
<link rel="stylesheet" href="{up}style.css">
<link rel="stylesheet" href="{up}footer.css">
</head>
<body>
<header class="site">
{name}{nav}</header>
<main>
{banner}{body}
<section class="terms">
<h2>Terms</h2>
<p>The results, the misses register, the judgments and the corrections are licensed under
<a href="https://creativecommons.org/licenses/by-nc-nd/4.0/" rel="license">CC BY-NC-ND 4.0</a>.
Quoted opinion text and eyecite's test vectors keep
<a href="https://github.com/codexpublicus/citation-bench#license">their own terms</a>.</p>
</section>
</main>
{footer}</body>
</html>
"""


def engine_names(results):
    return {e["name"]: f"{e['name']} {e['version']}" for e in results["engines"]}


def listed(names):
    *most, last = names
    return f"{', '.join(most)} and {last}" if most else last


def provenance_line(counts):
    return "; ".join(
        f"{num(n)} {esc(PROVENANCE[p])}"
        for p, n in sorted(counts.items(), reverse=True)
    )


# What was run


def about(manifest, results, entries, fixes):
    """The engines, and then the sections on what was run."""
    names = engine_names(results)
    engines = []
    for e in manifest["engines"]:
        commit = (
            f", commit <code>{esc(e['commit'][:7])}</code>" if e.get("commit") else ""
        )
        engines.append(
            f"<li>{link(e['url'], esc(names[e['name']]))}{commit}: {esc(e['role'])}.</li>"
        )
    runs = [
        [
            f"{esc(names[r['engine']] if r.get('engine') else 'Timing, every engine')}, "
            + esc(r["name"]),
            link(r["url"], esc(r["source"])) if r.get("url") else esc(r["source"]),
            f"<code>{esc(r['sha256'][:12])}</code>",
        ]
        for r in manifest["runs"]
    ]
    files = "".join(
        f"<li>{link(name, esc(name))}: {esc(what)}</li>" for name, what in FILES.items()
    )
    corpora = "".join(
        f"<li><code>{esc(n)}</code>, manifest sha256 <code>{esc(c['sha256'][:12])}</code></li>"
        for n, c in manifest["corpora"].items()
    )
    bench = manifest["citation_bench"]["commit"]
    commands = esc("\n".join(manifest["reproduce"]))
    who = f"""<p>These programs find legal citations in United States opinions, and were run on the
same tests and the same opinions:</p>
<ul>
{"".join(engines)}
</ul>
"""
    ran = f"""<h2 id="pages">Other pages</h2>
<dl>
<dt><a href="misses.html">Errors</a></dt>
<dd>{num(len(entries))} patterns an engine gets wrong, each with an input that shows it.</dd>
<dt><a href="corrections.html">Corrections</a></dt>
<dd>{num(len(fixes))} citations that need a ruling no pattern can give.</dd>
<dt><a href="changes.html">Changes</a></dt>
<dd>What moved since the previous edition.</dd>
</dl>
<h2 id="data">Data</h2>
<ul>
{files}
</ul>
<h2 id="run">What was run</h2>
<p>citation-bench at commit <code>{esc(bench[:7])}</code>.
{esc(manifest["environment"]["processes"])}</p>
{table("Saved runs", ["Engine and input set", "Where the run is from", "sha256"], runs, text=(1, 2))}
<p>Corpora:</p>
<ul>
{corpora}
</ul>
<h2 id="again">Run it again</h2>
<p>From a checkout of {link(REPO, "citation-bench")}, with citare's release tag checked out
beside it:</p>
<pre>{commands}</pre>
"""
    return who, ran


# Results


def conformance_section(results, names):
    c = results["conformance"]
    rows = [
        [esc(kind), num(c["kinds"][kind]["vectors"])]
        + [measured(c["kinds"][kind]["passed"], e) for e in names]
        for kind in ("find", "resolve", "annotate")
        if kind in c["kinds"]
    ]
    head = ["Request", "Vectors"] + [f"{esc(n)} passes" for n in names.values()]
    known = c["known_failures"]["citare"]["vectors"]
    listed = "\n".join(
        f"<li><code>{esc(v['id'])}</code>: {esc(', '.join(v['mismatches']))}</li>"
        for v in known
    )
    return f"""<h2 id="conformance">Conformance with eyecite's tests</h2>
<p>Vectors exported from eyecite's own test suite. eyecite passes all of them by
construction. A pass means the same answer as eyecite's tests expect.</p>
{table("Vectors passed", head, rows, "Provenance of the answers: " + esc(PROVENANCE[c["provenance"]]) + ".")}
<h3>Every vector {esc(names["citare"])} fails</h3>
<p>{num(len(known))} vectors, over the conformance set and the other vector sets in this
edition, with the fields that differ.</p>
<details>
<summary>The {num(len(known))} vectors</summary>
<ul class="ids">
{listed}
</ul>
</details>
"""


def accuracy_section(results, names):
    s = results["accuracy"]["statutes"]
    kinds = list(next(iter(s["engines"].values()))["by_kind"])

    def cells(score):
        found, fields = score["found"], score["fields"]
        return [
            pct(p[k]) for p in (found, fields) for k in ("precision", "recall", "f1")
        ]

    head = ["Kind of law", "Expected", "Reported"] + [
        f"{what}: {k}"
        for what in ("place", "fields")
        for k in ("precision", "recall", "F1")
    ]
    tables = []
    for engine, name in names.items():
        if engine not in s["engines"]:
            tables.append(f"<p>{esc(name)}: not measured.</p>\n")
            continue
        e = s["engines"][engine]
        rows = [
            [esc(kind.capitalize()), num(k["expected"]), num(k["reported"]), *cells(k)]
            for kind, k in ((kind, e["by_kind"][kind]) for kind in kinds)
        ]
        a = e["all"]
        rows.append(["All", num(a["expected"]), num(a["reported"]), *cells(a)])
        tables.append(table(f"{name} on {s['vectors']} statute vectors", head, rows))
    sets = [
        [esc(x["set"]), num(x["vectors"])]
        + [
            "not scored" if x["passed"].get(e) is None else num(x["passed"][e])
            for e in names
        ]
        + [provenance_line(x["provenance"])]
        for x in results["accuracy"]["sets"]
    ]
    notes = "\n".join(
        f"<dt>{esc(x['set'])}</dt>\n<dd>{esc(x['selection'])}</dd>"
        for x in results["accuracy"]["sets"]
    )
    head = ["Set", "Vectors"] + [f"{esc(n)} passes" for n in names.values()]
    return f"""<h2 id="accuracy">Accuracy on checked answers</h2>
<h3>Statutes, rules and regulations</h3>
<p>{num(s["vectors"])} excerpts from United States opinions, each holding one citation.
Place is finding the citation where it is; fields is getting every part of it right.</p>
<p class="caution">{esc(s["selection"])}</p>
{"".join(tables)}<p class="note">Provenance of the answers: {provenance_line(s["provenance"])}.
n/a: the engine reported none.</p>
<h3>Case citations and resolution</h3>
{table("Vectors passed", [*head, "Provenance of the answers"], sets, text=(4,))}
<dl class="notes">
{notes}
</dl>
"""


def disagreement_section(results):
    d = results["disagreements"]
    counts = " and ".join(f"{num(n)} {kind}" for kind, n in d["vectors"].items())
    rows = []
    for e in d["entries"]:
        n = ", ".join(f"{num(v)} {k}" for k, v in e["vectors"].items())
        rows.append(f"<li>{link(e['url'], prose(e['title']))} ({n})</li>")
    return f"""<h2 id="disagreements">Documented disagreements</h2>
<p>Inputs where citare answers differently from eyecite on purpose: {counts} vectors. This is
not a score. The expected answers are citare's own output
(provenance: {esc(d["provenance"])}). Each entry links the evidence.</p>
<ul>
{chr(10).join(rows)}
</ul>
"""


def agreement_section(results, names):
    a, b = results["agreement"]["engines"]
    out = [
        '<h2 id="agreement">Agreement on real opinions</h2>',
        (
            "<p>How often two engines find the same citations. No one has checked these answers, "
            "and where the two differ this doesn't say which is right.</p>"
        ),
    ]
    for c in results["agreement"]["corpora"]:
        head = [
            "Citations",
            "Found by both",
            f"Only {esc(names[a])}",
            f"Only {esc(names[b])}",
            "Both, with a field that differs",
        ]
        rows = [
            [
                esc(TYPES.get(kind, kind)),
                num(n["both"]),
                num(n["only"][a]),
                num(n["only"][b]),
                num(n["different_fields"]),
            ]
            for kind, n in sorted(c["by_type"].items(), key=lambda kv: -kv[1]["both"])
        ]
        rows.append(
            ["All", num(c["both"]), num(c["only"][a]), num(c["only"][b])]
            + [num(c["different_fields"])]
        )
        fields = "".join(
            f"<li><code>{esc(f)}</code>: {num(n)}</li>"
            for f, n in c["by_field"].items()
        )
        errors = " and ".join(
            f"{measured(c['errors'], e)} from {esc(names[e])}" for e in (a, b)
        )
        out.append(
            f"<h3>{esc(c['corpus'])} ({esc(c['role'])})</h3>\n"
            f"<p>{num(c['opinions'])} opinions. {pct(c['agreement'])} of the citations either "
            f"engine found were found by both: {num(c['both'])} of {num(c['either'])}. "
            f"Opinions answered with an error, which are left out: {errors}.</p>\n"
            + table(
                f"Citations in {c['corpus']}",
                head,
                rows,
                "Provenance: engine-output on both sides. The last column counts a citation "
                "once per opinion, however often it is repeated there.",
            )
            + "<details>\n<summary>Which fields differ</summary>\n"
            f'<ul class="ids">{fields}</ul>\n</details>'
        )
    return "\n".join(out) + "\n"


def timing_method(r):
    """How a block of timing rounds was made, in a paragraph or two."""
    m, h = r["method"], r["host"]
    above, rounds = m["rounds_above_threshold"], m["rounds"]
    if above == 0:
        dropped = "It did before every round."
    else:
        dropped = (
            f"Before {above} of the {rounds} rounds it didn't; each of those was timed anyway "
            "and counts like the others."
        )
    cpus = f", on {h['logical_cpus']} logical CPUs" if h.get("logical_cpus") else ""
    load = (
        " At the start and end of the runs it was between {:.1f} and {:.1f}.".format(
            *m["load"]
        )
        if m.get("load")
        else ""
    )
    links = [
        link(m[k], text)
        for k, text in (
            ("run_url", "the workflow run"),
            ("file", "every round's numbers"),
        )
        if m.get(k)
    ]
    more = f" See {' and '.join(links)}." if links else ""
    return (
        f"<p>Each time is the median of {rounds} rounds, with the lowest and highest round "
        "under it. A round runs each row's engine over the whole corpus once, one engine at a "
        "time, and each round starts with a different one than the round before.</p>\n"
        '<p class="caution">The machine is shared and was running other work. Before each round '
        f"the job waited up to {m['wait_limit_s']:g} seconds for the one-minute load average "
        f"to fall below {m['load_threshold']:g}{cpus}. {dropped}{load}{more}</p>\n"
    )


def with_spread(row, key, show):
    """A time, and under it the lowest and highest round when there were several."""
    if key not in row.get("spread", {}):
        return show(row[key])
    low, high = row["spread"][key]
    return f'{show(row[key])}<br><span class="entry">{show(low)} to {show(high)}</span>'


def speed_section(results, names):
    out = [
        '<h2 id="speed">Speed</h2>',
        (
            "<p>Each engine is one process answering one opinion at a time. Compare rows within "
            "one machine only. Times are milliseconds, except cold start, which is seconds from "
            "starting the process to its first answer.</p>"
        ),
    ]
    for r in results["speed"]["runners"]:
        h = r["host"]
        about_host = ", ".join(
            [h[k] for k in ("cpu",) if h.get(k)]
            + [
                f"{h[k]} {unit}"
                for k, unit in (("cores", "cores"), ("memory_gb", "GB"))
                if h.get(k)
            ]
            + ([h["platform"]] if h.get("platform") else [])
        )
        rows = []
        for row in r["rows"]:
            who = esc(names[row["engine"]])
            if row.get("tokenizer"):
                who += f", {esc(row['tokenizer'])}"
            rows.append(
                [
                    who,
                    esc(row["corpus"]),
                    with_spread(row, "ms_per_kb", ms),
                    with_spread(row, "ms_mean", ms),
                    with_spread(row, "ms_median", ms),
                    with_spread(row, "ms_max", ms),
                    with_spread(row, "cold_start_s", seconds),
                    num(row["citations"]),
                    num(row["errors"]),
                    f'<span class="entry">{esc(row["started"][:10])}</span>',
                ]
            )
        head = ["Engine", "Corpus", "Per KB", "Mean per opinion"]
        head += ["Median opinion", "Slowest opinion"]
        head += ["Cold start (s)", "Citations", "Errors", "Run on"]
        flag = " (draft only)" if r["draft_only"] else ""
        method = timing_method(r) if r.get("method") else ""
        note = f'<p class="caution">{esc(r["note"])}</p>\n' if r.get("note") else ""
        extra = ""
        if any(x.get("tokenizer") == "HyperscanTokenizer" for x in r["rows"]):
            extra = (
                "eyecite has two tokenizers. HyperscanTokenizer compiles its patterns at the "
                "first start, which is in the cold start here, and can cache them for later "
                "ones. The two don't return the same citations on every opinion."
            )
        out.append(
            f"<h3>{esc(r['runner'].capitalize())}{flag}</h3>\n<p>{esc(about_host)}.</p>\n{method}{note}"
            + table(f"Speed, {r['runner']}", head, rows, extra, text=(1,))
        )
    if not results["speed"]["runners"]:
        out.append("<p>This draft has no timings.</p>")
    return "\n".join(out) + "\n"


def results_page(manifest, results, entries, fixes):
    names = engine_names(results)
    who, ran = about(manifest, results, entries, fixes)
    absent = "\n".join(
        f"<dt>{esc(a['what'])}</dt>\n<dd>{esc(a['why'])}</dd>"
        for a in results["absent"]
    )
    caveats = "\n".join(f"<li>{esc(c)}</li>" for c in results["caveats"])
    return (
        f"""<h1>Details</h1>
<p>{esc(listed(names.values()))}, on United States law only. The tables measure
different things and don't add up to one score.</p>
{who}<ul class="contents">
<li><a href="#conformance">Conformance with eyecite's tests</a></li>
<li><a href="#accuracy">Accuracy on checked answers</a></li>
<li><a href="#disagreements">Documented disagreements</a></li>
<li><a href="#agreement">Agreement on real opinions</a></li>
<li><a href="#speed">Speed</a></li>
<li><a href="#absent">Not measured</a></li>
<li><a href="#data">Data</a></li>
<li><a href="#run">What was run</a></li>
<li><a href="#again">Run it again</a></li>
</ul>
<h2 id="caveats">Read this first</h2>
<ul>
{caveats}
</ul>
"""
        + conformance_section(results, names)
        + accuracy_section(results, names)
        + disagreement_section(results)
        + agreement_section(results, names)
        + speed_section(results, names)
        + f"""<h2 id="absent">Not measured</h2>
<dl class="notes">
{absent}
</dl>
"""
        + ran
    )


# Misses


def cited(entry, citation):
    """The citation as its input has it."""
    text = entry["input"]["input"]["text"]
    if entry["input"]["input"].get("format") == "html":
        # Spans index the engine's cleaned text, which the entry doesn't hold.
        g = citation.get("groups") or {}
        named = [g[k] for k in ("volume", "reporter", "page") if g.get(k)]
        return " ".join(named) or citation["type"]
    start, end = citation["span"]
    return text[start:end]


def flat(citation):
    """The fields worth showing, by a readable name."""
    out = {f"groups.{k}": v for k, v in (citation.get("groups") or {}).items()}
    out |= dict((citation.get("metadata") or {}).items())
    for k in ("reporter_normalized", "cap_slug", "year"):
        if citation.get(k) is not None:
            out[k] = citation[k]
    return {k: v for k, v in out.items() if v is not None}


def label(entry, citation):
    kind = NOUNS.get(citation["type"], citation["type"])
    return f"<code>{esc(cited(entry, citation))}</code> ({esc(kind)})"


def overlap(a, b):
    return a["span"][0] < b["span"][1] and b["span"][0] < a["span"][1]


def differences(entry, returned):
    """What an engine's answer has wrong, a line each, against the entry's right answer."""
    plain = entry["input"]["input"].get("format") == "plain"
    expected, got = entry["expected"]["citations"], list(returned["citations"])
    lines = []
    for e in expected:
        match = next((g for g in got if g["type"] == e["type"] and overlap(e, g)), None)
        if match is None:
            lines.append(f"Not returned: {label(entry, e)}")
            continue
        got.remove(match)
        want, have = flat(e), flat(match)
        for k in dict.fromkeys([*want, *have]):
            extra = k not in want and k in ("cap_slug", "jurisdiction")
            if extra or want.get(k) == have.get(k):
                continue
            a, b = (
                f"<code>{esc(v)}</code>" if v is not None else "nothing"
                for v in (have.get(k), want.get(k))
            )
            name = k.removeprefix("groups.")
            lines.append(f"{label(entry, e)}: {esc(name)} is {a}, should be {b}")
        if plain and e["span"] != match["span"]:
            lines.append(
                f"{label(entry, e)}: returned as <code>{esc(cited(entry, match))}</code>"
            )
    lines += [f"Returned, and wrong: {label(entry, g)}" for g in got]
    if "resolution" in entry["expected"] and not lines:
        lines += resolution_differences(entry, returned)
    return lines


def resolution_differences(entry, returned):
    cites = entry["expected"]["citations"]
    want, have = entry["expected"]["resolution"], returned.get("resolution") or []

    def same_as(groups, i):
        if groups[i] is None:
            return "to nothing"
        first = groups.index(groups[i])
        if first == i:
            return "to an authority of its own"
        return f"to {label(entry, cites[first])}"

    if len(want) != len(have):
        return []
    return [
        f"{label(entry, cites[i])} resolves {same_as(have, i)}, should be {same_as(want, i)}"
        for i in range(len(want))
        if same_as(want, i) != same_as(have, i)
    ]


def instance(i):
    s = i["source"]
    # Some CourtListener opinions are named by their stare.pub copy too.
    s = s.get("stare_pub") or s
    where = ", ".join(str(x) for x in (i["court"], i["year"]) if x)
    name = "stare.pub" if "stare.pub" in s["url"] else "CourtListener"
    return (
        f"<li><q>{esc(i['text'])}</q> {esc(where) + ', ' if where else ''}"
        f"{link(s['url'], name)}</li>"
    )


def engine_block(entry, b):
    head = f"<strong>{esc(b['name'])} {esc(b['version'])}</strong>: {esc(STATUS[b['status']])}"
    if b.get("fixed_in"):
        head += f" in {esc(b['fixed_in'])}"
    links = [issue(b[k]) for k in ("issue", "pr") if b.get(k)]
    if links:
        head += f" ({', '.join(links)})"
    if b.get("reason"):
        head += f". {prose(b['reason'])}"
    if b.get("disputed"):
        head += f". <strong>Disputed</strong> in {issue(b['disputed'])}"
    if "observed" in b:
        return f"<li>{head}. {prose(b['observed'])}</li>"
    if b["correct"]:
        return f"<li>{head}. Returns the right answer.</li>"
    lines = "".join(f"<li>{line}</li>" for line in differences(entry, b["returned"]))
    return f"<li>{head}.<ul>{lines}</ul></li>"


def entry_html(e, level="h4"):
    right = "".join(f"<li>{label(e, c)}</li>" for c in e["expected"]["citations"])
    right = f"<ul>{right}</ul>" if right else "<p>No citation.</p>"
    blocks = "\n".join(engine_block(e, b) for b in e["engines"])
    extra = []
    if e.get("note"):
        extra.append(f"<p>{prose(e['note'])}</p>")
    if e["instances"]:
        found = "\n".join(instance(i) for i in e["instances"])
        extra.append(f"<h5>In real opinions</h5>\n<ul>\n{found}\n</ul>")
    for p in e.get("prevalence", []):
        judge = COUNTED[p["judged_by"]]
        share = (
            " (95% interval {} to {}%)".format(*p["interval"])
            if "interval" in p
            else ""
        )
        extra.append(
            f"<p>How common: {num(p['count'])} of {esc(p['of'])}{share}, {esc(judge)}. "
            f"Corpus: {esc(p['corpus'])}. Method: {esc(p['method'])}.</p>"
        )
    links = e["links"]
    refs = [issue(u) for key in ("citare", "upstream") for u in links.get(key, [])]
    if links.get("divergence"):
        refs.append(link(links["divergence"], "why citare differs"))
    if refs:
        extra.append(f"<p>Follow it at {', '.join(refs)}.</p>")
    judged = JUDGES[e["judged_by"]["who"]].format(date=e["judged_by"]["date"])
    if e.get("withdrawn"):
        w = e["withdrawn"]
        extra.append(
            f"<p><strong>Withdrawn</strong> on {esc(w['date'])}: {prose(w['reason'])}</p>"
        )
    vectors = ", ".join(f"<code>{esc(v)}</code>" for v in e["vectors"])
    return f"""<article id="{esc(e["id"])}">
<{level}><a href="#{esc(e["id"])}">{esc(e["id"])}</a> {prose(e["title"])}</{level}>
<pre class="input">{esc(e["input"]["input"]["text"])}</pre>
<ul class="engines">
{blocks}
</ul>
<p class="note">{esc(judged)}</p>
<details>
<summary>Right answer, sources and vectors</summary>
<h5>Right answer</h5>
{right}
{"".join(extra)}
<p class="note">Tests: {vectors}. Opened in {esc(e["opened"] or "this edition")}.</p>
</details>
</article>
"""


def is_open(entry):
    return not entry.get("withdrawn") and any(
        b["status"] in OPEN for b in entry["engines"]
    )


def tally_table(tally, names):
    used = [s for s in STATUS if any(t.get(s) for t in tally.values())]
    rows = [
        [esc(names.get(engine, engine)), *(num(counts.get(s, 0)) for s in used)]
        for engine, counts in tally.items()
    ]
    return table(
        "Entries by engine and status",
        ["Engine", *map(str.capitalize, (STATUS[s] for s in used))],
        rows,
    )


def change_summary(changes):
    m = changes["misses"]
    if changes["from"] is None:
        return f"<p>This is the first edition: all {num(len(m['opened']))} entries are new.</p>"
    parts = [
        f"{num(len(m['opened']))} opened",
        f"{num(len(m['fixed']))} fixed",
        f"{num(len(m['status_changes']))} changed status",
        f"{num(len(m['withdrawn']))} withdrawn",
    ]
    return f"<p>Since {esc(changes['from'])}: {', '.join(parts)}.</p>"


def misses_page(entries, changes, results):
    names = engine_names(results)
    out = [
        "<h1>Errors</h1>",
        (
            "<p>Patterns an engine gets wrong in United States opinions. Every entry has a short "
            "input that shows the pattern, and what each engine named under it returned for that "
            "input. An entry speaks only for the engines it lists.</p>"
        ),
        (
            "<p>Numbers missing from the sequence are entries that aren't ready to publish. An "
            "entry that says another project's software gets something wrong is held until that "
            "project has an issue about it.</p>"
        ),
        (
            f"<p>To dispute an entry, {link(REPO + '/issues/new', 'open an issue')} with its "
            "number. It's marked as disputed while the issue is open.</p>"
        ),
        '<h2 id="changed">What changed</h2>',
        change_summary(changes),
        tally_table(changes["tally"], names),
        '<h2 id="open">Open</h2>',
    ]
    for kind, (name, what) in KINDS.items():
        found = [e for e in entries if e["kind"] == kind and is_open(e)]
        if found:
            out.append(
                f'<h3 id="{kind}">{name} ({num(len(found))})</h3>\n<p>{what}</p>'
            )
            out += [entry_html(e) for e in found]
    fixed = {}
    for e in entries:
        for b in e["engines"]:
            if b["status"] in ("fixed", "fixed-upstream"):
                fixed.setdefault((b["name"], b["fixed_in"]), []).append(e)
    out.append('<h2 id="fixed">Fixed, by release</h2>')
    if not fixed:
        out.append(
            "<p>None yet. An entry stays here, under the release that fixed it.</p>"
        )
    for (engine, version), found in sorted(fixed.items(), reverse=True):
        out.append(f"<h3>{esc(engine)} {esc(version)}</h3>")
        out += [entry_html(e) for e in found]
    seen = {e["id"] for group in fixed.values() for e in group}
    rest = [e for e in entries if not is_open(e) and e["id"] not in seen]
    if rest:
        out.append('<h2 id="closed">Closed</h2>')
        out += [entry_html(e, "h3") for e in rest]
    return "\n".join(out)


# Corrections


def corrections_page(fixes):
    out = [
        "<h1>Corrections</h1>",
        (
            "<p>A misprinted volume, a damaged scan or a citation the court itself garbled can "
            "have one right answer that no pattern produces. Each of those gets a correction: the "
            "opinion, the text, the right answer and the evidence, ruled on by the project's owner. "
            "A correction is retired when a release gives the right answer without it.</p>"
        ),
    ]
    if not fixes:
        out.append("<p>There are none yet.</p>")
    for c in fixes:
        s, t = c["source"], c["text"]
        where = (
            " ".join(str(s[k]) for k in ("volume", "slug", "page") if k in s)
            or s["ref"]
        )
        right = "; ".join(
            f"<code>{esc(' '.join(str(v) for v in (x.get('groups') or {}).values()))}</code>"
            for x in c["expected"]
        )
        ruled = c.get("ruled")
        by = (
            f"Ruled by the project's owner on {ruled['date']}."
            if ruled
            else "Not ruled on yet."
        )
        out.append(
            f"""<article id="{esc(c["id"])}">
<h2><a href="#{esc(c["id"])}">{esc(c["id"])}</a> {esc(c["reason"].replace("-", " "))}, {esc(c["status"])}</h2>
<p><q>{esc(t["before"])}<mark>{esc(t["at"])}</mark>{esc(t["after"])}</q> {esc(where)}</p>
<p>Right answer: {right or "no citation"}.</p>
<p>{prose(c["evidence"])}</p>
<p class="note">{esc(by)}</p>
</article>"""
        )
    return "\n".join(out)


# Changes


def ids(items):
    return (
        ", ".join(
            f'<a class="entry" href="misses.html#{esc(i)}">{esc(i)}</a>' for i in items
        )
        or "none"
    )


def moved(value):
    if value is None:
        return "not reported"
    if isinstance(value, list):
        return f"{num(value[0])} of {num(value[1])}"
    return pct(value) if isinstance(value, float) else num(value)


def changes_page(changes, results):
    m, c = changes["misses"], changes["corrections"]
    first = changes["from"] is None
    since = "the first edition" if first else f"changes since {esc(changes['from'])}"
    fixed = [
        f"{ids([f['id']])} in {esc(f['engine'])} {esc(f['version'])}"
        for f in m["fixed"]
    ]
    status = [
        f"{ids([s['id']])}, {esc(s['engine'])}: "
        f"{esc(STATUS.get(s['from'], 'not listed'))} to {esc(STATUS[s['to']])}"
        for s in m["status_changes"]
    ]
    withdrawn = [f"{ids([w['id']])}: {prose(w['reason'])}" for w in m["withdrawn"]]
    if first:
        numbers = "<p>There's no earlier edition to compare with.</p>"
    elif changes["results"]:
        numbers = table(
            "Numbers that moved",
            ["Number", "Was", "Now"],
            [
                [esc(r["what"]), moved(r["from"]), moved(r["to"])]
                for r in changes["results"]
            ],
        )
    else:
        numbers = "<p>None.</p>"
    retired = [f"{esc(r['id'])}, by citare {esc(r['version'])}" for r in c["retired"]]
    return f"""<h1>Changes</h1>
<p>{esc(changes["to"])}: {since}.</p>
<h2>Misses</h2>
<dl>
<dt>Opened ({num(len(m["opened"]))})</dt>
<dd>{ids(m["opened"])}</dd>
<dt>Fixed ({num(len(fixed))})</dt>
<dd>{"; ".join(fixed) or "none"}</dd>
<dt>Changed status ({num(len(status))})</dt>
<dd>{"; ".join(status) or "none"}</dd>
<dt>Withdrawn ({num(len(withdrawn))})</dt>
<dd>{"; ".join(withdrawn) or "none"}</dd>
</dl>
{tally_table(changes["tally"], engine_names(results))}
<h2>Corrections</h2>
<dl>
<dt>Added ({num(len(c["added"]))})</dt>
<dd>{esc(", ".join(c["added"])) or "none"}</dd>
<dt>Retired ({num(len(retired))})</dt>
<dd>{"; ".join(retired) or "none"}</dd>
</dl>
<h2>Results</h2>
{numbers}
"""


# The site


def ndjson(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def render_edition(src, out):
    def read(name):
        return json.loads((src / name).read_text(encoding="utf-8"))

    manifest, results, changes = (
        read(f"{n}.json") for n in ("manifest", "results", "changes")
    )
    entries, fixes = ndjson(src / "misses.ndjson"), ndjson(src / "corrections.ndjson")
    bodies = {
        "index": report_page(manifest, results, home="../../index.html"),
        "results": results_page(manifest, results, entries, fixes),
        "misses": misses_page(entries, changes, results),
        "corrections": corrections_page(fixes),
        "changes": changes_page(changes, results),
    }
    out.mkdir(parents=True)
    for name in FILES:
        shutil.copyfile(src / name, out / name)
    version, draft = manifest["edition"], manifest["draft"]
    for key, name in PAGES:
        title = (
            f"{version} · {TITLE}"
            if key == "index"
            else f"{name} · {version} · {TITLE}"
        )
        text = page(title, bodies[key], key, version, draft)
        (out / f"{key}.html").write_text(text, encoding="utf-8")
    return manifest, results


def front(manifests, results):
    """The newest edition's report, whose results are given, and a list of the editions."""
    rows = []
    for m in manifests:
        engines = listed([f"{e['name']} {e['version']}" for e in m["engines"]])
        flag = " (draft)" if m["draft"] else ""
        rows.append(
            f'<dt><a href="editions/{esc(m["edition"])}/index.html">{esc(m["edition"])}</a>{flag}</dt>'
            f"\n<dd>{esc(engines)}</dd>"
        )
    editions = (
        "<dl>\n" + "\n".join(rows) + "\n</dl>" if rows else "<p>None published yet.</p>"
    )
    if manifests:
        base = f"editions/{manifests[0]['edition']}/"
        report = report_page(manifests[0], results, base)
    else:
        report = f"<h1>{TITLE}</h1>\n{acknowledgement()}\n"
    return f"""{report}<section class="editions">
<h2 id="editions">Editions</h2>
{editions}
<p>The tests, the runner and the data behind each edition are at
{link(REPO, "github.com/codexpublicus/citation-bench")}. Dispute a number or an entry with an
issue there.</p>
</section>
"""


def not_found():
    return """<h1>Page not found</h1>
<p>There's no page at this address. The <a href="/index.html">front page</a> lists the
published editions.</p>
"""


def order(version):
    return [int(n) for n in version.removeprefix("v").split(".")]


def build(editions, out, drafts):
    """Render into a new directory. Returns the manifests rendered, newest first."""
    if out.exists() and any(out.iterdir()):
        raise SystemExit(f"{out} isn't empty; remove it first")
    shutil.copytree(
        SITE,
        out,
        ignore=shutil.ignore_patterns("footer.html", "README.md"),
        dirs_exist_ok=True,
    )
    found = [d for d in editions.iterdir() if (d / "manifest.json").exists()]
    manifests, newest = [], None
    for d in sorted(found, key=lambda d: order(d.name), reverse=True):
        if (
            json.loads((d / "manifest.json").read_text(encoding="utf-8"))["draft"]
            and not drafts
        ):
            continue
        manifest, results = render_edition(d, out / "editions" / d.name)
        manifests.append(manifest)
        newest = newest or results
    any_draft = any(m["draft"] for m in manifests)
    text = page(
        TITLE,
        front(manifests, newest),
        "index",
        manifests[0]["edition"] if manifests else None,
        any_draft,
        front=True,
    )
    (out / "index.html").write_text(text, encoding="utf-8")
    # Served at whatever address was asked for, so its links start at the site's root.
    (out / "404.html").write_text(
        page(f"Not found · {TITLE}", not_found(), draft=any_draft, root="/"),
        encoding="utf-8",
    )
    published = [m for m in manifests if not m["draft"]]
    if published:
        v = published[0]["edition"]
        latest = {"edition": v, "manifest": f"/editions/{v}/manifest.json"}
        (out / "editions" / "latest.json").write_text(
            json.dumps(latest) + "\n", encoding="utf-8"
        )
    return manifests


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--editions", type=Path, default=ROOT / "editions")
    ap.add_argument("--drafts", action="store_true", help="render drafts too")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    manifests = build(args.editions, args.out, args.drafts)
    print(f"{args.out}: {', '.join(m['edition'] for m in manifests) or 'no editions'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
