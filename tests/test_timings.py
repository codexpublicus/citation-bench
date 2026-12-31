"""The timing job's rounds and summary, with a stand-in adapter and a fake clock."""

import copy
import hashlib
import json
import sys

import pytest

import timings

ADAPTER = """
import json, sys
page = sys.argv[1]
for line in sys.stdin:
    r = json.loads(line)
    out = {"id": r["id"], "citations": [{"type": "full_case", "page": page}]}
    if r["id"] == "citation-bench/probe":
        out["engine"] = {"name": sys.argv[2], "version": "1", "commit": "abc"}
    print(json.dumps(out), flush=True)
"""


def configs(tmp_path):
    script = tmp_path / "adapter.py"
    script.write_text(ADAPTER)
    return {
        name: [sys.executable, str(script), page, engine]
        for name, page, engine in (
            ("citare", "1", "citare"),
            ("eyecite-ahocorasick", "2", "eyecite"),
            ("eyecite-hyperscan", "3", "eyecite"),
        )
    }


def vectors():
    return [
        {"id": f"o/{i}", "input": {"text": "x" * 2048, "format": "plain"}}
        for i in range(3)
    ]


class Clock:
    """Time that passes only while something sleeps, and a load that follows it."""

    def __init__(self, loads):
        self.now, self.loads = 0, list(loads)

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds

    def load(self):
        return self.loads.pop(0) if len(self.loads) > 1 else self.loads[0]


def wait(clock, limit=90):
    return timings.wait_for_load(8, limit, clock.load, clock.sleep, clock)


def test_a_quiet_machine_is_timed_at_once():
    assert wait(Clock([3.0])) == {"waited_s": 0, "load_1m": 3.0, "load_dropped": True}


def test_the_wait_ends_when_the_load_drops():
    got = wait(Clock([20.0, 12.0, 7.9]))
    assert got == {
        "waited_s": 2 * timings.POLL_S,
        "load_1m": 7.9,
        "load_dropped": True,
    }


def test_the_wait_is_bounded_and_says_the_load_never_dropped():
    got = wait(Clock([20.0]), limit=30)
    assert got == {"waited_s": 30, "load_1m": 20.0, "load_dropped": False}


def test_an_unknown_load_isnt_waited_for_or_called_low():
    got = wait(Clock([None]))
    assert got == {"waited_s": 0, "load_1m": None, "load_dropped": False}


def test_each_round_starts_with_the_next_engine():
    names = ["a", "b", "c"]
    assert [timings.order(names, n) for n in (1, 2, 3, 4)] == [
        ["a", "b", "c"],
        ["b", "c", "a"],
        ["c", "a", "b"],
        ["a", "b", "c"],
    ]


@pytest.fixture
def timed(tmp_path):
    return timings.time_rounds(configs(tmp_path), vectors(), 3, 1e9, 0)


def test_rounds_interleave_and_record_the_load(timed):
    engines, rounds = timed
    assert [next(r["config"] for r in x["runs"]) for x in rounds] == list(engines)
    assert all(len(x["runs"]) == 3 for x in rounds)
    one = rounds[0]["runs"][0]
    assert {"load_start", "load_end", "started", "ms_per_kb", "cold_start_s"} <= set(
        one
    )
    assert one["timed_inputs"] == 3 and one["citations"] == 3 and one["errors"] == 0
    assert engines["citare"] == {"name": "citare", "version": "1", "commit": "abc"}


def summary(timed, **kw):
    engines, rounds = timed
    return {
        "format": timings.FORMAT,
        "run_url": "https://github.com/codexpublicus/citation-bench/actions/runs/1",
        "corpus": {"name": "c", "opinions": 3},
        "host": {"cpu": "Example", "logical_cpus": 32},
        "method": {"rounds": 3, "load_threshold": 8, "wait_limit_s": 90},
        "engines": engines,
        "rounds": rounds,
        **kw,
    }


