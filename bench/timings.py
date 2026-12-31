"""Time citare and eyecite side by side, over several rounds on one machine.

Usage:
  uv run bench/timings.py run --citare BIN --tag v0.7.6 --out FILE [--rounds N]
                              [--load L] [--wait S] [--run-url URL]
  uv run bench/timings.py check FILE [--stored CONFIG=RUN.json ...]
  uv run bench/timings.py show FILE

The benchmark runner is shared, and one eyecite run there can differ from the next by a
quarter, so a single run says little. `run` times three configurations on the stare.pub
sample: citare, and eyecite with each of its tokenizers. A round runs each of them once,
one at a time, and the next round starts with the next one, so none always runs at the
same point. Before each round it waits up to --wait seconds for the machine's one-minute
load average to fall below --load. If it doesn't fall, the round is timed anyway and
marked. The load is recorded at the start and end of every run.

FILE has every round's numbers, the machine, and a sha256 of each run's answers in place
of the answers, so it is small enough to commit (timings/). `check` fails if a
configuration's answers changed between rounds, if an opinion went unanswered, or if the
answers differ from a saved run given with --stored. `show` prints the medians.
bench/edition.py makes an edition's speed table from FILE.
"""

import argparse
import datetime
import hashlib
import json
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import baseline
from host import host, load_average
from run import errors, git_commit, load_vectors, run_adapter, run_once, timing

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "timings"
FORMAT = "citation-bench-timings/1"
RUN_URL = re.compile(
    r"https://github\.com/codexpublicus/citation-bench/actions/runs/\d+"
)
ROUNDS = 7
# Half the benchmark runner's 16 cores, so a core is likely free for the engine being timed.
LOAD = 8.0
# The one-minute average takes 71 s to decay from 26, the highest seen there, to 8.
WAIT_S = 90
POLL_S = 5
TIMEOUT_S = 120  # on one opinion; the slowest takes eyecite under 3 s
CITARE = "citare"
# The configurations with a stored run to compare with. Hyperscan's answers have none.
STORED = (CITARE, "eyecite-ahocorasick")
CONFIGS = (*STORED, "eyecite-hyperscan")
TIMES = {
    "ms_per_kb": "ms_per_kb",
    "ms_mean": "ms_per_input",
    "ms_median": "ms_p50",
    "ms_max": "ms_max",
    "cold_start_s": "cold_start_s",
}


def now():
    return datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("format") != FORMAT:
        raise SystemExit(f"{path}: not a timing file (bench/timings.py run)")
    return data


# run


def wait_for_load(
    threshold, limit, read=load_average, sleep=time.sleep, clock=time.monotonic
):
    """Wait until the load is below threshold, for at most limit seconds."""
    start = clock()
    while True:
        load_1m, waited = read(), round(clock() - start)
        dropped = load_1m is not None and load_1m < threshold
        if dropped or load_1m is None or waited >= limit:
            return {"waited_s": waited, "load_1m": load_1m, "load_dropped": dropped}
        sleep(min(POLL_S, limit - waited))


def order(names, number):
    """The configurations in the order round `number` (from 1) runs them."""
    first = (number - 1) % len(names)
    return [*names[first:], *names[:first]]


def answers_sha256(pairs):
    """One hash over (input id, response) pairs, the same however they were stored."""
    text = json.dumps([list(p) for p in pairs], sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode()).hexdigest()


def stored_sha256(run):
    return answers_sha256((i["id"], i["response"]) for i in run["inputs"])


def time_once(name, cmd, vectors):
    started, before = now(), load_average()
    run = run_adapter(cmd, vectors, timeout=TIMEOUT_S)
    after = load_average()
    answers = [(v["id"], run.responses.get(v["id"])) for v in vectors]
    return {
        "config": name,
        "started": started,
        "load_start": before,
        "load_end": after,
        **timing(vectors, run),
        "citations": sum(len((r or {}).get("citations") or []) for _, r in answers),
        "errors": errors(run),
        "adapter_starts": len(run.exit_codes),
        "answers_sha256": answers_sha256(answers),
    }


