"""The diff between two editions, on small made-up registers."""

import changes
import pytest


def entry(eid, citare="open", eyecite=None, **kw):
    engines = [{"name": "citare", "status": citare}]
    if citare == "fixed":
        engines[0]["fixed_in"] = "0.8.0"
    if eyecite:
        engines.append({"name": "eyecite", "status": eyecite})
    return {"id": eid, "engines": engines, "opened": None, "history": [], **kw}


def results(find=220, agreement=0.9, known=2):
    return {
        "conformance": {
            "kinds": {"find": {"vectors": 231, "passed": {"citare": find}}},
            "known_failures": {"citare": {"vectors": [{}] * known}},
        },
        "agreement": {"corpora": [{"corpus": "stare-pub", "agreement": agreement}]},
    }


def test_a_first_edition_is_diffed_against_nothing():
    now = changes.stamp([entry("M-0001")], [], "v2026.12.29")
    assert now[0]["opened"] == "v2026.12.29"
    assert now[0]["history"] == []
    out = changes.changes("v2026.12.29", None, now, [], results())
    assert out["from"] is None
    assert out["misses"] == {
        "opened": ["M-0001"],
        "fixed": [],
        "status_changes": [],
        "withdrawn": [],
    }
    assert out["results"] == []
    assert out["tally"] == {"citare": {"open": 1}}


def test_fixed_changed_and_withdrawn():
    old = changes.stamp(
        [entry("M-0001"), entry("M-0002", eyecite="open"), entry("M-0003")], [], "v1"
    )
    new = changes.stamp(
        [
            entry("M-0001", "fixed"),
            entry("M-0002", eyecite="reported-upstream"),
            entry("M-0003", withdrawn={"date": "x", "reason": "wrong"}),
            entry("M-0004"),
        ],
        old,
        "v2",
    )
    assert new[0]["opened"] == "v1"
    assert new[0]["history"] == [
        {"edition": "v2", "engine": "citare", "from": "open", "to": "fixed"}
    ]
    d = changes.diff_misses(old, new)
    assert d["opened"] == ["M-0004"]
    assert d["fixed"] == [{"id": "M-0001", "engine": "citare", "version": "0.8.0"}]
    assert d["status_changes"] == [
        {"id": "M-0002", "engine": "eyecite", "from": "open", "to": "reported-upstream"}
    ]
    assert d["withdrawn"] == [{"id": "M-0003", "reason": "wrong"}]
    third = changes.stamp(new, new, "v3")
    assert third[0]["history"] == new[0]["history"]


def test_a_published_entry_cant_disappear():
    with pytest.raises(SystemExit, match="M-0002"):
        changes.diff_misses([entry("M-0001"), entry("M-0002")], [entry("M-0001")])


def test_corrections():
    old = [{"id": "C-0001", "status": "active"}, {"id": "C-0002", "status": "proposed"}]
    new = [
        {"id": "C-0001", "status": "retired", "retired": {"version": "0.8.0"}},
        {"id": "C-0002", "status": "active"},
        {"id": "C-0003", "status": "proposed"},
    ]
    assert changes.diff_corrections(old, new) == {
        "added": ["C-0003"],
        "retired": [{"id": "C-0001", "version": "0.8.0"}],
        "status_changes": [{"id": "C-0002", "from": "proposed", "to": "active"}],
    }


def test_numbers_that_moved():
    assert changes.diff_numbers(results(), results(find=225, known=1)) == [
        {"what": "conformance, find, citare", "from": [220, 231], "to": [225, 231]},
        {"what": "known failures, citare", "from": 2, "to": 1},
    ]
