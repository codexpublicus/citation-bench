"""Assemble an edition: editions/<version>/ from saved runs, the register and the corrections.

Usage:
  uv run bench/edition.py gather --tag v0.7.6 --citare BIN [--timing FILE]
                                 [--speed RUN.json ...] --out DIR
  uv run --with jsonschema bench/edition.py build v2026.12.29 --runs DIR [--draft]
                                                  [--previous editions/vYYYY.MM.DD]

An edition is a CalVer snapshot holding manifest.json (what was run and how to run it
again), results.json (schema/results.schema.json), misses.ndjson, corrections.ndjson and
changes.json. docs/plans/publishing.md has the design, editions/README.md the steps.

gather collects the saved runs an edition is made of into DIR, with DIR/runs.json saying
where each came from:

- citare's runs over the conformance vectors and both corpora: the assets
  `mise run report:citare` left on citare's GitHub release for the tag
- eyecite's runs over the same: the stored runs in baselines/eyecite/
- both engines over the other vector sets, run now. BIN is the citare adapter built from
  the tag, and has to report the commit the release's runs do.
- the timings (--timing), a file bench/timings.py made on the benchmark runner, committed
  in timings/. The speed table comes from it alone: the runs above were each timed once, on
  a busy machine, and only their answers are used.
- any --speed runs, saved by bench/run.py on this machine. They're marked draft_only, and
  only a draft edition takes them. So is a --timing file that isn't committed, or doesn't
  name the workflow run that made it.

build scores the runs and writes the edition. It drops what the register can't publish yet
(bench/misses.py, publishable) and says what it dropped.
"""

import argparse
import gzip
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

import baseline
import changes
import fetch_stare
import statutes
import timings
from diff import diff_runs, load
from run import git_commit

import corrections
import misses

ROOT = Path(__file__).resolve().parent.parent
EDITIONS = ROOT / "editions"
VERSION = re.compile(r"v\d{4}\.\d{2}\.\d{2}(\.\d+)?")
SCHEMA_VERSION = "1.0.0"
CONFORMANCE = f"eyecite-{baseline.eyecite_version()}"
STARE = fetch_stare.corpus_name(fetch_stare.VERSION)
SAMPLE = "courtlistener-10pct"
SETS = ("statutes", "curated", "cap-slugs", "divergences")
DIVERGENCES = "https://github.com/codexpublicus/citare/blob/main/docs/divergences.md"
# The runner class baselines/eyecite/ and citare's release benchmarks are timed on.
RUNNER = "homelab"

ROLES = {
    "citare": "the engine this project maintains",
    "eyecite": "the reference engine, by Free Law Project",
}
URLS = {
    "citare": "https://github.com/codexpublicus/citare",
    "eyecite": "https://github.com/freelawproject/eyecite",
}
REPO = "https://github.com/codexpublicus/citation-bench"
SELECTION = {
    "statutes": (
        "The inputs were drawn from statute citations citare finds, starting with the forms "
        "neither engine knew before citare added them. A citation citare never finds can't be "
        "in the set, so citare's recall here is higher than it would be on statutes drawn "
        "from opinions at random, and eyecite's is lower."
    ),
    "curated": (
        "Written while two rulings and a set of parallel-citation fixes went into citare, on "
        "inputs where it and eyecite answered differently. eyecite isn't failed for leaving out "
        "the Caselaw Access Project's series name, which it doesn't report."
    ),
    "cap-slugs": (
        "Ohio, Massachusetts and Court of Claims citations whose abbreviation fits more than "
        "one series of the Caselaw Access Project. They score which series the engine names, "
        "a field eyecite doesn't report."
    ),
}
ABSENT = [
    {
        "what": "Precision, recall or F1 for case citations in opinions",
        "why": "No corpus of opinions here has answers a person has checked.",
    },
    {
        "what": "Accuracy of short-form resolution in opinions",
        "why": "The same: resolution is scored on test vectors only.",
    },
    {
        "what": "Judged samples of what each engine finds alone",
        "why": "None has been drawn from the primary corpus and checked by the project's owner.",
    },
]
CAVEATS = [
    (
        "Everything here is United States law: federal and state opinions, and the "
        "statutes, rules and reporters they cite. The numbers say nothing about citations "
        "to any other country's law."
    ),
    (
        "The stare.pub sample is 500 cases from the Caselaw Access Project and 500 records "
        "from CourtListener, not in proportion to either collection or to the law as a "
        "whole."
    ),
    (
        "The corpora keep line breaks inside opinions. Neither engine reads a citation "
        "split across one, so both find fewer citations here than in text with the breaks "
        "removed."
    ),
    "Spans into HTML input index each engine's own cleaned text, and aren't compared.",
    "Each engine runs as one process that answers one opinion at a time.",
]
REPRODUCE = [
    "mise run corpus:fetch",
    "CITARE_PATH=../citare CITARE_LABEL=citare-{tag} mise run report:citare --size 10",
    "mise run bench:timing --tag {tag} --citare-path ../citare",
    "mise run edition:build {edition} --tag {tag} --citare-path ../citare",
]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_json(path, data):
    text = json.dumps(data, indent=1, ensure_ascii=False)
    Path(path).write_text(text + "\n", encoding="utf-8")


