"""The static pages: what every page has to say, and what no page may have."""

import json
import re
import shutil

import charts
import pytest
import render
from conftest import grown

# The newest edition in the repo. The tests that need a draft copy it as one.
NEWEST = max((render.ROOT / "editions").glob("v*"), key=lambda d: render.order(d.name))


def as_edition(tmp_path, name="v2027.01.05", draft=False):
    """The newest edition copied as another edition."""
    d = tmp_path / "editions" / name
    shutil.copytree(NEWEST, d)
    for file in ("manifest.json", "results.json"):
        data = json.loads((d / file).read_text(encoding="utf-8"))
        data |= {"edition": name, "draft": draft}
        (d / file).write_text(json.dumps(data), encoding="utf-8")
    return d


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("site")
    out = tmp / "out"
    render.build(as_edition(tmp, NEWEST.name, draft=True).parent, out, drafts=True)
    return out


def pages(site):
    return {
        p.relative_to(site).as_posix(): p.read_text("utf-8")
        for p in site.rglob("*.html")
    }


def test_every_page_marks_the_draft_and_states_the_terms(site):
    found = pages(site)
    assert len(found) >= 6
    for text in found.values():
        assert "<strong>Draft.</strong>" in text
        assert "https://creativecommons.org/licenses/by-nc-nd/4.0/" in text
        assert 'content="noindex"' in text


def test_no_scripts_inline_styles_or_other_hosts(site):
    for name, text in pages(site).items():
        assert not re.search(r"<script|<style|\sstyle=|\son\w+=|javascript:", text), (
            name
        )
        loaded = re.findall(r'<(?:link|img|source)[^>]+(?:href|src)="([^"]+)"', text)
        assert loaded and not [u for u in loaded if "//" in u], name
    css = (site / "style.css").read_text("utf-8")
    assert "http" not in css and "@import" not in css


def test_links_within_the_site_resolve(site):
    for name, text in pages(site).items():
        here = (site / name).parent
        for href in re.findall(r'(?:href)="([^"]+)"', text):
            if re.match(r"[a-z]+:", href):
                continue
            path, _, anchor = href.partition("#")
            # / is the site's root, which only the 404 page links from
            base = site if path.startswith("/") else here
            target = base / path.lstrip("/") if path else site / name
            assert target.exists(), f"{name}: {href}"
            if anchor:
                assert f'id="{anchor}"' in target.read_text("utf-8"), f"{name}: {href}"


def section(text, anchor):
    """From one h2 to the next."""
    return re.search(rf'<h2 id="{anchor}">.*?(?=<h2|</main>)', text, re.DOTALL)[0]


def test_agreement_and_accuracy_stay_apart(site):
    text = (site / "editions" / NEWEST.name / "results.html").read_text("utf-8")
    assert "accura" not in section(text, "agreement").lower()
    assert "agree" not in section(text, "accuracy").lower()
    assert "This is\nnot a score" in section(text, "disagreements")
    for anchor in ("conformance", "accuracy", "disagreements", "agreement"):
        assert "rovenance" in section(text, anchor), anchor
    assert "United States law" in section(text, "caveats")


def test_draft_timings_say_so():
    results = json.loads((NEWEST / "results.json").read_text("utf-8"))
    runner = {**results["speed"]["runners"][0], "draft_only": True, "note": "Shared."}
    results["speed"]["runners"] = [runner]
    text = render.speed_section(results, render.engine_names(results))
    assert "(draft only)" in text and '<p class="caution">Shared.</p>' in text


def timing_block(above):
    row = {
        "engine": "eyecite",
        "tokenizer": "HyperscanTokenizer",
        "corpus": "stare-pub-v1",
        "ms_per_kb": 2.4,
        "ms_mean": 25.0,
        "ms_median": 3.6,
        "ms_max": 1234.0,
        "cold_start_s": 16.7,
        "spread": {"ms_per_kb": [2.31, 2.95], "cold_start_s": [16.0, 18.0]},
        "citations": 1,
        "errors": 0,
        "started": "2027-01-01T00:00:00+00:00",
    }
    method = {
        "rounds": 7,
        "load_threshold": 8.0,
        "wait_limit_s": 90.0,
        "rounds_above_threshold": above,
        "load": [4.21, 14.02],
        "run_url": "https://github.com/codexpublicus/citation-bench/actions/runs/1",
    }
    host = {"cpu": "Example", "cores": 16, "logical_cpus": 32}
    block = {"runner": "homelab", "draft_only": False, "host": host}
    return {"runners": [{**block, "method": method, "rows": [row]}]}


