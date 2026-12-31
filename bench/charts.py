"""The report page: an edition's results.json as small ranked bar charts.

The first half turns the results into measures, which are plain data: a title, and a bar
for each engine, best first. The second half turns measures into HTML with inline SVG.
bench/render.py puts the page on the site.

A new engine needs a slot in COLORS. From three engines on, results.json also needs what
each engine and any engine found of each type (`found`, `any`) and what each pair found
(`pairs`); with two engines they follow from the counts that are there.
"""

from typing import NamedTuple

from markup import num

# Each engine's color, by name, so that a new engine never recolors the others. The colors
# themselves are --e1 to --e8 in site/style.css.
COLORS = {"citare": 1, "eyecite": 2}
SLOTS = 8

TYPES = {
    "full_case": "Full case",
    "full_law": "Statute",
    "id": "Id.",
    "short_case": "Short case",
    "supra": "Supra",
    "reference": "Name only",
    "full_journal": "Journal",
}
# A bare section sign, which no chart but the overlap counts.
UNPLACED = "unknown"
SETUPS = {"AhocorasickTokenizer": "default", "HyperscanTokenizer": "Hyperscan"}


class Bar(NamedTuple):
    engine: str
    setup: str
    value: float | None  # None: not measured
    text: str
    detail: str  # the hover text


class Measure(NamedTuple):
    title: str
    unit: str
    bars: list[Bar]  # best first, engines without a value last
    top: float  # the value of a full-width bar


class Pair(NamedTuple):
    a: str
    b: str
    both: int
    either: int
    only: dict[str, int] | None  # known when these are the edition's only two engines


def slot(engine):
    """The engine's color, 1 to 8."""
    n = COLORS.get(engine)
    if n is None or n > SLOTS:
        raise ValueError(
            f"{engine} has no color: give it a free number from 1 to {SLOTS} in "
            "bench/charts.py, COLORS"
        )
    return n


def share(part, whole, places=0):
    """A percentage that says 100% only for all of it and 0% only for none."""
    if not whole:
        return "n/a"
    if part in (0, whole):
        return "100%" if part else "0%"
    p = 100 * part / whole
    if p >= 99:
        return f"{min(p, 99.9):.1f}%"
    least = 10**-places
    return f"<{least:g}%" if p < least / 2 else f"{p:.{places}f}%"


def quantity(value):
    """A time to about three figures."""
    if value >= 100:
        return f"{value:,.0f}"
    if value >= 10:
        return f"{value:.1f}"
    return "<0.01" if 0 < value < 0.005 else f"{value:.2f}"


def ranked(title, unit, bars, top, lowest_first=False):
    """A measure with its bars best first; ties keep the edition's order of engines."""

    def key(bar):
        if bar.value is None:
            return (1, 0)
        return (0, bar.value if lowest_first else -bar.value)

    return Measure(title, unit, sorted(bars, key=key), top)


def unmeasured(engine):
    return Bar(engine, "", None, "not measured", "not measured")


def share_bar(engine, part, whole, verb=""):
    if part is None or not whole:
        return unmeasured(engine)
    detail = f"{num(part)} of {num(whole)}" + (f" {verb}" if verb else "")
    return Bar(engine, "", part / whole, share(part, whole), detail)


def engines(results):
    return [e["name"] for e in results["engines"]]


def primary(results):
    return next(c for c in results["agreement"]["corpora"] if c["role"] == "primary")


def total(counts):
    """The sum, or None if one of them wasn't measured."""
    counts = list(counts)
    return None if None in counts else sum(counts)


def type_counts(results, kind):
    """What each engine found of a type, and what at least one of them found."""
    names, n = engines(results), primary(results)["by_type"][kind]
    if "found" in n and "any" in n:
        return {e: n["found"].get(e) for e in names}, n["any"]
    if len(names) > 2:
        raise ValueError(
            f"by_type.{kind} in results.json needs `found` and `any` with "
            f"{len(names)} engines: what each one found, and what at least one did"
        )
    found = {e: n["both"] + n["only"][e] if e in n["only"] else None for e in names}
    return found, n["both"] + sum(n["only"].values())


def citations(results):
    """Every citation at least one engine found in the primary corpus."""
    return sum(type_counts(results, k)[1] for k in primary(results)["by_type"])


