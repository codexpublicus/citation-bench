"""The register's checks, the replay against engines, and what an edition may print."""

import copy

import pytest
from schemas import problems, validator

import misses

INPUT = {"text": "See id.;", "format": "plain", "clean_steps": []}
EXPECTED = {"citations": [{"type": "id", "groups": {}, "metadata": {}}]}
NOTHING = {"citations": []}


def block(name="citare", status="open", **kw):
    return {
        "name": name,
        "version": "1",
        "returned": NOTHING,
        "correct": False,
        "status": status,
        **kw,
    }


def entry(n=1, engines=None, **kw):
    return {
        "schema_version": "1.0.0",
        "id": f"M-{n:04d}",
        "kind": "missed",
        "title": "An id. citation before a semicolon",
        "input": {"kind": "find", "input": INPUT, "options": {}},
        "expected": EXPECTED,
        "instances": [
            {
                "source": {"corpus": "courtlistener-10pct", "opinion": "1"},
                "text": "See id.; x",
                "court": None,
                "year": None,
            }
        ],
        "engines": engines or [block()],
        "found_by": "anchor-diff",
        "judged_by": {"who": "agent", "date": "2026-12-29"},
        "vectors": [f"misses/find/M-{n:04d}/0"],
        "links": {},
        "opened": None,
        "history": [],
        **kw,
    }


def vectors(*entries):
    return {
        e["vectors"][0]: {
            "id": e["vectors"][0],
            "kind": "find",
            "input": e["input"]["input"],
            "options": {},
            "expected": e["expected"],
        }
        for e in entries
    }


def baseline(*ids):
    return {"citare": set(ids), "eyecite": set()}


def test_a_good_register_passes():
    e = entry()
    assert problems(validator("miss"), [e]) == []
    assert misses.check([e], vectors(e), baseline(e["vectors"][0])) == []


def test_the_committed_register_passes():
    entries = misses.load()
    assert problems(validator("miss"), entries) == []
    assert (
        misses.check(entries, misses.load_all_vectors(), misses.load_baselines()) == []
    )


@pytest.mark.parametrize(
    "change",
    [
        {"instances": []},
        {"engines": [block(status="fixed")]},
        {"engines": [block("eyecite", "reported-upstream")]},
        {"engines": [block("eyecite", "fixed-upstream", issue="https://x")]},
        {"engines": [block(status="wont-fix")]},
        {"engines": [{"name": "citare", "version": "1", "status": "open"}]},
        {"kind": "wrong"},
        {"vectors": []},
        {"schema_version": "2.0.0"},
    ],
)
def test_the_schema_refuses(change):
    assert problems(validator("miss"), [entry(**change)])


def test_no_instance_needs_a_reason():
    e = entry(instances=[], no_instance="Only seen in a test so far.")
    assert problems(validator("miss"), [e]) == []


def test_an_entry_needs_its_vector():
    e = entry()
    assert misses.check([e], {}, baseline()) == [
        "M-0001: no vector misses/find/M-0001/0"
    ]


def test_a_misses_vector_needs_an_entry():
    a, b = entry(1), entry(2)
    assert misses.check([a], vectors(a, b), baseline()) == [
        "misses/find/M-0002/0: no register entry"
    ]


def test_the_first_vector_holds_the_input_and_the_answer():
    e = entry()
    vs = vectors(e)
    changed = copy.deepcopy(e)
    changed["expected"] = NOTHING
    changed["input"]["input"] = {**INPUT, "text": "Other"}
    assert misses.check([changed], vs, baseline()) == [
        "M-0001: input isn't the input of misses/find/M-0001/0",
        "M-0001: expected isn't the answer of misses/find/M-0001/0",
    ]


def test_fixed_while_in_the_baseline():
    e = entry(
        engines=[block(status="fixed", fixed_in="2", pr="https://x/1", correct=True)]
    )
    vid = e["vectors"][0]
    assert misses.check([e], vectors(e), baseline(vid)) == [
        f"M-0001: citare is fixed but {vid} is still in its baseline"
    ]
    assert misses.check([e], vectors(e), baseline()) == []


def test_every_baseline_line_needs_an_entry():
    e = entry()
    found = misses.check([e], vectors(e), baseline("statutes/find/x/0"))
    assert found == ["statutes/find/x/0: in citare's baseline, but no entry covers it"]
    base = {"citare": set(), "eyecite": {"cap-slugs/find/x/0"}}
    assert misses.check([e], vectors(e), base) == []