def test_timing_rounds_state_their_method_and_spread():
    names = {"eyecite": "eyecite 2.7.8"}
    text = " ".join(render.speed_section({"speed": timing_block(2)}, names).split())
    for said in (
        "one process answering one opinion at a time",
        "median of 7 rounds",
        "The machine is shared",
        "up to 90 seconds",
        "below 8, on 32 logical CPUs",
        "Before 2 of the 7 rounds it didn't",
        "between 4.2 and 14.0",
        "actions/runs/1",
        "2.31 to 2.95",
        "16.00 to 18.00",
    ):
        assert said in text, said
    text = render.speed_section({"speed": timing_block(0)}, names)
    assert "It did before every round." in text


def test_every_entry_says_who_judged_it(site):
    text = (site / "editions" / NEWEST.name / "misses.html").read_text("utf-8")
    entries = re.findall(r"<article.*?</article>", text, re.DOTALL)
    assert len(entries) == len(render.ndjson(NEWEST / "misses.ndjson"))
    for e in entries:
        visible = e.split("<details>")[0]
        assert "Judged by an AI agent" in visible or "Checked by the project" in visible


def test_drafts_are_left_out_unless_asked_for(tmp_path):
    out = tmp_path / "out"
    as_edition(tmp_path, "v2027.01.05", draft=True)
    as_edition(tmp_path, "v2027.01.04")
    as_edition(tmp_path, "v2027.01.04.2")
    made = render.build(tmp_path / "editions", out, drafts=False)
    assert [m["edition"] for m in made] == ["v2027.01.04.2", "v2027.01.04"]
    assert "Draft." not in (out / "index.html").read_text("utf-8")
    latest = json.loads((out / "editions" / "latest.json").read_text("utf-8"))
    assert latest["edition"] == "v2027.01.04.2"


def test_a_draft_is_never_the_latest(site):
    assert not (site / "editions" / "latest.json").exists()


def test_the_404_page_works_at_any_address(site):
    text = (site / "404.html").read_text("utf-8")
    links = re.findall(r'href="([^"#]+)"', text)
    assert "/style.css" in links and "/index.html" in links
    assert not [u for u in links if not re.match(r"/|https://", u)]


def test_latest_json_exists_only_with_a_published_edition(tmp_path):
    """The deploy workflow deploys only when the build without drafts wrote latest.json."""
    out = tmp_path / "out"
    made = render.build(render.ROOT / "editions", out, drafts=False)
    assert (out / "editions" / "latest.json").exists() == bool(made)
    drafts = as_edition(tmp_path, draft=True).parent
    assert render.build(drafts, tmp_path / "none", drafts=False) == []
    assert not (tmp_path / "none" / "editions").exists()


def test_an_existing_site_isnt_overwritten(tmp_path):
    (tmp_path / "x").write_text("")
    with pytest.raises(SystemExit, match="isn't empty"):
        render.build(NEWEST.parent, tmp_path, drafts=True)


def entry(text, expected, returned, **resolution):
    e = {
        "input": {"input": {"text": text, "format": "plain"}},
        "expected": {"citations": expected},
    }
    r = {"citations": returned}
    if resolution:
        e["expected"]["resolution"] = resolution["want"]
        r["resolution"] = resolution["have"]
    return [re.sub(r"<[^>]+>", "", line) for line in render.differences(e, r)]


def cite(start, end, type_="full_case", **kw):
    return {"type": type_, "span": [start, end], "groups": {}, "metadata": {}, **kw}


def test_differences_read_as_sentences():
    text = "1 U.S. 1 (1990) id."
    case = cite(0, 8, year=1990)
    assert entry(text, [case, cite(16, 19, "id")], [cite(0, 8, year=1991)]) == [
        "1 U.S. 1 (full case citation): year is 1991, should be 1990",
        "Not returned: id. (id. citation)",
    ]
    assert entry(text, [], [case]) == [
        "Returned, and wrong: 1 U.S. 1 (full case citation)"
    ]
    both = [case, cite(16, 19, "id")]
    assert entry(text, both, both, want=[0, 0], have=[0, None]) == [
        "id. (id. citation) resolves to nothing, should be to 1 U.S. 1 (full case citation)"
    ]


