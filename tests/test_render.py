"""The static pages: what every page has to say, and what no page may have."""

import json
import re
import shutil

import pytest
import render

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
