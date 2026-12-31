"""The report's measures: each number against the published edition's results.json."""

import copy
import json

import charts
import pytest
import schemas
from conftest import ROOT, grown

EDITION = ROOT / "editions" / "v2026.12.31"


@pytest.fixture
def results():
    return json.loads((EDITION / "results.json").read_text(encoding="utf-8"))


def table(measures):
    """{title: {who: (value, text, detail)}}, in the order the bars are drawn."""
    return {
        m.title: {
            f"{b.engine} {b.setup}".strip(): (b.value, b.text, b.detail) for b in m.bars
        }
        for m in measures
    }


@pytest.mark.parametrize(
    ("part", "whole", "text"),
    [
        (13659, 13659, "100%"),
        (13658, 13659, "99.9%"),
        (13601, 13659, "99.6%"),
        (1833, 1854, "99%"),
        (686, 2027, "34%"),
        (1, 1000, "<1%"),
        (0, 5, "0%"),
        (0, 0, "n/a"),
    ],
)
def test_share_never_rounds_to_all_or_nothing(part, whole, text):
    assert charts.share(part, whole) == text


@pytest.mark.parametrize(
    ("part", "whole", "text"),
    [
        (20077, 22091, "90.9%"),
        (99999, 100000, "99.9%"),
        (1, 100000, "<0.1%"),
        (0, 5, "0%"),
        (5, 5, "100%"),
    ],
)
def test_share_to_one_decimal(part, whole, text):
    assert charts.share(part, whole, places=1) == text


def test_found_counts_what_any_engine_found(results):
    measures = charts.found(results)
    assert [(m.title, m.unit) for m in measures] == [
        ("All types", "20,149"),
        ("Full case", "13,659"),
        ("Statute", "2,027"),
        ("Id.", "1,854"),
        ("Short case", "1,799"),
        ("Supra", "773"),
        ("Name only", "19"),
        ("Journal", "18"),
    ]
    assert all(m.top == 1 for m in measures)
    t = table(measures)
    assert t["All types"]["citare"][2] == "20,099 of 20,149"
    assert t["All types"]["eyecite"][2] == "18,743 of 20,149"
    assert t["Full case"]["citare"] == (
        13656 / 13659,
        "99.9%",
        "13,656 of 13,659",
    )
    assert t["Full case"]["eyecite"][1:] == ("99.6%", "13,601 of 13,659")
    assert t["Statute"]["eyecite"][1] == "34%"


def test_known_answers(results):
    measures = charts.known(results)
    assert [(m.title, m.unit) for m in measures] == [
        ("State statute", "72"),
        ("Court rule", "12"),
        ("Other law", "9"),
        ("eyecite's tests", "278"),
    ]
    got = {m: {e: b[2] for e, b in bars.items()} for m, bars in table(measures).items()}
    assert got == {
        "State statute": {"citare": "72 of 72 found", "eyecite": "5 of 72 found"},
        "Court rule": {"citare": "2 of 12 found", "eyecite": "0 of 12 found"},
        "Other law": {"citare": "4 of 9 found", "eyecite": "4 of 9 found"},
        "eyecite's tests": {
            "eyecite": "278 of 278 passed",
            "citare": "267 of 278 passed",
        },
    }
    assert [b.engine for b in measures[3].bars] == ["eyecite", "citare"]


def test_speed_has_a_bar_per_engine_and_setup(results):
    per_kb, slowest, start = charts.speed(results)
    assert [(b.engine, b.setup, b.text) for b in per_kb.bars] == [
        ("citare", "", "0.55"),
        ("eyecite", "Hyperscan", "2.43"),
        ("eyecite", "default", "6.47"),
    ]
    assert (per_kb.unit, per_kb.top) == ("ms", 6.4657)
    assert per_kb.bars[0].detail == "lowest round 0.52 ms, highest 0.61 ms"
    assert [b.text for b in slowest.bars] == ["214", "1,186", "2,292"]
    assert (start.title, start.unit) == ("Start-up", "s")
    assert [b.text for b in start.bars] == ["0.04", "0.39", "16.9"]


def test_speed_uses_one_machine_and_the_primary_corpus(results):
    published = results["speed"]["runners"][0]
    other = copy.deepcopy(published) | {"runner": "laptop", "draft_only": True}
    other["rows"][0]["ms_per_kb"] = 0.01
    results["speed"]["runners"] = [other, published]
    published["rows"].append(
        {**published["rows"][0], "corpus": "courtlistener-10pct", "ms_per_kb": 0.02}
    )
    assert [b.text for b in charts.speed(results)[0].bars] == ["0.55", "2.43", "6.47"]


def test_failed_counts_opinions(results):
    m = charts.failed(results)
    assert [(b.engine, b.value, b.text) for b in m.bars] == [
        ("citare", 0, "0"),
        ("eyecite", 2, "2"),
    ]
    assert m.unit == "of 1,000 opinions"


def test_overlap_of_two(results):
    (pair,) = charts.overlap(results)
    assert (pair.a, pair.b, pair.both, pair.either) == (
        "citare",
        "eyecite",
        20077,
        22091,
    )
    assert pair.only == {"citare": 1406, "eyecite": 608}
    assert charts.citations(results) == 22091


def test_an_engine_that_wasnt_measured_says_so(results):
    del results["speed"]["runners"][0]["rows"][0]
    del results["accuracy"]["statutes"]["engines"]["citare"]
    del results["conformance"]["kinds"]["find"]["passed"]["citare"]
    del results["agreement"]["corpora"][0]["errors"]["citare"]
    results["speed"]["runners"][0]["rows"][0]["cold_start_s"] = None
    *timed, start = charts.speed(results)
    for m in [*timed, *charts.known(results), charts.failed(results)]:
        last = m.bars[-1]
        assert (last.engine, last.value, last.text) == ("citare", None, "not measured")
    assert [(b.engine, b.setup, b.text) for b in start.bars] == [
        ("eyecite", "Hyperscan", "16.9"),
        ("citare", "", "not measured"),
        ("eyecite", "default", "not measured"),
    ]


def test_an_edition_without_timings_has_no_speed(results):
    results["speed"]["runners"] = []
    assert charts.speed(results) == []


def test_a_third_engine_needs_its_own_counts(results, monkeypatch):
    monkeypatch.setitem(charts.COLORS, "Engine C", 3)
    results["engines"].append({"name": "Engine C", "version": "1"})
    with pytest.raises(ValueError, match=r"full_case.*`found` and `any`"):
        charts.found(results)
    with pytest.raises(ValueError, match="`pairs`"):
        charts.overlap(results)


def test_six_engines_rank_in_every_chart(results, monkeypatch):
    six = grown(results, monkeypatch)
    assert not schemas.problems(schemas.validator("results"), [six], lambda r: "six")
    for m in charts.found(six) + charts.known(six):
        assert len(m.bars) == 6
        values = [b.value for b in m.bars]
        assert values == sorted(values, reverse=True)
    assert table(charts.found(six))["All types"]["citare"][2] == "20,099 of 20,149"
    assert len(charts.overlap(six)) == 15


def test_colors_are_fixed_and_run_out_loudly(monkeypatch):
    assert (charts.slot("citare"), charts.slot("eyecite")) == (1, 2)
    assert len(set(charts.COLORS.values())) == len(charts.COLORS)
    with pytest.raises(ValueError, match=r"bench/charts\.py.*COLORS"):
        charts.slot("Engine C")
    monkeypatch.setitem(charts.COLORS, "Engine I", 9)
    with pytest.raises(ValueError, match=r"bench/charts\.py.*COLORS"):
        charts.slot("Engine I")