# gather


def run_set(adapter, name, label, out):
    """One engine over one vector set, saved. bench/run.py exits 1 when a vector fails."""
    cmd = [sys.executable, str(ROOT / "bench" / "run.py"), "--adapter", adapter]
    cmd += ["--vectors", str(ROOT / "vectors" / name), "--label", label]
    done = subprocess.run(
        [*cmd, "--save", str(out)], check=False, capture_output=True, text=True
    )
    if done.returncode not in (0, 1) or not out.exists():
        raise SystemExit(f"{label} over {name} failed:\n{done.stderr}")


def timing_record(path, tag, out):
    data = timings.load(path)
    if data["citare_tag"] != tag:
        raise SystemExit(f"{path} timed citare {data['citare_tag']}, not {tag}")
    (out / "timings.json").write_bytes(path.read_bytes())
    record = {
        "role": "timing",
        "name": data["corpus"]["name"],
        "file": "timings.json",
        "source": "timing rounds",
        "runner": data["runner"],
        "sha256": sha256(path),
    }
    if data["run_url"]:
        record["url"] = data["run_url"]
    if why := timings.unpublishable(path, data):
        print(f"these timings are for a draft only: {why}", file=sys.stderr)
        record["draft_only"] = True
    else:
        record["path"] = path.resolve().relative_to(ROOT).as_posix()
    return record


def gather(args):
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    runs = []
    release = f"{URLS['citare']}/releases/download/{args.tag}"
    assets = {
        ("conformance", CONFORMANCE): ("citare-vectors.json.gz", "vectors"),
        ("corpus", STARE): (f"citare-{STARE}.json.gz", baseline.STARE),
        ("corpus", SAMPLE): ("citare-corpus-10pct.json.gz", "corpus-10pct"),
    }
    stored = read_json(baseline.MANIFEST)
    for (role, name), (asset, tier) in assets.items():
        path = out / asset
        if not path.exists():
            subprocess.run(
                ["gh", "release", "download", args.tag, "-R", "codexpublicus/citare"]
                + ["-p", asset, "-D", str(out)],
                check=True,
            )
        plain = out / asset.removesuffix(".gz")
        plain.write_bytes(gzip.decompress(path.read_bytes()))
        common = {"role": role, "name": name, "runner": RUNNER}
        runs.append(
            {
                **common,
                "engine": "citare",
                "file": plain.name,
                "source": "citare release asset",
                "url": f"{release}/{asset}",
                "sha256": sha256(path),
            }
        )
        file = f"eyecite-{name}.json"
        if baseline.restore(tier, out / file):
            raise SystemExit(f"the stored eyecite run for {tier} is stale")
        runs.append(
            {
                **common,
                "engine": "eyecite",
                "file": file,
                "source": "stored run, baselines/eyecite/" + stored[tier]["run"],
                "sha256": stored[tier]["sha256"],
                "key": stored[tier]["key"],
            }
        )
    adapters = {
        "citare": (str(args.citare), f"citare-{args.tag}"),
        "eyecite": (
            f"uv run -q --script {ROOT}/adapters/eyecite/adapter.py",
            CONFORMANCE,
        ),
    }
    for name in SETS:
        for engine, (adapter, label) in adapters.items():
            file = out / f"{engine}-{name}.json"
            run_set(adapter, name, label, file)
            runs.append(
                {
                    "role": "set",
                    "name": name,
                    "engine": engine,
                    "file": file.name,
                    "source": "run for this edition; only the answers are used",
                    "sha256": sha256(file),
                }
            )
    for path in args.speed:
        meta = load(path)["meta"]
        engine = (meta.get("engine") or {}).get("name") or meta["label"].split("-")[0]
        file = f"speed-{path.name}"
        (out / file).write_bytes(path.read_bytes())
        runs.append(
            {
                "role": "speed",
                "name": Path(meta["vectors"]).name,
                "engine": engine,
                "file": file,
                "runner": "draft machine",
                "draft_only": True,
                "source": "run for this draft",
                "sha256": sha256(path),
            }
        )
    if args.timing:
        runs.append(timing_record(args.timing, args.tag, out))
    write_json(out / "runs.json", {"tag": args.tag, "runs": runs})
    print(f"{len(runs)} runs in {out}")
    return 0


