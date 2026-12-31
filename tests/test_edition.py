"""The edition builder's tables, on small made-up runs."""

import json

import edition
import pytest

import timings


def cite(page="1", type_="full_case", **kw):
    groups = {"volume": "1", "reporter": "U.S.", "page": page}
    return {"type": type_, "span": [0, 8], "groups": groups, "metadata": {}, **kw}


def item(iid, *cites, kind="find", mismatches=None):
    return {
        "id": iid,
        "kind": kind,
        "input": {"text": "1 U.S. 1 and more", "format": "plain", "clean_steps": []},
        "response": {"citations": list(cites)},
        "seconds": 0.001,
        "mismatches": mismatches or [],
    }


def run(*items, engine=None, host=None, label="x-1.0"):
    meta = {
        "label": label,
        "engine": engine or {},
        "timed_inputs": len(items),
        "ms_per_kb": 1.0,
        "ms_per_input": 2.0,
        "ms_p50": 1.5,
        "ms_max": 9.0,
        "cold_start_s": 0.1,
        "errors": 0,
        "started": "2026-01-01T00:00:00+00:00",
        "host": host or {},
    }
    return {"meta": meta, "inputs": list(items)}


def test_conformance_counts_by_kind_and_lists_every_known_failure():
    runs = {
        "citare": run(
            item("a"), item("b", mismatches=["year"]), item("c", kind="resolve")
        ),
        "eyecite": run(item("a"), item("b"), item("c", kind="resolve")),
    }
    other = run(item("s/1", mismatches=["span"]), item("s/2"))
    out = edition.conformance("eyecite-1", runs, [other])
    assert out["kinds"] == {
        "find": {"vectors": 2, "passed": {"citare": 1, "eyecite": 2}},
        "resolve": {"vectors": 1, "passed": {"citare": 1, "eyecite": 1}},
    }
    assert out["known_failures"]["citare"]["vectors"] == [
        {"id": "b", "mismatches": ["year"]},
        {"id": "s/1", "mismatches": ["span"]},
    ]


def test_an_engine_without_cap_slugs_isnt_failed_for_leaving_them_out():
    slug = ["cap_slug"]
    without = run(item("a", cite(), mismatches=slug), item("b", cite()))
    assert edition.passed(without) is None
    mixed = run(
        item("a", cite(), mismatches=slug), item("b", cite(), mismatches=["year"])
    )
    assert edition.passed(mixed) == 1
    reports = run(item("a", cite(cap_slug="us"), mismatches=slug), item("b", cite()))
    assert edition.passed(reports) == 1


def test_agreement_names_the_engine_that_found_each_extra():
    law = cite("9", "full_law")
    out = edition.agreement(
        "c",
        "primary",
        ("eyecite", run(item("a", cite()))),
        ("citare", run(item("a", cite(), law))),
    )
    assert out["only"] == {"citare": 1, "eyecite": 0}
    assert out["by_type"]["full_law"] == {
        "both": 0,
        "only": {"citare": 1, "eyecite": 0},
        "different_fields": 0,
    }
    with pytest.raises(SystemExit, match="same inputs"):
        edition.agreement("c", "primary", ("a", run(item("a"))), ("b", run(item("z"))))


def timed(runner, name, **kw):
    record = {"runner": runner, "engine": name, "name": "corpus"}
    if kw.pop("draft_only", False):
        record["draft_only"] = True
    return record, run(item("a", cite()), **kw)


def test_speed_keeps_runners_apart_and_says_what_wasnt_recorded():
    hyper = {"name": "eyecite", "tokenizer": "HyperscanTokenizer"}
    host = {"cpu": "Example", "cores": 4, "load_1m": 3.0}
    out = edition.speed(
        [
            timed("homelab", "citare"),
            timed("homelab", "eyecite"),
            timed("here", "eyecite", engine=hyper, host=host, draft_only=True),
        ],
        draft=True,
    )
    home, here = out["runners"]
    assert [r.get("tokenizer") for r in home["rows"]] == [None, "AhocorasickTokenizer"]
    assert "before the bench recorded the CPU" in home["note"]
    assert here["draft_only"] and "shared machine" in here["note"]
    assert here["rows"][0]["tokenizer"] == "HyperscanTokenizer"
    assert here["rows"][0]["load_1m"] == 3.0 and "load_1m" not in here["host"]