def found(results):
    names = engines(results)
    counts = {
        TYPES.get(k, k): type_counts(results, k)
        for k in primary(results)["by_type"]
        if k != UNPLACED
    }
    everything = (
        {e: total(c[e] for c, _ in counts.values()) for e in names},
        sum(n for _, n in counts.values()),
    )
    rows = [("All types", everything)]
    rows += sorted(counts.items(), key=lambda row: -row[1][1])
    return [
        ranked(title, num(n), [share_bar(e, c[e], n) for e in names], 1)
        for title, (c, n) in rows
    ]


def known(results):
    names = engines(results)
    scores = results["accuracy"]["statutes"]["engines"]
    kinds = next(iter(scores.values()))["by_kind"]
    alone = {"state statute": "State statute", "court rule": "Court rule"}
    groups = {title: [kind] for kind, title in alone.items() if kind in kinds}
    groups["Other law"] = [k for k in kinds if k not in alone]

    def right(engine, group):
        if engine not in scores:
            return None
        by_kind = scores[engine]["by_kind"]
        return sum(
            round((by_kind[k]["found"]["recall"] or 0) * by_kind[k]["expected"])
            for k in group
        )

    out = []
    for title, group in groups.items():
        n = sum(kinds[k]["expected"] for k in group)
        bars = [share_bar(e, right(e, group), n, "found") for e in names]
        out.append(ranked(title, num(n), bars, 1))
    tests = results["conformance"]["kinds"].values()
    n = sum(k["vectors"] for k in tests)
    passed = {e: total(k["passed"].get(e) for k in tests) for e in names}
    bars = [share_bar(e, passed[e], n, "passed") for e in names]
    return [*out, ranked("eyecite's tests", num(n), bars, 1)]


def timings(results):
    """The one machine whose times are charted: the first that isn't for a draft only."""
    runners = results["speed"]["runners"]
    return next((r for r in runners if not r["draft_only"]), next(iter(runners), None))


def speed(results):
    """No measures if nothing was timed."""
    runner = timings(results)
    if runner is None:
        return []
    corpus = primary(results)["corpus"]
    rows = [r for r in runner["rows"] if r["corpus"] == corpus]

    def bars(key, unit):
        for engine in engines(results):
            mine = [r for r in rows if r["engine"] == engine]
            if not mine:
                yield unmeasured(engine)
            for r in mine:
                setup = SETUPS.get(r.get("tokenizer"), r.get("tokenizer", ""))
                if r[key] is None:
                    yield unmeasured(engine)._replace(setup=setup)
                    continue
                text = quantity(r[key])
                detail = f"{text} {unit}"
                if key in r.get("spread", {}):
                    low, high = map(quantity, r["spread"][key])
                    detail = f"lowest round {low} {unit}, highest {high} {unit}"
                yield Bar(engine, setup, r[key], text, detail)

    out = []
    for title, unit, key in (
        ("Per KB", "ms", "ms_per_kb"),
        ("Slowest opinion", "ms", "ms_max"),
        ("Start-up", "s", "cold_start_s"),
    ):
        found = list(bars(key, unit))
        top = max((b.value or 0 for b in found), default=0)
        out.append(ranked(title, unit, found, top, lowest_first=True))
    return out


def failed(results):
    corpus = primary(results)
    opinions = num(corpus["opinions"])
    bars = []
    for e in engines(results):
        n = corpus["errors"].get(e)
        bars.append(
            unmeasured(e)
            if n is None
            else Bar(e, "", n, num(n), f"{num(n)} of {opinions} opinions")
        )
    # One or two failures shouldn't fill the chart.
    top = max(3, *(b.value or 0 for b in bars))
    return ranked("Failed", f"of {opinions} opinions", bars, top, lowest_first=True)


def overlap(results):
    """What each two engines found, bare section signs included."""
    names, c = engines(results), primary(results)
    if len(names) == 2:
        a, b = names
        only = {e: c["only"].get(e, 0) for e in names}
        return [Pair(a, b, c["both"], c["either"], only)]
    if len(names) > 2 and "pairs" not in c:
        raise ValueError(
            f"{c['corpus']} in results.json needs `pairs` with {len(names)} engines: "
            "for each two of them, what both found and what either did"
        )
    return [
        Pair(*p["engines"], p["both"], p["either"], None) for p in c.get("pairs", [])
    ]