# results


def failures(run):
    """{vector id: mismatch labels} for the vectors a run failed."""
    return {i["id"]: i["mismatches"] for i in run["inputs"] if i.get("mismatches")}


def conformance(name, runs, others):
    """Per request kind, how many of the vectors each engine passes, and citare's failures.

    others are citare's runs over the edition's other sets: the list of known failures
    covers those too.
    """
    kinds = {}
    for engine, run in runs.items():
        for i in run["inputs"]:
            row = kinds.setdefault(i["kind"], {"vectors": 0, "passed": {}})
            row["passed"].setdefault(engine, 0)
            row["passed"][engine] += not i["mismatches"]
    first = next(iter(runs.values()))
    for i in first["inputs"]:
        kinds[i["kind"]]["vectors"] += 1
    failed = {}
    for run in [runs[misses.OWN], *others]:
        failed.update(failures(run))
    return {
        "set": name,
        "provenance": "engine-tests",
        "kinds": kinds,
        "known_failures": {
            misses.OWN: {
                "vectors": [{"id": i, "mismatches": failed[i]} for i in sorted(failed)]
            }
        },
    }


def scores(tally):
    def prf(right):
        p, r, f = statutes.prf(right, tally["reported"], tally["expected"])
        return {"precision": p, "recall": r, "f1": f}

    return {
        "expected": tally["expected"],
        "reported": tally["reported"],
        "found": prf(tally["found"]),
        "fields": prf(tally["fields_right"]),
    }


def provenance_of(vectors):
    counts = {}
    for _, _, status in vectors.values():
        counts[status] = counts.get(status, 0) + 1
    return counts


def statute_table(runs, vectors):
    out = {}
    for engine, run in runs.items():
        answers = {i["id"]: i.get("response") or {} for i in run["inputs"]}
        kinds = statutes.score(vectors, answers)["kinds"]
        out[engine] = {
            "all": scores(statutes.total(kinds)),
            "by_kind": {k: scores(kinds[k]) for k in statutes.LAW_KINDS if k in kinds},
        }
    return {
        "set": "statutes",
        "vectors": len(vectors),
        "provenance": provenance_of(vectors),
        "selection": SELECTION["statutes"],
        "engines": out,
    }


def reports_slugs(run):
    return any(
        "cap_slug" in c
        for i in run["inputs"]
        for c in (i.get("response") or {}).get("citations") or []
    )


def passed(run):
    """Vectors a run passes, or None if it lacks the only field the set scores it on.

    An engine that doesn't report cap_slug isn't failed for leaving it out.
    """
    wrong = [set(i["mismatches"]) for i in run["inputs"]]
    if reports_slugs(run):
        return sum(not w for w in wrong)
    if set().union(*wrong) == {"cap_slug"}:
        return None
    return sum(not w - {"cap_slug"} for w in wrong)


def set_table(name, runs, provenance):
    first = next(iter(runs.values()))
    return {
        "set": name,
        "vectors": len(first["inputs"]),
        "provenance": provenance,
        "selection": SELECTION[name],
        "passed": {engine: passed(run) for engine, run in runs.items()},
    }


def disagreements(directory):
    """The divergence set, by the entry in citare's docs/divergences.md each vector tests."""
    source = read_json(directory / "SOURCE.json")
    entries, kinds = {}, {}
    for v in misses.load_vectors(directory):
        anchor, kind = v["source"]["test"].split("/")[0], v["kind"]
        counts = entries.setdefault(anchor, {})
        counts[kind] = counts.get(kind, 0) + 1
        kinds[kind] = kinds.get(kind, 0) + 1
    return {
        "set": "divergences",
        "provenance": source["provenance"]["status"],
        "vectors": kinds,
        "entries": [
            {
                "title": source["entries"][a],
                "url": f"{DIVERGENCES}#{a}",
                "vectors": counts,
            }
            for a, counts in entries.items()
        ],
    }


