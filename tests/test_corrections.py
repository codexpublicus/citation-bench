"""The corrections file's checks, on made-up corrections: the committed file is empty."""

import copy

import pytest
from schemas import problems, validator

import corrections
import misses

OPINION = "x" * 100 + " Smith v. Jones, 44 8 U.S. 56 (1980). " + "y" * 100
AT = "44 8 U.S. 56"
START = OPINION.index(AT)
END = START + len(AT)


def cite(start, end, volume="448"):
    return {
        "type": "full_case",
        "span": [start, end],
        "groups": {"volume": volume, "reporter": "U.S.", "page": "56"},
        "reporter_normalized": "U.S.",
        "metadata": {},
    }


def correction(n=1, **kw):
    text = {
        "before": OPINION[START - 80 : START],
        "at": AT,
        "after": OPINION[END : END + 80],
    }
    return {
        "schema_version": "1.0.0",
        "id": f"C-{n:04d}",
        "source": {
            "corpus": "stare-pub",
            "source": "cl",
            "ref": "cl:1/abc",
            "sha256": "0" * 64,
        },
        "span": [START, END],
        "text": text,
        "text_sha256": corrections.text_hash(text),
        "op": "replace",
        "expected": [cite(START, END)],
        "engine_output": {
            "engine": "citare",
            "version": "0.7.6",
            "citations": [cite(START + 3, END, "8")],
        },
        "class": "permanent",
        "reason": "ocr-damage",
        "evidence": "448 U.S. 56 is Smith v. Jones.",
        "ruled": {"by": "owner", "date": "2026-12-29"},
        "status": "active",
        **kw,
    }


RETIRED = {
    "date": "2027-01-02",
    "version": "0.8.0",
    "commit": "abcdef1",
    "link": "https://example.org/1",
    "vector": "corrections/find/C-0001/0",
}


def vectors(*cs):
    made = [corrections.vector_for(c) for c in cs]
    return {v["id"]: v for v in made}


def test_the_committed_file_is_consistent():
    found = misses.load(corrections.FILE)
    assert problems(validator("correction"), found) == []
    assert corrections.check(found, misses.load_all_vectors(), set()) == []


def test_a_good_correction_passes():
    c = correction()
    assert problems(validator("correction"), [c]) == []
    assert corrections.check([c], vectors(c), set()) == []


def test_its_vector_matches_the_vector_schema():
    v = corrections.vector_for(correction())
    assert problems(validator("vector"), [v]) == []
    assert v["input"]["text"] == AT
    assert v["expected"]["citations"][0]["span"] == [0, len(AT)]


@pytest.mark.parametrize(
    "change",
    [
        {"ruled": None},
        {"class": "awaiting-rule"},
        {"class": "awaiting-rule", "issue": "https://x"},
        {"op": "remove"},
        {"op": "add", "expected": []},
        {"status": "retired"},
        {"retired": RETIRED},
        {"ruled": {"by": "agent", "date": "2026-12-29"}},
    ],
)
def test_the_schema_refuses(change):
    c = {k: v for k, v in correction(**change).items() if v is not None}
    assert problems(validator("correction"), [c])


def test_a_proposed_one_needs_no_ruling_or_vector():
    c = correction(status="proposed")
    del c["ruled"]
    assert problems(validator("correction"), [c]) == []
    assert corrections.check([c], {}, set()) == []


def test_active_and_retired_need_the_vector():
    c = correction()
    assert corrections.check([c], {}, set()) == [
        "C-0001: active with no vector corrections/find/C-0001/0"
    ]
    c = correction(status="retired", retired=RETIRED)
    assert corrections.check([c], {}, set()) == [
        "C-0001: retired with no vector corrections/find/C-0001/0"
    ]
    assert corrections.check([c], vectors(c), set()) == []


def test_the_vector_has_to_be_the_corrections():
    c = correction()
    vs = vectors(c)
    vs["corrections/find/C-0001/0"]["expected"] = {"citations": []}
    assert corrections.check([c], vs, set()) == [
        "C-0001: corrections/find/C-0001/0 differs from the correction"
    ]
    assert corrections.check([], vectors(c), set()) == [
        "corrections/find/C-0001/0: no active or retired correction"
    ]


def test_hash_span_and_status():
    c = correction(status="stale", text_sha256="1" * 64, span=[START, END + 1])
    assert corrections.check([c], {}, set()) == [
        "C-0001: text_sha256 isn't the text's",
        "C-0001: the span isn't as long as the text at it",
        "C-0001: stale; the text under it moved or changed",
    ]


def test_the_linked_miss_has_to_exist():
    c = correction(miss="M-0009")
    assert corrections.check([c], vectors(c), {"M-0001"}) == [
        "C-0001: no register entry M-0009"
    ]


def test_nothing_ruled_goes_away_or_changes():
    old = correction()
    assert corrections.check([], {}, set(), [old]) == [
        "C-0001: in the last edition, gone now"
    ]
    new = copy.deepcopy(old)
    new["expected"][0]["groups"]["volume"] = "449"
    assert corrections.check([new], vectors(new), set(), [old]) == [
        "C-0001: expected changed without a new ruling"
    ]
    new["ruled"] = {"by": "owner", "date": "2027-01-01"}
    assert corrections.check([new], vectors(new), set(), [old]) == []


def test_text_that_moved():
    c = correction()
    assert corrections.moved(c, OPINION) is None
    at = START + 5
    assert corrections.moved(c, "12345" + OPINION) == (
        f"the text moved to [{at}, {at + len(AT)}]"
    )
    assert "isn't in the opinion" in corrections.moved(c, "zz" + OPINION * 2)
    assert "isn't in the opinion" in corrections.moved(
        c, OPINION.replace("44 8", "448")
    )


def test_what_an_engines_answer_means():
    c = correction()
    elsewhere = cite(0, 5)
    assert corrections.verdict(c, [elsewhere, *c["engine_output"]["citations"]]) is None
    assert corrections.verdict(c, c["expected"]).startswith("redundant")
    assert corrections.verdict(c, [cite(START, END, "44")]).startswith("review")