def test_a_published_edition_takes_no_draft_timings():
    with pytest.raises(SystemExit, match="only a draft"):
        edition.speed([timed("here", "citare", draft_only=True)], draft=False)


CITARE = {"name": "citare", "version": "0.7.6", "commit": "aaa"}
EYECITE = {"name": "eyecite", "version": "2.7.8"}
BUILT = [CITARE, EYECITE]
RUN_URL = "https://github.com/codexpublicus/citation-bench/actions/runs/1"


def stored_runs():
    return {"citare": run(item("a", cite())), "eyecite": run(item("a", cite("2")))}


def rounds(n=3, **kw):
    """A timing file whose answers are stored_runs()."""
    runs = stored_runs()
    answers = {c: runs[c.split("-")[0]] for c in timings.CONFIGS}
    one = {
        "load_start": 4.0,
        "load_end": 5.0,
        "started": "2027-01-01T00:00:00+00:00",
        "timed_inputs": 1,
        "ms_per_kb": 1.0,
        "ms_per_input": 2.0,
        "ms_p50": 1.5,
        "ms_max": 9.0,
        "cold_start_s": 0.1,
        "citations": 1,
        "errors": 0,
    }
    corpus = edition.ROOT / "corpora" / f"{edition.STARE}.json"
    return {
        "format": timings.FORMAT,
        "citare_tag": "v0.7.6",
        "run_url": RUN_URL,
        "runner": "homelab",
        "host": {"cpu": "Example", "logical_cpus": 32, "python": "3.13"},
        "corpus": {
            "name": edition.STARE,
            "sha256": edition.sha256(corpus),
            "opinions": 1,
        },
        "method": {"rounds": n, "load_threshold": 8, "wait_limit_s": 90},
        "engines": {
            "citare": CITARE,
            "eyecite-ahocorasick": EYECITE | {"tokenizer": "AhocorasickTokenizer"},
            "eyecite-hyperscan": EYECITE | {"tokenizer": "HyperscanTokenizer"},
        },
        "rounds": [
            {
                "round": i + 1,
                "waited_s": 0,
                "load_1m": 4.0,
                "load_dropped": True,
                "runs": [
                    {
                        **one,
                        "config": c,
                        "answers_sha256": timings.stored_sha256(answers[c]),
                    }
                    for c in timings.CONFIGS
                ],
            }
            for i in range(n)
        ],
        **kw,
    }


ROUNDS_RECORD = {"runner": "homelab", "url": RUN_URL, "path": "timings/x.json"}


def block(data, **record):
    return edition.timing_block(ROUNDS_RECORD | record, data, BUILT, stored_runs())


def test_a_published_edition_takes_its_speeds_from_the_timing_rounds():
    out = edition.speed([], draft=False, rounds=block(rounds()))
    (home,) = out["runners"]
    assert home["draft_only"] is False and home["host"]["logical_cpus"] == 32
    assert [r.get("tokenizer") for r in home["rows"]] == [
        None,
        "AhocorasickTokenizer",
        "HyperscanTokenizer",
    ]
    assert home["method"]["run_url"] == RUN_URL
    assert home["method"]["file"].endswith("/timings/x.json")


def test_a_published_edition_needs_committed_timing_rounds():
    with pytest.raises(SystemExit, match="needs the timing rounds"):
        edition.speed([], draft=False)
    with pytest.raises(SystemExit, match="only a draft"):
        edition.speed([], draft=False, rounds=block(rounds(), draft_only=True))
    assert edition.speed([], draft=True, rounds=block(rounds(), draft_only=True))
    assert edition.speed([], draft=True) == {"runners": []}