def agreement(name, role, base, cand):
    """base and cand are (engine, run)."""
    (a, x), (b, y) = base, cand
    _, t = diff_runs(x, y, html_spans=False)
    if t["only_in_base"] or t["only_in_candidate"]:
        raise SystemExit(f"{name}: the two runs don't cover the same inputs")
    by_type = {
        kind: {
            "both": n["both"],
            "only": {b: n["candidate"] - n["both"], a: n["base"] - n["both"]},
            "different_fields": n["changed"],
        }
        for kind, n in t["by_type"].items()
    }
    return {
        "corpus": name,
        "role": role,
        "opinions": t["inputs"],
        "agreement": t["agreement"],
        "both": t["found_by_both"],
        "either": t["found_by_either"],
        "only": {b: t["gained"], a: t["lost"]},
        "different_fields": t["citations_changed"],
        "citations": {b: t["citations_candidate"], a: t["citations_base"]},
        "errors": {b: len(t["errors_candidate"]), a: len(t["errors_base"])},
        "by_type": by_type,
        "by_field": t["field_changes"],
    }


def speed_row(engine, corpus, run):
    m = run["meta"]
    row = {
        "engine": engine,
        "corpus": corpus,
        "inputs": m["timed_inputs"],
        "ms_per_kb": m["ms_per_kb"],
        "ms_mean": m["ms_per_input"],
        "ms_median": m["ms_p50"],
        "ms_max": m["ms_max"],
        "cold_start_s": m["cold_start_s"],
        "citations": sum(
            len((i.get("response") or {}).get("citations") or []) for i in run["inputs"]
        ),
        "errors": m["errors"],
        "started": m["started"],
    }
    if engine == "eyecite":
        # Runs saved before the adapter could choose are AhocorasickTokenizer's.
        named = (m.get("engine") or {}).get("tokenizer")
        row["tokenizer"] = named or "AhocorasickTokenizer"
    if (load_1m := (m.get("host") or {}).get("load_1m")) is not None:
        row["load_1m"] = load_1m
    return row


def host_of(runs):
    keep = ("cpu", "cores", "logical_cpus", "memory_gb", "platform", "machine")
    host = {}
    for r in runs:
        host.update(
            {k: v for k, v in (r["meta"].get("host") or {}).items() if k in keep}
        )
    return host


def timing_block(record, data, engines, stored):
    """The timing rounds as a block of the speed table, refused if they aren't of this
    edition's engines, corpus and answers. stored is {engine: its run on the corpus}."""
    corpus = ROOT / "corpora" / f"{STARE}.json"
    if (data["corpus"]["name"], data["corpus"]["sha256"]) != (STARE, sha256(corpus)):
        raise SystemExit(f"the timings aren't on {STARE} as this commit pins it")
    builds = {e["name"]: (e["version"], e.get("commit")) for e in engines}
    for config, said in data["engines"].items():
        build = (said["version"], said.get("commit"))
        if build != builds[said["name"]]:
            raise SystemExit(
                f"the timings are of {config} {build}, not {builds[said['name']]}"
            )
    answers = {config: stored[config.split("-")[0]] for config in timings.STORED}
    if bad := timings.problems(data, answers):
        raise SystemExit("the timings can't be used:\n" + "\n".join(bad))
    block = {
        "runner": record["runner"],
        "draft_only": record.get("draft_only", False),
        "host": host_of([{"meta": data}]),
        "method": timings.method(data),
        "rows": timings.rows(data),
    }
    if record.get("url"):
        block["method"]["run_url"] = record["url"]
    if record.get("path"):
        block["method"]["file"] = f"{REPO}/blob/{git_commit(ROOT)}/{record['path']}"
    return block


def speed(timed, draft, rounds=None):
    """timed: (run record, saved run) pairs, one block per runner. rounds: the block
    timing_block made, which an edition that isn't a draft has to have."""
    blocks = [rounds] if rounds else []
    if not draft:
        if any(r.get("draft_only") for r, _ in timed) or any(
            b["draft_only"] for b in blocks
        ):
            raise SystemExit(
                "only a draft edition can have timings from another machine, or from a "
                "file that isn't committed"
            )
        if not blocks:
            raise SystemExit(
                "an edition needs the timing rounds: gather with --timing timings/FILE"
            )
    for runner in dict.fromkeys(r["runner"] for r, _ in timed):
        here = [(r, run) for r, run in timed if r["runner"] == runner]
        host = host_of([run for _, run in here])
        block = {
            "runner": runner,
            "draft_only": any(r.get("draft_only", False) for r, _ in here),
            "host": host,
            "rows": [speed_row(r["engine"], r["name"], run) for r, run in here],
        }
        notes = []
        if "cpu" not in host:
            notes.append(
                "These runs were saved before the bench recorded the CPU, cores and memory."
            )
        if block["draft_only"]:
            notes.append(
                "Timed for this draft on a shared machine that was running other work. "
                "These rows come out before the edition is published."
            )
        if notes:
            block["note"] = " ".join(notes)
        blocks.append(block)
    return {"runners": blocks}