def time_rounds(configs, vectors, rounds, threshold, limit):
    """({config: what its adapter says it is}, one record per round).

    Each adapter is started once before the first round, so that uv installing its
    packages isn't timed as a cold start.
    """
    engines = {}
    for name, cmd in configs.items():
        engines[name] = run_once(cmd, [])[-1]
        if not engines[name]:
            raise SystemExit(f"{name}'s adapter didn't answer the probe")
    out = []
    for number in range(1, rounds + 1):
        waited = wait_for_load(threshold, limit)
        runs = []
        for name in order(list(configs), number):
            runs.append(time_once(name, configs[name], vectors))
            r = runs[-1]
            print(
                f"round {number}/{rounds} {name}: {r['ms_per_kb']} ms/KB in "
                f"{r['elapsed_s']:.1f} s, load {r['load_start']} to {r['load_end']}",
                file=sys.stderr,
                flush=True,
            )
        out.append({"round": number, **waited, "runs": runs})
    return engines, out


def run(args):
    path = baseline.tier_path(baseline.STARE)
    vectors = load_vectors(path)
    manifest = ROOT / "corpora" / f"{path.name}.json"
    configs = {
        CITARE: [str(args.citare.resolve())],
        "eyecite-ahocorasick": baseline.eyecite_command("ahocorasick"),
        "eyecite-hyperscan": baseline.eyecite_command("hyperscan"),
    }
    machine = host()
    del machine["load_1m"]  # recorded for each run instead
    engines, rounds = time_rounds(configs, vectors, args.rounds, args.load, args.wait)
    data = {
        "format": FORMAT,
        "citare_tag": args.tag,
        "run_url": args.run_url or None,
        "bench_commit": git_commit(ROOT),
        "runner": baseline.RUNNER if args.run_url else "local machine",
        "host": machine,
        "corpus": {
            "name": path.name,
            "manifest": f"corpora/{manifest.name}",
            "sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
            "opinions": len(vectors),
        },
        "method": {
            "rounds": args.rounds,
            "load_threshold": args.load,
            "wait_limit_s": args.wait,
        },
        "engines": engines,
        "rounds": rounds,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"saved {args.rounds} rounds to {args.out}", file=sys.stderr)
    return 0


# check


def runs_of(data, config):
    return [r for x in data["rounds"] for r in x["runs"] if r["config"] == config]


def problems(data, stored=None):
    """Why the timings can't be used, one line each. stored is {config: saved run}."""
    bad = []
    if len(data["rounds"]) != data["method"]["rounds"]:
        bad.append(f"{len(data['rounds'])} of {data['method']['rounds']} rounds")
    for x in data["rounds"]:
        ran = sorted(r["config"] for r in x["runs"])
        if ran != sorted(CONFIGS):
            bad.append(f"round {x['round']} ran {', '.join(ran)}")
        for r in x["runs"]:
            if r["timed_inputs"] != data["corpus"]["opinions"]:
                bad.append(
                    f"round {x['round']}: {r['config']} answered {r['timed_inputs']} "
                    f"of {data['corpus']['opinions']} opinions"
                )
    for config in CONFIGS:
        hashes = {r["answers_sha256"] for r in runs_of(data, config)}
        if len(hashes) > 1:
            bad.append(f"{config}'s answers changed between rounds")
        elif config in (stored or {}) and hashes != {stored_sha256(stored[config])}:
            bad.append(f"{config}'s answers aren't the stored run's")
    return bad


def committed_bytes(path):
    """The file as the current commit has it, or None."""
    try:
        name = Path(path).resolve().relative_to(ROOT)
    except ValueError:
        return None
    done = subprocess.run(
        ["git", "-C", str(ROOT), "show", f"HEAD:{name.as_posix()}"],
        capture_output=True,
        check=False,
    )
    return done.stdout if done.returncode == 0 else None


def unpublishable(path, data, committed=committed_bytes):
    """Why only a draft edition can take these timings, or None."""
    if not RUN_URL.fullmatch(data.get("run_url") or ""):
        return f"{path} doesn't name the workflow run that made it"
    if committed(path) != Path(path).read_bytes():
        return f"{path} isn't in the current commit as it is on disk"
    return None


# show


def loads_of(runs):
    seen = [r[k] for r in runs for k in ("load_start", "load_end")]
    seen = [x for x in seen if x is not None]
    return [min(seen), max(seen)] if seen else None