def test_ids_run_in_order():
    a, b = entry(1), entry(3)
    assert "M-0003: expected M-0002 on line 2" in misses.check(
        [a, b], vectors(a, b), baseline()
    )


def test_a_status_cant_contradict_the_answer():
    e = entry(engines=[block(correct=True), block("eyecite", "not-affected")])
    assert misses.check([e], vectors(e), baseline()) == [
        "M-0001: citare is open but answered right",
        "M-0001: eyecite is not-affected but answered wrong",
    ]


def test_an_exception_needs_a_correction():
    e = entry(engines=[block(status="exception")])
    assert misses.check([e], vectors(e), baseline()) == [
        "M-0001: citare is exception with no correction linked"
    ]


ENGINE = {"name": "citare", "version": "1"}


def test_replay_fails_on_a_changed_answer_from_the_same_version():
    e = entry()
    assert misses.replay([e], ENGINE, {"M-0001": NOTHING}) == ([], [])
    failures, _ = misses.replay([e], ENGINE, {"M-0001": EXPECTED})
    assert failures == ["M-0001: the answer isn't the recorded one"]


def test_replay_notes_a_fix_in_another_version():
    newer = {**ENGINE, "version": "2"}
    failures, notes = misses.replay([entry()], newer, {"M-0001": EXPECTED})
    assert failures == []
    assert notes == ["M-0001: right now, open in the register"]


def test_replay_writes_the_answer():
    e = entry()
    engine = {"name": "citare", "version": "2", "commit": "abc"}
    misses.replay([e], engine, {"M-0001": EXPECTED}, write=True)
    b = e["engines"][0]
    assert (b["version"], b["commit"], b["correct"]) == ("2", "abc", True)
    assert b["returned"] == EXPECTED


def test_replay_fails_on_an_error():
    failures, _ = misses.replay([entry()], ENGINE, {"M-0001": {"error": "boom"}})
    assert failures == ["M-0001: {'error': 'boom'}"]


REPORTED = {"issue": "https://example.org/1", "date": "2026-10-25"}


def gate(*engines, draft=True, **kw):
    return misses.publishable([entry(engines=list(engines), **kw)], draft)


def test_an_unreported_block_about_another_tool_is_left_out():
    kept, withheld, unchecked = gate(
        block(),
        block("eyecite", "open"),
        links={
            "upstream_draft": "https://x",
            "divergence": "https://y",
            "citare": ["https://z"],
        },
        prevalence=[
            {"count": 1, "held": "the owner's check"},
            {"count": 2},
        ],
    )
    assert [b["name"] for b in kept[0]["engines"]] == ["citare"]
    assert kept[0]["links"] == {"citare": ["https://z"]}
    assert kept[0]["prevalence"] == [{"count": 2}]
    assert withheld == [{"id": "M-0001", "engines": "eyecite", "whole": False}]
    assert unchecked == []


@pytest.mark.parametrize("own", ["divergence", "not-affected"])
def test_an_entry_about_another_tool_waits_for_the_issue(own):
    kept, withheld, _ = gate(block(status=own), block("eyecite", "open"))
    assert kept == []
    assert withheld[0]["whole"]
    kept, withheld, unchecked = gate(
        block(status=own), block("eyecite", "reported-upstream", **REPORTED)
    )
    assert len(kept) == 1
    assert withheld == []
    assert unchecked == ["M-0001"]


def test_a_dataset_is_another_projects_too():
    kept, _, _ = gate(
        {
            "name": "courtlistener-anchors",
            "version": "x",
            "observed": "y",
            "status": "open",
        }
    )
    assert kept == []


def test_only_a_draft_prints_what_the_owner_hasnt_checked():
    third = block("eyecite", "reported-upstream", **REPORTED)
    with pytest.raises(SystemExit, match="M-0001"):
        gate(block(), third, draft=False)
    owner = {"who": "owner", "date": "2026-12-30"}
    kept, _, _ = gate(block(), third, draft=False, judged_by=owner)
    assert len(kept) == 1


def test_not_affected_can_be_printed():
    kept, withheld, unchecked = gate(block(), block("eyecite", "not-affected"))
    assert len(kept[0]["engines"]) == 2
    assert withheld == unchecked == []