def pick(loaded, role, name):
    """{engine: saved run} for one role and set or corpus, citare first."""
    found = {
        r["engine"]: run for r, run in loaded if (r["role"], r["name"]) == (role, name)
    }
    return {e: found[e] for e in ROLES if e in found}


def engines(loaded):
    """Each engine's version and commit, refusing runs from more than one."""
    seen = {}
    for r, run in loaded:
        said = run["meta"].get("engine") or {}
        version = said.get("version")
        if r["engine"] == "eyecite":
            version = version or run["meta"]["label"].split("-")[1]
        seen.setdefault(r["engine"], set()).add((version, said.get("commit")))
    out = []
    for name, role in ROLES.items():
        versions = seen[name]
        if len(versions) != 1:
            raise SystemExit(f"{name}'s runs are from more than one build: {versions}")
        version, commit = versions.pop()
        block = {"name": name, "version": version, "url": URLS[name]}
        if commit:
            block["commit"] = commit
        out.append({**block, "role": role})
    return out


def results(edition, draft, loaded, timing=None):
    """timing is the (run record, timing file) pair, if there is one."""
    sets = {name: pick(loaded, "set", name) for name in SETS}
    vectors = {
        name: statute_like(name) for name in ("statutes", "curated", "cap-slugs")
    }
    primary, sample = pick(loaded, "corpus", STARE), pick(loaded, "corpus", SAMPLE)
    corpora = [(STARE, "primary", primary), (SAMPLE, "secondary", sample)]
    built = engines(loaded)
    rounds = timing_block(*timing, built, primary) if timing else None
    return {
        "schema_version": SCHEMA_VERSION,
        "edition": edition,
        "draft": draft,
        "engines": built,
        "conformance": conformance(
            CONFORMANCE,
            pick(loaded, "conformance", CONFORMANCE),
            [runs[misses.OWN] for runs in sets.values()],
        ),
        "accuracy": {
            "statutes": statute_table(sets["statutes"], vectors["statutes"]),
            "sets": [
                set_table(n, sets[n], provenance_of(vectors[n]))
                for n in ("curated", "cap-slugs")
            ],
        },
        "disagreements": disagreements(ROOT / "vectors" / "divergences"),
        "agreement": {
            "engines": list(ROLES),
            "corpora": [
                agreement(n, role, ("eyecite", r["eyecite"]), ("citare", r["citare"]))
                for n, role, r in corpora
            ],
        },
        "speed": speed(
            [(r, run) for r, run in loaded if r["role"] == "speed"], draft, rounds
        ),
        "absent": ABSENT,
        "caveats": CAVEATS,
    }


def statute_like(name):
    """{id: (vector, set, provenance)} for a set, its resolve vectors included."""
    d = ROOT / "vectors" / name
    source = read_json(d / "SOURCE.json")
    return {
        v["id"]: (v, name, statutes.provenance(v, source))
        for v in misses.load_vectors(d)
        if "expected" in v
    }


# build


TERMS = {
    "license": "CC-BY-NC-ND-4.0",
    "url": "https://creativecommons.org/licenses/by-nc-nd/4.0/",
    "covers": "The results, the misses register, the judgments and the corrections.",
    "note": "Quoted opinion text and eyecite's test vectors keep their own terms, "
    "named in citation-bench's README and NOTICE.",
}