def stored(page):
    """A saved run with the answers the stand-in gives."""
    return {
        "inputs": [
            {
                "id": v["id"],
                "response": {
                    "id": v["id"],
                    "citations": [{"type": "full_case", "page": page}],
                },
            }
            for v in vectors()
        ]
    }


def test_answers_are_checked_against_the_stored_runs(timed):
    data = summary(timed)
    good = {"citare": stored("1"), "eyecite-ahocorasick": stored("2")}
    assert timings.problems(data, good) == []
    bad = timings.problems(data, {**good, "citare": stored("9")})
    assert len(bad) == 1 and "citare" in bad[0] and "stored" in bad[0]


def test_answers_that_change_between_rounds_are_a_problem(timed):
    data = copy.deepcopy(summary(timed))
    data["rounds"][1]["runs"][0]["answers_sha256"] = "0" * 64
    (bad,) = timings.problems(data)
    assert "between rounds" in bad


def test_a_missing_run_or_opinion_is_a_problem(timed):
    data = copy.deepcopy(summary(timed))
    data["rounds"][2]["runs"].pop()
    assert any("round 3" in p for p in timings.problems(data))
    data = copy.deepcopy(summary(timed))
    data["rounds"][0]["runs"][0]["timed_inputs"] = 2
    assert any("2 of 3" in p for p in timings.problems(data))


def fixed(timed, speeds, loads):
    """The same rounds with citare's speeds and every load replaced."""
    data = copy.deepcopy(summary(timed))
    for r, speed, load in zip(data["rounds"], speeds, loads, strict=True):
        r["load_dropped"] = load < 8
        for run in r["runs"]:
            run |= {"load_start": load, "load_end": load + 1}
            if run["config"] == "citare":
                run["ms_per_kb"] = speed
    return data


def test_a_row_is_the_median_with_the_lowest_and_highest_round(timed):
    data = fixed(timed, [0.9, 0.5, 0.6], [3.0, 12.0, 5.0])
    row = timings.rows(data)[0]
    assert row["engine"] == "citare" and "tokenizer" not in row
    assert row["ms_per_kb"] == 0.6 and row["spread"]["ms_per_kb"] == [0.5, 0.9]
    assert row["rounds_ms_per_kb"] == [0.9, 0.5, 0.6]
    assert row["load"] == [3.0, 13.0]
    method = timings.method(data)
    assert method["rounds"] == 3 and method["rounds_above_threshold"] == 1
    assert method["load"] == [3.0, 13.0]


def test_the_markdown_says_when_the_load_never_dropped(timed):
    text = timings.markdown(fixed(timed, [0.9, 0.5, 0.6], [3.0, 12.0, 5.0]))
    assert "1 of 3 rounds" in text and "0.60" in text and "0.50 to 0.90" in text


def test_only_a_committed_file_from_a_workflow_run_is_publishable(tmp_path):
    data = {"run_url": "https://github.com/codexpublicus/citation-bench/actions/runs/1"}
    path = tmp_path / "citare-v1.0.0.json"
    path.write_text(json.dumps(data))
    raw = path.read_bytes()
    assert timings.unpublishable(path, data, committed=lambda p: raw) is None
    assert "commit" in timings.unpublishable(path, data, committed=lambda p: None)
    assert "commit" in timings.unpublishable(path, data, committed=lambda p: b"{}")
    for url in (None, "https://example.com/actions/runs/1"):
        why = timings.unpublishable(path, {"run_url": url}, committed=lambda p: raw)
        assert "workflow run" in why


def test_the_committed_timings_hold_together():
    """Every timing file in the repo is a workflow run's, on a corpus this repo pins."""
    for path in sorted(timings.STORE.glob("*.json")):
        data = timings.load(path)
        assert timings.RUN_URL.fullmatch(data["run_url"]), path.name
        assert timings.problems(data) == [], path.name
        manifest = timings.ROOT / data["corpus"]["manifest"]
        if manifest.exists():
            digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
            assert digest == data["corpus"]["sha256"], path.name
