# citation-bench

An engine-neutral benchmark for legal citation extraction.

citation-bench asks any engine the same questions and scores how closely its answers match
the expected citations: type, volume, reporter, page, pin cite, parties, court and year.
The reference engine is [eyecite](https://github.com/freelawproject/eyecite).
[citare](https://github.com/codexpublicus/citare) is the first engine scored against it.
Engines join through a small stdin/stdout [adapter protocol](docs/protocol.md), so a closed
or commercial tool can be benchmarked without sharing any code.

## Tiers

1. **Conformance vectors** (`vectors/`): known inputs with expected outputs. The first set
   is exported from eyecite's own test suite, pinned to an eyecite release
   (`vectors/eyecite-<version>/`). An engine's score is the share of vectors it reproduces
   exactly, reported per request kind:
   - `find`: extract citations and their fields (`find.jsonl`)
   - `resolve`: group citations by the resource they refer to (`resolve.jsonl`)
   - `annotate`: wrap each citation in markers (`annotate.jsonl`)

   A second set, `vectors/divergences/`, holds inputs where citare deliberately differs
   from eyecite, with citare's output as the expected answer and the evidence for it
   written up in citare's [`docs/divergences.md`](https://github.com/codexpublicus/citare/blob/main/docs/divergences.md).
   It is scored on its own (`bench:divergences`), so eyecite's score on its own vectors
   stays 100%, and `baselines/eyecite.known-differences` lists the divergence vectors
   eyecite is expected to miss.

   A third set, `vectors/statutes/`, holds statute and court-rule citations by
   jurisdiction and form, taken from real opinions with hand-checked answers
   ([README](vectors/statutes/README.md)). It is scored on its own too (`bench:statutes`),
   with the same two baselines. `bench/statutes.py` breaks it down by kind of law (federal
   statute, state statute, regulation, guideline, court rule, constitution), with precision, recall
   and F1 per engine (`mise run report:statutes`). `vectors/statutes-proposed/` holds
   unreviewed vectors for the forms the set lacks, scored apart and never as a reference
   ([README](vectors/statutes-proposed/README.md)).

   Every set records where its expected answers came from (`provenance` in
   `SOURCE.json`; [protocol](docs/protocol.md#vector-provenance)). Only human-checked
   vectors are a reference. eyecite's output isn't ground truth, and agreement between
   engines is reported as agreement, apart from the scores.

2. **Corpus comparison**: run engines over real opinions and report where they agree, how
   fast they run, and which citations and fields differ. No hand-made answers needed. The
   primary corpus is a sample of the case text [stare.pub](https://stare.pub) serves:
   500 Caselaw Access Project cases and 500 of the CourtListener records stare.pub
   republishes, drawn from index build `v2026.10.22` and pinned case by case by sha256 in
   `corpora/stare-pub-v2026.10.22.json`. The secondary corpus is **eyecite's comparison
   sample**, the CourtListener sample eyecite benchmarks itself on (779 opinions, or 7,632
   with `--size 10`), pinned by sha256 in `corpora/courtlistener-<size>pct.json` and
   prepared exactly as eyecite's `benchmark/benchmark.py` prepares it, so those numbers
   line up with eyecite's own published ones.

## Layout

| Path | Contents |
|---|---|
| `docs/protocol.md` | The adapter protocol, and how citations are represented |
| `data/law-codes.json` | Every law code the vectors name: its identifier (`reporter_normalized`), jurisdiction, Bluebook form and reporters-db key as aliases (docs/protocol.md, "Statute and court-rule citations") |
| `schema/` | JSON Schemas for vectors, requests, responses and citations |
| `vectors/` | Conformance vectors, one directory per source and version |
| `vectors/curated/` | Hand-curated vectors from real opinions, each checked against the opinion and the cited cases' records; no engine's output is the reference ([README](vectors/curated/README.md)) |
| `vectors/divergences/` | Inputs where citare deliberately differs from eyecite ([README](vectors/divergences/README.md)) |
| `vectors/statutes/` | Statute and court-rule citations by jurisdiction and form, from real opinions ([README](vectors/statutes/README.md)) |
| `vectors/statutes-proposed/` | Unreviewed statute, rule, constitution and regulation vectors for the forms `vectors/statutes` lacks ([README](vectors/statutes-proposed/README.md)) |
| `vectors/misses/` | The register's minimal inputs that no other set has ([README](vectors/misses/README.md)) |
| `misses/` | The misses register: patterns an engine gets wrong, each with an input that shows it ([README](misses/README.md)) |
| `corrections/` | Citations that need a ruling no pattern can give ([README](corrections/README.md)) |
| `timings/` | citare and eyecite timed side by side on the benchmark runner, for the editions' speed tables ([README](timings/README.md)) |
| `editions/` | Dated snapshots of the results, the register and the corrections ([README](editions/README.md)) |
| `site/` | The stylesheet, fonts and icons `bench/render.py` builds the editions' pages with |
| `baselines/` | Known failures per engine: `citare.known-failures`, and `eyecite.known-differences` for the divergence and statute sets |
| `tools/export_eyecite.py` | Regenerates `vectors/eyecite-*` from an eyecite release's tests (`tools/_capture_<kind>.py`) |
| `corpora/` | Corpus manifests: the stare.pub sample's cases with the sha256 of each, and eyecite's comparison sample's files with URL, sha256, row count and provenance |
| `tools/fetch_stare.py` | Draws and pins the stare.pub sample (`build`), and downloads it into `.cache/`, verifies it and converts it to find requests |
| `tools/fetch_corpus.py` | Downloads eyecite's comparison sample into `.cache/corpora/`, verifies it, and converts it to find requests |
| `adapters/eyecite/` | Reference adapter for eyecite |
| `adapters/citare/` | Adapter for citare (Rust) |
| `bench/run.py` | Sends vectors to an adapter, scores the replies, prints a report; `--save` keeps the run |
| `bench/diff.py` | Compares two saved runs: citations gained, lost and changed per input |
| `bench/baseline.py` | Stores eyecite's runs in `baselines/eyecite/` by key, and restores them |
| `bench/report.py` | An engine's report: vector scores, statute metrics, corpus speed, diffs against eyecite and an earlier version |
| `bench/statutes.py` | Statute and court-rule metrics from saved runs: precision, recall and F1 per kind of law, field accuracy, agreement between engines |
| `bench/misses.py`, `bench/corrections.py` | Check the register and the corrections, and run their inputs through an engine |
| `bench/timings.py` | Times both engines over several interleaved rounds, and takes the medians |
| `bench/edition.py`, `bench/changes.py` | Assemble an edition, and the diff against the one before |
| `bench/render.py` | Renders the editions as static pages |
| `bench/charts.py` | The report page: the measures in `results.json`, the engines' colors, and the bar charts |
| `bench/markup.py` | The HTML helpers those two share |
| `bench/verify_statutes.py` | Checks the statute vectors' parts against official sources and lists what needs a person ([`verification/statutes/`](verification/statutes/README.md)) |
| `baselines/` | citare's known failures, and the stored eyecite runs |
| `tests/` | Unit tests for the scorer, the diff and the corpus conversion (`mise run check`) |

## Usage

```bash
mise install
mise run bench:eyecite        # eyecite against its own vectors (should be 100%)
EYECITE_TOKENIZER=hyperscan mise run bench:eyecite  # eyecite's other tokenizer
mise run bench:citare         # citare against the same vectors
mise run export:eyecite 2.7.8 # regenerate the vectors from an eyecite tag
mise run bench:divergences eyecite  # the divergence set; fails only outside its baseline
mise run bench:divergences citare
mise run bench:statutes eyecite     # the statute set, the same way
mise run bench:statutes citare
mise run report:statutes            # per-kind statute metrics for both engines, in reports/statutes/
mise run check                # lint and unit tests
mise run bench:curated eyecite      # the hand-curated set, the same way as the divergence set
mise run bench:curated citare
mise run bench:misses eyecite       # every misses-register entry, against its recorded answer
mise run site:build --drafts        # the editions as static pages, in _site/
```

`mise run verify:statutes` checks the statute vectors against official sources, two of
which need a key: `COURTLISTENER_API_TOKEN` and `NY_OPENLEG_API_KEY`. Neither is in the
repository; set them in the untracked `.mise/config.local.toml` with
`mise set --file .mise/config.local.toml --prompt COURTLISTENER_API_TOKEN NY_OPENLEG_API_KEY`,
or export them ([`verification/statutes/`](verification/statutes/README.md), "Keyed
sources"). Nothing else needs a key.

Compare two runs, of different engines or of two versions of one engine, on the same
inputs:

```bash
mise run bench:eyecite -- --save results/eyecite.json
mise run bench:citare -- --save results/citare.json
mise run diff results/eyecite.json results/citare.json                 # Markdown to stdout
mise run diff results/eyecite.json results/citare.json --out results/diff  # report.md + output.csv
```

The diff matches citations by type, volume, reporter and page (by span for id., supra and
references), lists the ones each run found alone, and the fields that changed on the ones
both found: spans, pin cite, parties, court, year, normalized reporter and so on. Inputs
without expected answers are run and saved but not scored, so the same works on a corpus.

### Which citare gets benchmarked

`adapters/citare/Cargo.toml` names citare by its git URL on `main`, and the committed
`adapters/citare/Cargo.lock` pins the exact commit. That commit is what `bench:citare`
builds by default, and the adapter reports it in every run's `engine` field. To move it,
run `cargo update --manifest-path adapters/citare/Cargo.toml -p citare-core -p
citare-data-build`, check that `mise run bench:citare` still passes against
`baselines/citare.known-failures`, and commit the lock in its own PR. I don't put a `rev`
in `Cargo.toml`; the lock already pins the commit, and a second copy of it would only
drift.

`CITARE_PATH=../citare` builds a local checkout instead. `build:citare` patches every
citare crate with the checkout in a copy of the adapter under `target/`, so the
committed lock never changes, and it fails if cargo leaves any of those patches unused,
if the build compiled anything other than the checkout's `citare-core`, or if the
adapter reports a different version or commit. citare's own CI uses this path: it checks
out citation-bench at the commit in citare's `.github/citation-bench-ref` and runs
`bench:citare` with `CITARE_PATH` set to the citare commit under test, so the lock here
never decides what citare's CI scores.

### Corpus

```bash
mise run corpus:fetch               # download, verify and convert the stare.pub sample
mise run corpus:run eyecite         # results/stare-pub-v2026.10.22/eyecite.json
mise run corpus:run citare          # results/stare-pub-v2026.10.22/citare.json (CITARE_PATH=../citare for a checkout)
mise run corpus:diff                # reports/stare-pub-v2026.10.22/report.md and output.csv
```

`--corpus eyecite-sample` runs the same three tasks on eyecite's comparison sample
instead (`--size 10` for the larger file), into `results/corpus-1pct/` and
`reports/corpus-1pct/`. Reports on that sample name it as eyecite's comparison sample,
so its numbers are read beside eyecite's own published ones and not as the primary
score.

Neither corpus is committed: `corpus:fetch` downloads it into `.cache/` and refuses
anything whose sha256 doesn't match its manifest.

The stare.pub sample comes from stare.pub's static files, with no server-side work: the
build's manifest and volume indexes on `idx.stare.pub`, the CAP volume zips on
`data.stare.pub/cap/` (each case read out of its zip with HTTP range requests) and the
CourtListener records on `data.stare.pub/cl/c/<cluster>/<hash>.json.gz`.
`tools/fetch_stare.py build` drew it: 600 volumes at random (seed 40) from build
`v2026.10.22`'s own manifest, then 500 CAP cases and 500 CourtListener records at random
from the cases those volumes' indexes list (a record only where no CAP case starts on the
page, since stare.pub lists that as the same decision from another source). Each case
goes in as one plain-text `find` request with no clean steps: its
`casebody.opinions[].text` joined with blank lines, the text the vectors' stare.pub
offsets index. A request's `source` gives the case's stare.pub address: the case page
(`https://stare.pub/c/<slug>/<volume>/<page>/`) and the zip and member for a CAP case,
the record's path for a CourtListener one.

eyecite's comparison sample goes in the way eyecite's benchmark sends it: the first
non-empty column of `xml_harvard`, `html_lawbox`, `html_columbia`, `html_anon_2020` and
`html` with any `<?xml ?>` declaration removed, or else `plain_text`, all of it as `html`
with the `html` and `inline_whitespace` clean steps.

`corpus:run eyecite --tokenizer hyperscan` runs eyecite's other tokenizer
(`HyperscanTokenizer`, with the version of the hyperscan package `bench/baseline.py` pins)
and saves the run as `eyecite-hyperscan.json`. Every saved run's `host` block has the CPU
model, core counts, memory and load average of the machine it ran on (`bench/host.py`).

The report gives each engine's time per opinion and per KB of input, the median, the
slowest opinion and a cold start (process start to the reply to a one-citation probe,
reported apart from the per-opinion times). Then the agreement rate (citations found by
both over citations found by either, on opinions neither engine answered with an error),
the reporters and fields that differ most with an example of each, every opinion an
engine answered with an error, and a capped table of changes; `output.csv` lists them
all. Spans of `html` input index each engine's own cleaned text, so the report shows a
citation by finding its volume, reporter and page in the tag-stripped opinion. If an
adapter crashes, or takes longer than `--timeout` on one opinion, the bench records that
opinion and restarts the adapter for the rest.

### Stored eyecite runs

eyecite's answers to a fixed set of inputs only change when eyecite or the harness
changes, so its runs over the vectors (tier `vectors`), the stare.pub sample
(`stare-pub`) and both files of eyecite's comparison sample (`corpus-1pct`,
`corpus-10pct`) are committed in `baselines/eyecite/` and reused while their key holds.
`corpus:run eyecite` still runs eyecite live. A tier's key is a sha256 over
the eyecite version the adapter pins, the CI runner class the runs are timed on
(`RUNNER` in `bench/baseline.py`), and the bytes of the files that decide the run: the
eyecite adapter, `bench/run.py`, and either the vector set, or the stare.pub sample's
manifest (`corpora/stare-pub-<version>.json`) and `tools/fetch_stare.py`, or the
comparison sample's manifest and `tools/fetch_corpus.py`. Pinning a new stare.pub
sample makes the `stare-pub` tier stale. `MANIFEST.json` lists each key's files and hashes beside
the run's headline numbers, so a refresh reads as a diff of that file in review; the
runs themselves are gzipped responses and timings, without the input text. eyecite
2.7.8's output depends on Python's string hash seed: it picks between two tokens over
the same span in set order, and `86 T.C. at 561` is a short cite under one seed and a
full cite under another. The adapter always runs under `PYTHONHASHSEED=0`, restarting
itself under it when started with any other seed, and a rerun of a tier gives the same
responses.

```bash
mise run baseline:check                        # fails if a stored run's key has changed
mise run baseline:eyecite                      # reruns eyecite on each stale tier and stores it
uv run bench/baseline.py restore corpus-1pct results/eyecite.json   # exit 3 on a key miss
```

CI's **Stored eyecite runs** job checks the keys on every PR and push on a GitHub-hosted
runner, and fails while a tier is stale. The **eyecite baselines** workflow
(`.github/workflows/eyecite-baseline.yml`) does the same as `baseline:eyecite` on a
self-hosted `homelab` runner (`runs-on: homelab-public`), the runner class citare's CI
times itself on, and uploads the result as the `eyecite-baseline` artifact to commit
(`gh run download RUN_ID -n eyecite-baseline -D DIR` wants an empty or new `DIR`). It
runs on a push to main, and on a branch when a maintainer dispatches it (`gh workflow
run eyecite-baseline.yml --ref BRANCH`); it never runs a fork's code. Dispatched with
`-f timing=true`, it times both engines for an edition instead
([`timings/README.md`](timings/README.md)). A weekly workflow opens an issue when PyPI has an
eyecite newer than the adapter's pin.

### Engine reports

`mise run report:citare --size 1` writes citare's report to `reports/citare/`: vector
scores per request kind, the known-failures ratchet, the statute metrics from
`report:statutes`, and citare's speed, agreement and diffs on two corpora, each against
eyecite (from its stored run, or a live one on a key miss) and against an earlier citare.
The stare.pub sample is the primary score. eyecite's comparison sample (`--size` picks
the file) follows in a table of its own, labelled as the secondary score, with its own
`comparison` block in `summary.json` and its own `vs-eyecite-sample.csv`.
The speed table has a row per configuration on the stare.pub sample: citare, eyecite with
`AhocorasickTokenizer` (its default, and the stored run), and eyecite with
`HyperscanTokenizer`, which `report:citare` runs live. Each row names the machine it ran on.
`--previous DIR` takes the earlier run's `vectors.json`, `stare-pub-<version>.json` and
`corpus-<size>pct.json`, using whichever are there; an earlier citare saved before the
stare.pub sample is compared on the comparison sample only, and the report says so.
citare's CI posts it on every PR and attaches it to every release.

Any other engine:

```bash
uv run bench/run.py --adapter "./my-adapter" --vectors vectors/eyecite-2.7.8 --show 5
```

### Editions

An edition is a dated snapshot in `editions/`: the results, the misses register, the
corrections and what changed since the one before. [`editions/README.md`](editions/README.md)
has the steps, and [`docs/plans/publishing.md`](docs/plans/publishing.md) the design.

## License

The code, schemas and protocol are licensed under the [PolyForm Shield License 1.0.0](LICENSE.md).
The vectors in `vectors/eyecite-*` keep their BSD 2-Clause license (see [NOTICE](NOTICE)).

The published editions (`editions/`), the misses register (`misses/`), the corrections
(`corrections/`) and the judgments (`data/cl-anchor-diff/`) are licensed under
[CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/). The opinion text they
quote keeps its own terms, below.

## Data provenance

The vectors in `vectors/eyecite-*` come from eyecite's test suite, © Free Law Project,
under the BSD 2-Clause License. See [NOTICE](NOTICE).

The opinion text the corpus and the vectors use comes from [stare.pub](https://stare.pub),
which names its sources and their terms in each file: the Caselaw Access Project case
files on `data.stare.pub/cap/` are [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/),
the terms CAP published them under, and each CourtListener record on
`data.stare.pub/cl/` carries the [Public Domain Mark 1.0](https://creativecommons.org/publicdomain/mark/1.0/)
that CourtListener puts on its bulk data, in `license`, and credits CourtListener (Free
Law Project) and the export it came from, in `attribution`. stare.pub's index build
manifest lists both under `based_on`. The text is downloaded at run time and not stored
in this repository beyond the vectors' excerpts; `corpora/stare-pub-*.json` records each
case's address and checksum.

eyecite's comparison sample comes from Free Law Project's CourtListener bulk data at
storage.courtlistener.com, the files eyecite's own benchmark downloads. They are
downloaded at run time and not stored in this repository; `corpora/courtlistener-*.json`
records where each came from and its checksum. A vector whose excerpt doesn't appear
verbatim in the text stare.pub serves still cites the CourtListener opinion it came from;
each set's README says which and why.