def manifest(edition, draft, tag, records, res, previous):
    corpora = {
        STARE: ROOT / "corpora" / f"{STARE}.json",
        SAMPLE: ROOT / "corpora" / f"{SAMPLE}.json",
    }
    runs = [{k: v for k, v in r.items() if k != "file"} for r in records]
    return {
        "edition": edition,
        "draft": draft,
        "previous": previous,
        "terms": TERMS,
        "citation_bench": {
            "commit": git_commit(ROOT),
            "note": "The commit the edition was built from.",
        },
        "engines": res["engines"],
        "environment": {
            "PYTHONHASHSEED": "0",
            "processes": "Each adapter is one process answering one opinion at a time.",
        },
        "corpora": {
            name: {"manifest": f"corpora/{p.name}", "sha256": sha256(p)}
            for name, p in corpora.items()
        },
        "schemas": {name: SCHEMA_VERSION for name in ("miss", "correction", "results")},
        "runs": runs,
        "runners": [
            {k: b[k] for k in ("runner", "draft_only", "host")}
            for b in res["speed"]["runners"]
        ],
        "reproduce": [c.format(tag=tag, edition=edition) for c in REPRODUCE],
    }


def load_edition(directory):
    d = Path(directory)
    if read_json(d / "manifest.json")["draft"]:
        raise SystemExit(f"{d} is a draft; an edition is compared with a published one")
    return {
        "edition": read_json(d / "manifest.json")["edition"],
        "misses": misses.load(d / "misses.ndjson"),
        "corrections": misses.load(d / "corrections.ndjson"),
        "results": read_json(d / "results.json"),
    }


def assemble(edition, runs_dir, draft, previous, out):
    from schemas import problems, validator

    if not VERSION.fullmatch(edition):
        raise SystemExit(f"{edition}: an edition is named vYYYY.MM.DD or vYYYY.MM.DD.N")
    index = read_json(runs_dir / "runs.json")
    loaded = [
        (r, load(runs_dir / r["file"])) for r in index["runs"] if r["role"] != "timing"
    ]
    timing = [
        (r, timings.load(runs_dir / r["file"]))
        for r in index["runs"]
        if r["role"] == "timing"
    ]
    res = results(edition, draft, loaded, *timing)
    before = load_edition(previous) if previous else None

    register = misses.load()
    citare = next(e for e in res["engines"] if e["name"] == misses.OWN)
    untested = [
        e["id"]
        for e in register
        for b in e["engines"]
        if b["name"] == misses.OWN and b.get("commit") != citare.get("commit")
    ]
    if untested:
        raise SystemExit(
            "the register's citare answers aren't this release's; run bench:misses "
            f"citare --write on it first: {', '.join(untested)}"
        )
    kept, withheld, unchecked = misses.publishable(register, draft)
    kept = changes.stamp(kept, before["misses"] if before else [], edition)
    fixes = misses.load(corrections.FILE)
    changed = changes.changes(edition, before, kept, fixes, res)

    bad = problems(validator("results"), [res], lambda r: r["edition"])
    bad += problems(validator("miss"), kept) + problems(validator("correction"), fixes)
    if bad:
        raise SystemExit("\n".join(bad))

    out = out / edition
    out.mkdir(parents=True, exist_ok=True)
    prev = before["edition"] if before else None
    write_json(
        out / "manifest.json",
        manifest(edition, draft, index["tag"], index["runs"], res, prev),
    )
    write_json(out / "results.json", res)
    misses.dump(kept, out / "misses.ndjson")
    misses.dump(fixes, out / "corrections.ndjson")
    write_json(out / "changes.json", changed)
    whole = [w["id"] for w in withheld if w["whole"]]
    print(f"{out}: {len(kept)} register entries, {len(fixes)} corrections")
    print(
        f"left out until reported upstream: {len(whole)} entries ({', '.join(whole)})"
    )
    part = [f"{w['id']} ({w['engines']})" for w in withheld if not w["whole"]]
    print(
        f"printed without the blocks nobody has reported: {', '.join(part) or 'none'}"
    )
    print(
        f"naming another tool, not checked by the owner: {', '.join(unchecked) or 'none'}"
    )
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    g = sub.add_parser("gather")
    g.add_argument("--tag", required=True, help="the citare release")
    g.add_argument("--citare", required=True, type=Path, help="its adapter, built")
    g.add_argument("--timing", type=Path, help="a file bench/timings.py made")
    g.add_argument("--speed", nargs="*", type=Path, default=[])
    g.add_argument("--out", required=True, type=Path)
    b = sub.add_parser("build")
    b.add_argument("version")
    b.add_argument("--runs", required=True, type=Path)
    b.add_argument("--draft", action="store_true")
    b.add_argument("--previous", type=Path)
    b.add_argument("--out", type=Path, default=EDITIONS)
    args = ap.parse_args()
    if args.command == "gather":
        return gather(args)
    return assemble(args.version, args.runs, args.draft, args.previous, args.out)


if __name__ == "__main__":
    sys.exit(main())
