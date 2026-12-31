"""The hardware block recorded with each run."""

import json
import sys

import host
import run

CPUINFO = """\
processor	: 0
model name	: Example(R)  CPU @ 3.20GHz
physical id	: 0
core id	: 0

processor	: 1
model name	: Example(R)  CPU @ 3.20GHz
physical id	: 0
core id	: 1

processor	: 2
model name	: Example(R)  CPU @ 3.20GHz
physical id	: 0
core id	: 0

processor	: 3
model name	: Example(R)  CPU @ 3.20GHz
physical id	: 1
core id	: 0
"""


def test_reads_cpuinfo_and_meminfo():
    assert host.cpu_model(CPUINFO) == "Example(R) CPU @ 3.20GHz"
    assert host.physical_cores(CPUINFO) == 3
    assert (
        host.memory_bytes("MemTotal:       2097152 kB\nMemFree: 1 kB\n") == 2 * 1024**3
    )


def test_what_the_platform_does_not_say_is_null(monkeypatch, tmp_path):
    monkeypatch.setattr(host, "CPUINFO", tmp_path / "none")
    monkeypatch.setattr(host, "MEMINFO", tmp_path / "none")
    monkeypatch.setattr(host, "sysctl", lambda name: "")
    h = host.host()
    assert (h["cpu"], h["cores"], h["memory_gb"]) == (None, None, None)
    assert h["platform"]


ADAPTER = """
import json, sys
for line in sys.stdin:
    r = json.loads(line)
    print(json.dumps({"id": r["id"], "citations": []}), flush=True)
"""


def test_a_saved_run_has_the_hardware(tmp_path, monkeypatch):
    adapter = tmp_path / "adapter.py"
    adapter.write_text(ADAPTER)
    vectors = tmp_path / "v.jsonl"
    vectors.write_text(
        json.dumps({"id": "a", "input": {"text": "x", "format": "plain"}}) + "\n"
    )
    out = tmp_path / "run.json"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "run.py",
            "--adapter",
            f"{sys.executable} {adapter}",
            "--vectors",
            str(vectors),
            "--save",
            str(out),
        ],
    )
    assert run.main() == 0
    saved = json.loads(out.read_text())["meta"]["host"]
    assert {"cpu", "cores", "logical_cpus", "usable_cpus", "memory_gb"} <= saved.keys()
    assert saved["logical_cpus"] >= 1