def test_timings_of_another_build_corpus_or_answers_are_refused():
    data = rounds()
    data["engines"]["citare"] = CITARE | {"commit": "bbb"}
    with pytest.raises(SystemExit, match="the timings are of citare"):
        block(data)
    data = rounds()
    data["corpus"]["sha256"] = "0" * 64
    with pytest.raises(SystemExit, match="aren't on"):
        block(data)
    with pytest.raises(SystemExit, match="citare's answers aren't the stored run's"):
        changed = stored_runs() | {"citare": run(item("a", cite("3")))}
        edition.timing_block(ROUNDS_RECORD, rounds(), BUILT, changed)


def test_the_timing_record_names_the_run_and_the_file(tmp_path, monkeypatch):
    path = tmp_path / "timings" / "citare-v0.7.6.json"
    path.parent.mkdir()
    path.write_text(json.dumps(rounds()))
    out = tmp_path / "out"
    out.mkdir()
    monkeypatch.setattr(edition, "ROOT", tmp_path)
    monkeypatch.setattr(timings, "unpublishable", lambda p, d: None)
    got = edition.timing_record(path, "v0.7.6", out)
    assert got["sha256"] == edition.sha256(path) and got["url"] == RUN_URL
    assert got["path"] == "timings/citare-v0.7.6.json" and "draft_only" not in got
    monkeypatch.setattr(timings, "unpublishable", lambda p, d: "not committed")
    got = edition.timing_record(path, "v0.7.6", out)
    assert got["draft_only"] is True and "path" not in got
    with pytest.raises(SystemExit, match="not v0.7.7"):
        edition.timing_record(path, "v0.7.7", out)


def record(engine, commit=None, version="0.7.6"):
    said = {"name": engine, "version": version, "commit": commit}
    return {"engine": engine}, run(
        engine=said if commit else {}, label=f"{engine}-{version}"
    )


def test_engines_are_one_build_each():
    out = edition.engines([record("citare", "aaa"), record("eyecite", version="2.7.8")])
    assert [(e["name"], e["version"], e.get("commit")) for e in out] == [
        ("citare", "0.7.6", "aaa"),
        ("eyecite", "2.7.8", None),
    ]
    with pytest.raises(SystemExit, match="more than one build"):
        edition.engines(
            [record("citare", "aaa"), record("citare", "bbb"), record("eyecite")]
        )


def test_disagreements_are_the_divergence_set_by_entry():
    out = edition.disagreements(edition.ROOT / "vectors" / "divergences")
    assert out["provenance"] == "engine-output"
    assert sum(sum(e["vectors"].values()) for e in out["entries"]) == sum(
        out["vectors"].values()
    )
    assert all(e["title"] for e in out["entries"])


@pytest.mark.parametrize("name", ["2026.12.29", "v2026.1.2", "v1.0.0", "latest"])
def test_an_edition_has_a_calver_name(name, tmp_path):
    with pytest.raises(SystemExit, match="is named"):
        edition.assemble(name, tmp_path, True, None, tmp_path)


def test_the_committed_editions_hold_together():
    """Every edition in the repo matches the schemas, and its files name each other."""
    from schemas import problems, validator

    for d in sorted(p for p in edition.EDITIONS.iterdir() if p.is_dir()):
        manifest = edition.read_json(d / "manifest.json")
        results = edition.read_json(d / "results.json")
        entries = edition.misses.load(d / "misses.ndjson")
        assert manifest["edition"] == results["edition"] == d.name
        assert manifest["draft"] == results["draft"]
        assert problems(validator("results"), [results], lambda r: r["edition"]) == []
        assert problems(validator("miss"), entries) == []
        kept, withheld, _ = edition.misses.publishable(entries, manifest["draft"])
        assert (kept, withheld) == (entries, [])