def test_text_from_an_entry_is_escaped():
    assert render.prose("a <b> `<i>x</i>`") == (
        "a &lt;b&gt; <code>&lt;i&gt;x&lt;/i&gt;</code>"
    )


def test_a_ruled_correction_renders():
    c = {
        "id": "C-0001",
        "source": {"slug": "us", "volume": "1", "page": "2"},
        "text": {"before": "see ", "at": "1 U.S. l", "after": " (1990)"},
        "expected": [
            cite(0, 8, groups={"volume": "1", "reporter": "U.S.", "page": "1"})
        ],
        "reason": "ocr-damage",
        "status": "active",
        "evidence": "The scan.",
        "ruled": {"by": "owner", "date": "2027-01-02"},
    }
    text = render.corrections_page([c])
    assert "<mark>1 U.S. l</mark>" in text and "1 U.S. 1" in text
    assert "Ruled by the project" in text


# The report


def visible(text):
    """The page's text, without the head, the hover text or the tags."""
    body = text.split("<body>")[-1]
    body = re.sub(r"<title>.*?</title>", "", body, flags=re.DOTALL)
    return " ".join(re.sub(r"<[^>]+>", "", body).split())


def data(name):
    return json.loads((NEWEST / f"{name}.json").read_text("utf-8"))


