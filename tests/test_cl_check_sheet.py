"""The owner's check sheet: the committed draw, its coverage, and scoring."""

import re

import cl_check_sheet as sheet
import pytest

JUDGMENTS = sheet.load()


def test_the_draw_covers_every_stratum_and_repeats():
    picked = sheet.draw(JUDGMENTS)
    assert len(picked) == 30 == len({j["sample_id"] for j in picked})
    for bucket, n in sheet.BUDGETS.items():
        of = [j for j in JUDGMENTS if j["bucket"] == bucket]
        got = [j for j in picked if j["bucket"] == bucket]
        assert len(got) == n
        assert {sheet.group(j) for j in got} == {sheet.group(j) for j in of}
    assert picked == sheet.draw(JUDGMENTS)
    assert picked != sheet.draw(JUDGMENTS, seed=1)


def test_the_committed_sheet_is_the_recorded_draw():
    """Filling in verdicts and notes is the only edit the sheet takes."""
    text = sheet.SHEET.read_text(encoding="utf-8")
    seed = int(re.search(r"draw --seed (\d+)", text).group(1))
    blanked = re.sub(r"^(verdict|note):.*$", r"\1:", text, flags=re.MULTILINE)
    assert blanked == sheet.sheet(sheet.draw(JUDGMENTS, seed), seed)


def test_the_sheet_does_not_show_the_agents_answers():
    text = sheet.sheet(sheet.draw(JUDGMENTS), sheet.SEED)
    for j in sheet.draw(JUDGMENTS):
        assert not j["note"] or j["note"] not in text


def test_scoring_reads_verdicts_and_refuses_typos():
    text = sheet.sheet(sheet.draw(JUDGMENTS), sheet.SEED)
    done, blank = sheet.score(text, JUDGMENTS)
    assert (done, len(blank)) == ({}, 30)
    filled = text.replace("\nverdict:", "\nverdict: not_citation", 1)
    done, blank = sheet.score(filled, JUDGMENTS)
    assert next(iter(done.values()))[0] == "not_citation" and len(blank) == 29
    with pytest.raises(ValueError, match="isn't one of"):
        sheet.score(text.replace("\nverdict:", "\nverdict: corect", 1), JUDGMENTS)