def rows(data):
    """One row per configuration: the median of its rounds, and the lowest and highest."""
    out = []
    for config in CONFIGS:
        runs, engine = runs_of(data, config), data["engines"][config]
        values = {k: [r[field] for r in runs] for k, field in TIMES.items()}
        row = {
            "engine": engine["name"],
            "corpus": data["corpus"]["name"],
            "inputs": runs[0]["timed_inputs"],
            **{k: round(statistics.median(v), 4) for k, v in values.items()},
            "spread": {k: [min(v), max(v)] for k, v in values.items()},
            "rounds_ms_per_kb": values["ms_per_kb"],
            "citations": runs[0]["citations"],
            "errors": runs[0]["errors"],
            "started": runs[0]["started"],
        }
        if engine.get("tokenizer"):
            row["tokenizer"] = engine["tokenizer"]
        if span := loads_of(runs):
            row["load"] = span
        out.append(row)
    return out


def method(data):
    out = {
        **data["method"],
        "rounds_above_threshold": sum(not r["load_dropped"] for r in data["rounds"]),
    }
    if span := loads_of([r for x in data["rounds"] for r in x["runs"]]):
        out["load"] = span
    return out


def markdown(data):
    """The medians and every round, for the job summary."""
    m, h = method(data), data["host"]
    span = "{:.1f} to {:.1f}".format(*m["load"]) if m.get("load") else "not recorded"
    lines = [
        f"### Timing on {data['corpus']['name']}",
        "",
        (
            f"{h.get('cpu')}, {h.get('logical_cpus')} logical CPUs, shared with other work. "
            f"The load at the start and end of the runs was {span}. It didn't fall below "
            f"{m['load_threshold']:g} within {m['wait_limit_s']:g} s before "
            f"{m['rounds_above_threshold']} of {m['rounds']} rounds, which count all the same."
        ),
        "",
        "| Configuration | ms/KB, median | lowest to highest | ms/opinion | cold start, s |",
        "|---|---:|---:|---:|---:|",
    ]
    for config, row in zip(CONFIGS, rows(data), strict=True):
        low, high = row["spread"]["ms_per_kb"]
        lines.append(
            f"| {config} | {row['ms_per_kb']:.2f} | {low:.2f} to {high:.2f} "
            f"| {row['ms_mean']:.1f} | {row['cold_start_s']:.2f} |"
        )
    lines += [
        "",
        "| Round | Waited, s | Load dropped | Configuration | ms/KB | Load, start to end |",
        "|---:|---:|---|---|---:|---|",
    ]
    for x in data["rounds"]:
        for r in x["runs"]:
            lines.append(
                f"| {x['round']} | {x['waited_s']} | {'yes' if x['load_dropped'] else 'no'} "
                f"| {r['config']} | {r['ms_per_kb']:.2f} "
                f"| {r['load_start']} to {r['load_end']} |"
            )
    return "\n".join(lines) + "\n"


def check(args):
    stored = {}
    for pair in args.stored:
        config, _, path = pair.partition("=")
        if config not in STORED:
            raise SystemExit(f"--stored {pair}: one of {', '.join(STORED)}=RUN.json")
        stored[config] = json.loads(Path(path).read_text(encoding="utf-8"))
    bad = problems(load(args.file), stored)
    for line in bad:
        print(line, file=sys.stderr)
    if not bad:
        against = (
            f", and match the stored runs of {', '.join(stored)}" if stored else ""
        )
        print(f"answers are the same in every round{against}")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run")
    r.add_argument("--citare", required=True, type=Path, help="its adapter, built")
    r.add_argument("--tag", required=True, help="the citare release it was built from")
    r.add_argument("--rounds", type=int, default=ROUNDS)
    r.add_argument("--load", type=float, default=LOAD)
    r.add_argument("--wait", type=float, default=WAIT_S, help="seconds, per round")
    r.add_argument("--run-url", help="the workflow run, when one is timing")
    r.add_argument("--out", required=True, type=Path)
    c = sub.add_parser("check")
    c.add_argument("file", type=Path)
    c.add_argument("--stored", nargs="*", default=[], metavar="CONFIG=RUN.json")
    s = sub.add_parser("show")
    s.add_argument("file", type=Path)
    args = ap.parse_args()
    if args.command == "run":
        return run(args)
    if args.command == "check":
        return check(args)
    print(markdown(load(args.file)), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