@pytest.fixture(scope="module")
def published(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("published")
    render.build(as_edition(tmp, NEWEST.name).parent, tmp / "out", drafts=False)
    return tmp / "out"


def reports(site):
    """The two pages with the newest edition's report."""
    names = ("index.html", f"editions/{NEWEST.name}/index.html")
    return {name: (site / name).read_text("utf-8") for name in names}


def test_the_site_opens_on_the_newest_report(published):
    front, own = reports(published).values()
    assert "<h1>Citation engine benchmark</h1>" in front
    assert f'href="editions/{NEWEST.name}/results.html"' in front
    assert f'href="editions/{NEWEST.name}/index.html"' in front
    assert 'href="results.html"' in own and 'href="../../index.html"' in own
    for text in (front, own):
        for kept in ("Free Law Project", "Terms", "cp-footer"):
            assert kept in text


def test_every_address_stays(published):
    d = published / "editions" / NEWEST.name
    for page in ("index", "results", "misses", "corrections", "changes"):
        assert (d / f"{page}.html").exists()
    for file in render.FILES:
        assert (d / file).read_bytes() == (NEWEST / file).read_bytes() or file in (
            "manifest.json",
            "results.json",
        )
    details = (d / "results.html").read_text("utf-8")
    for anchor in [
        "caveats",
        "conformance",
        "accuracy",
        "disagreements",
        "agreement",
        "speed",
        "absent",
    ]:
        assert f'<h2 id="{anchor}">' in details


@pytest.fixture(scope="module")
def first(tmp_path_factory):
    """The first edition's report, whatever has been published since."""
    editions = tmp_path_factory.mktemp("first") / "editions"
    shutil.copytree(render.ROOT / "editions" / "v2026.12.31", editions / "v2026.12.31")
    out = editions.parent / "out"
    render.build(editions, out, drafts=False)
    return [
        (out / name).read_text("utf-8")
        for name in ("index.html", "editions/v2026.12.31/index.html")
    ]


def test_the_report_has_every_number(first):
    for text in first:
        for said in (
            "20,099 of 20,149",
            "18,743 of 20,149",
            "13,656 of 13,659",
            "13,601 of 13,659",
            "5 of 72 found",
            "2 of 12 found",
            "4 of 9 found",
            "267 of 278 passed",
            "278 of 278 passed",
            "lowest round 0.52 ms, highest 0.61 ms",
        ):
            assert said in text, said
        read = visible(text)
        for said in (
            "citare, 0.55 ms",
            "eyecite (Hyperscan), 2.43 ms",
            "eyecite (default), 6.47 ms",
            "eyecite, 34%",
            "Both 20,077 90.9%",
            "Only citare 1,406 6.4%",
            "Only eyecite 608 2.8%",
            "22,091",
            "All types is citare 97.2%, eyecite 93.6%.",
            "of 1,000 opinions citare, 0 eyecite, 2",
        ):
            assert said in read, said


def test_the_report_says_how_to_read_it(first):
    for text in first:
        read = visible(text)
        for said in (
            "Programs that find legal citations in United States court opinions.",
            "citare is made by this project; eyecite by Free Law Project.",
            "lower is better; how it was timed",
            "unchecked; eyecite's default setup",
            "in sets that favor citare (maintainer reviewed 48 of 93)",
            "last: eyecite's own tests passed",
            "Bare § signs are left out of the shares",
        ):
            assert read.count(said) == 1, said
        assert read.count("made by this project") == 1


def test_the_shares_are_of_eyecites_default_setup():
    """found_note says so: the corpus run has to be the default tokenizer's."""
    results = data("results")
    corpus = charts.primary(results)
    rows = results["speed"]["runners"][0]["rows"]
    default = [r for r in rows if r.get("tokenizer") == "AhocorasickTokenizer"]
    assert [r["citations"] for r in default] == [corpus["citations"]["eyecite"]]


def bar_widths(text):
    return [float(w) for w in re.findall(r'<svg width="([\d.]+)%"', text)]


def test_bars_are_as_wide_as_their_numbers():
    results = data("results")
    for m in [*charts.speed(results), *charts.found(results), *charts.known(results)]:
        drawn = [b for b in m.bars if b.value]
        want = [max(100 * b.value / m.top, 0.5) for b in drawn]
        assert bar_widths(charts.bars(m)) == pytest.approx(want, abs=0.006), m.title
    half = charts.Bar("citare", "", 0.25, "25%", "")
    assert bar_widths(charts.row(half, 1)) == [25]
    start = charts.Measure(
        "Start-up",
        "s",
        [
            charts.Bar("citare", "", 0.0442, "0.04", ""),
            charts.Bar("eyecite", "", 0.3926, "0.39", ""),
            charts.Bar("eyecite", "", 16.9012, "16.9", ""),
        ],
        16.9012,
    )
    assert bar_widths(charts.bars(start)) == [0.5, 2.32, 100]


def test_failed_has_numbers_and_no_bars(first):
    for text in first:
        assert "<svg" not in re.search(r'id="failed".*?</section>', text, re.DOTALL)[0]


def test_the_split_bar_is_to_scale():
    pair = charts.Pair("citare", "eyecite", 60, 100, {"citare": 30, "eyecite": 10})
    text = charts.split_bar(pair)
    rects = re.findall(r'<rect class="([^"]+)" x="([^"]+)" width="([^"]+)"', text)
    assert rects == [
        ("both e1 e2", "0.00%", "60.00%"),
        ("e1", "60.00%", "30.00%"),
        ("e2", "90.00%", "10.00%"),
    ]


def test_the_pair_table_puts_each_pair_in_its_cell(monkeypatch):
    names = ["citare", "eyecite", "Engine C", "Engine D"]
    monkeypatch.setitem(charts.COLORS, "Engine C", 3)
    monkeypatch.setitem(charts.COLORS, "Engine D", 4)
    pairs = [
        charts.Pair("citare", "eyecite", 100, 100, None),
        charts.Pair("Engine C", "citare", 50, 100, None),
        charts.Pair("eyecite", "Engine C", 1, 1000, None),
        charts.Pair("citare", "Engine D", 80, 100, None),
        charts.Pair("eyecite", "Engine D", 35, 100, None),
    ]
    text = charts.pair_table(pairs, names)
    rows = re.findall(r"<tr>(.*?)</tr>", text.split("<tbody>")[1], re.DOTALL)
    cells = [re.findall(r'<td class="([^"]+)"[^>]*>([^<]+)', r) for r in rows]
    assert cells == [
        [("s6 e2 e1", "100")],
        [("s3 e3 e1", "50"), ("s0 e3 e2", "&lt;1")],
        [("s5 e4 e1", "80"), ("s2 e4 e2", "35")],
    ]
    assert '<td title="Engine D and Engine C: not measured">n/a</td>' in rows[2]
    heads = r'<th scope="(\w+)" title="([^"]+)"><span aria-hidden="true">([^<]+)</span><span class="vh">([^<]+)</span></th>'
    assert re.findall(heads, text) == [
        ("col", "citare", "cit.", "citare"),
        ("col", "eyecite", "eye.", "eyecite"),
        ("col", "Engine C", "C", "Engine C"),
        ("row", "eyecite", "eye.", "eyecite"),
        ("row", "Engine C", "C", "Engine C"),
        ("row", "Engine D", "D", "Engine D"),
    ]


def test_every_engine_can_be_highlighted():
    css = (render.SITE / "style.css").read_text("utf-8")
    rule = re.search(r"((?:\.report:has\([^{]+)+)\{\s*opacity: ([\d.]+);\s*\}", css)
    assert float(rule[2]) <= 0.4
    selectors = [line.rstrip(" ,") for line in rule[1].strip().splitlines()]
    assert selectors == [
        f".report:has(.roster .e{n}:hover, .roster .e{n} :focus-visible) "
        f":is(.bars li, .legend li, .split rect, .pairs td):not(.e{n})"
        for n in range(1, charts.SLOTS + 1)
    ]


def test_the_keyboard_reaches_every_engine():
    results = data("results")
    del results["engines"][0]["url"]
    items = re.findall(r"<li.*?</li>", charts.roster(results), re.DOTALL)
    assert '<span tabindex="0">citare</span>' in items[0]
    assert re.search(r'<a href="https://[^"]+">eyecite</a>', items[1])


def test_engines_by_one_maker_are_named_together(monkeypatch):
    monkeypatch.setitem(charts.MAKERS, "A", "Acme")
    monkeypatch.setitem(charts.MAKERS, "B", "Acme")
    others = [{"name": n, "role": "made up"} for n in ("C", "D", "E")]
    named = [{"name": n} for n in ("citare", "A", "B")]
    assert visible(charts.intro(named + others)).endswith(
        "citare is made by this project; A and B by Acme; C, D and E: made up."
    )


def test_unchecked_shares_are_never_called_accuracy(published):
    for text in reports(published).values():
        read = visible(text)
        assert len(re.findall("accura", read, re.IGNORECASE)) == 1
        assert "Accuracy on real opinions isn't measured yet." in read
        assert not re.search(r"recall|precision|coverage|\bscore", read, re.IGNORECASE)
        assert "unchecked" in read and "Bare § signs" in read
        # The statute sets count a citation found, not one with every field right.
        assert "share right" not in read


def test_details_keep_what_was_run(published):
    d = published / "editions" / NEWEST.name
    text = (d / "results.html").read_text("utf-8")
    manifest = data("manifest")
    for run in manifest["runs"]:
        assert run["sha256"][:12] in text and render.esc(run["source"]) in text
    for corpus in manifest["corpora"].values():
        assert corpus["sha256"][:12] in text
    for line in manifest["reproduce"]:
        assert render.esc(line) in text
    for e in manifest["engines"]:
        assert render.esc(e["role"]) in text and render.esc(e["url"]) in text
        assert e.get("commit", "")[:7] in text
    assert manifest["citation_bench"]["commit"][:7] in text
    assert render.esc(manifest["environment"]["processes"]) in text
    for file, what in render.FILES.items():
        assert f'<a href="{file}">{file}</a>: {what}' in text
    entries = len(render.ndjson(NEWEST / "misses.ndjson"))
    assert f"{entries} patterns an engine gets wrong" in text


def test_every_color_is_in_the_stylesheet_twice():
    css = (render.SITE / "style.css").read_text("utf-8")
    for n in range(1, charts.SLOTS + 1):
        assert len(re.findall(rf"--e{n}: #[0-9a-f]{{6}};", css)) == 2, n
        assert f".e{n} {{ --c: var(--e{n}); }}" in css


def test_a_report_without_timings_says_so(tmp_path):
    results = data("results")
    results["speed"]["runners"] = []
    read = visible(charts.report_page(data("manifest"), results))
    assert "Speed No timings in this edition." in read
    assert "Timing rounds" not in read


def test_unmeasured_engines_have_no_bar():
    results = data("results")
    engine = results["engines"][1]["name"]
    runner = results["speed"]["runners"][0]
    runner["rows"] = [r for r in runner["rows"] if r["engine"] != engine]
    del results["accuracy"]["statutes"]["engines"][engine]
    for kind in results["conformance"]["kinds"].values():
        del kind["passed"][engine]
    del results["agreement"]["corpora"][0]["errors"][engine]
    text = charts.report_page(data("manifest"), results)
    rows = [r for r in re.findall(r"<li.*?</li>", text, re.DOTALL) if "not meas" in r]
    assert len(rows) == 3 + 4 + 1
    assert not [r for r in rows if "<svg" in r]
    details = render.results_page(data("manifest"), results, [], [])
    assert "not measured" in details


def test_a_missing_part_of_the_results_is_named():
    def fails(message, change):
        for page in (
            lambda r: charts.report_page(data("manifest"), r),
            lambda r: render.results_page(data("manifest"), r, [], []),
        ):
            results = data("results")
            change(results)
            with pytest.raises(ValueError, match=message):
                page(results)

    def corpus(results):
        return results["agreement"]["corpora"][0]

    def every_type(results):
        for n in corpus(results)["by_type"].values():
            del n["only"]["eyecite"]

    fails("only in results.json has nothing for eyecite", every_type)
    fails(
        r"stare-pub-.*\.only in results.json has nothing for citare",
        lambda r: corpus(r)["only"].pop("citare"),
    )
    fails(
        "accuracy.statutes.engines in results.json has no engines",
        lambda r: r["accuracy"]["statutes"]["engines"].clear(),
    )
    results = data("results")
    corpus(results)["role"] = "secondary"
    with pytest.raises(ValueError, match="no primary corpus"):
        charts.report_page(data("manifest"), results)
    results = data("results")
    results["conformance"]["known_failures"].clear()
    with pytest.raises(ValueError, match="known_failures.*nothing for citare"):
        render.results_page(data("manifest"), results, [], [])


def test_the_front_page_works_with_nothing_published(tmp_path):
    drafts = as_edition(tmp_path, draft=True).parent
    render.build(drafts, tmp_path / "out", drafts=False)
    text = (tmp_path / "out" / "index.html").read_text("utf-8")
    assert "None published yet." in text and "v2027.01.05" not in text
    assert "<svg class" not in text.split("cp-footer")[0]


def test_a_draft_reaches_the_front_page_only_when_asked_for(tmp_path):
    as_edition(tmp_path, "v2027.01.05", draft=True)
    editions = as_edition(tmp_path, "v2027.01.04").parent
    for drafts, edition in ((False, "2027.01.04"), (True, "2027.01.05")):
        out = tmp_path / str(drafts)
        render.build(editions, out, drafts=drafts)
        front = (out / "index.html").read_text("utf-8")
        assert f"<dd>{edition}</dd>" in front
        assert ("v2027.01.05" in front) == drafts


@pytest.fixture
def six(tmp_path, monkeypatch):
    d = as_edition(tmp_path, "v2027.01.05")
    results = grown(json.loads((d / "results.json").read_text("utf-8")), monkeypatch)
    manifest = json.loads((d / "manifest.json").read_text("utf-8"))
    known = {e["name"] for e in manifest["engines"]}
    manifest["engines"] += [
        {**e, "url": "https://example.org/"}
        for e in results["engines"]
        if e["name"] not in known
    ]
    (d / "results.json").write_text(json.dumps(results), encoding="utf-8")
    (d / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    render.build(d.parent, tmp_path / "out", drafts=False)
    return tmp_path / "out"


def test_six_engines(six):
    text = (six / "index.html").read_text("utf-8")
    lists = re.findall(r'<ul class="bars".*?</ul>', text, re.DOTALL)
    assert len(lists) == 3 + 8 + 4 + 1
    for i, bars in enumerate(lists):
        rows = re.findall(r'<li class="(e\d)"><span class="who">([^<]+)', bars)
        assert len(rows) == (7 if i < 3 else 6)
        for color, who in rows:
            name = who.split(" (")[0]
            assert color == f"e{charts.COLORS[name]}"
    assert re.search(r'<li class="e1"><span class="who">citare', text)
    assert re.search(r'<li class="e2"><span class="who">eyecite', text)
    read = visible(text)
    assert "All types is citare 97.2%, eyecite 93.6%, Engine C 70.0%, " in read
    assert "Engine C, Engine D, Engine E and Engine F: made up." in read
    pairs = re.search(r'<table class="pairs">.*?</table>', text, re.DOTALL)[0]
    assert len(re.findall(r'<td class="s\d', pairs)) == 15


def test_short_names_stay_apart():
    assert charts.short_names(["citare", "eyecite", "Engine C", "Engine D"]) == {
        "citare": "cit.",
        "eyecite": "eye.",
        "Engine C": "C",
        "Engine D": "D",
    }
    assert charts.short_names(["lexparse", "lexcite", "lex"]) == {
        "lexparse": "le1",
        "lexcite": "le2",
        "lex": "lex",
    }
    alike = [f"legal-citation-{w}" for w in ("parser", "parsing", "finder", "tool")]
    assert list(charts.short_names(alike).values()) == ["pa1", "pa2", "fin.", "too."]
