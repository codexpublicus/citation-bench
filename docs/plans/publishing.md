# Publishing plan: results, misses and corrections

The plan for publishing the bench's results. Nothing here is built yet. The owner ruled on it
on 2026-12-29; section 8 has the rulings. It covers three things to publish from
citation-bench: the results (how accurate and how fast each engine is), a running report of
what the engines miss, and a corrections file for the cases no rule can fix. The decisions
are numbered P1 to P16 at the end; the text refers to them where they bite.

Facts below were read on 2026-11-30 from citation-bench `main` at `57121e1`, citare `v0.7.6`,
[citation-bench#57](https://github.com/codexpublicus/citation-bench/pull/57) and the rulings
log.

## What already exists

Most of the results report is already produced on every citare release, and already public.
citare's `bench-release.yml` runs `mise run report:citare` on the homelab runner for each
tag and attaches `bench-report.md`, `bench-summary.json` and the saved runs to the GitHub
release. For v0.7.6 that is: 267 of 278 conformance vectors; 90.9% agreement with eyecite
2.7.8 on the stare.pub sample (1,406 citations only citare finds, 608 only eyecite finds,
1,236 found by both with different fields); 0.52 ms/KB against eyecite's 6.74; statute F1 of
91.2% against 9.8% on 93 reference vectors. What is missing is a home for those numbers, a
history across releases, the caveats printed beside them, and anything for a reader who
doesn't open release assets.

The misses report has one worked example and several half-registers:

- [citation-bench#57](https://github.com/codexpublicus/citation-bench/pull/57) (open
  on that date, merged 2026-12-29) compares citare with CourtListener's `html_with_citations` anchors on 7,574
  opinions, with 301 sampled finds judged by an AI agent. It produced
  [citare#150](https://github.com/codexpublicus/citare/issues/150) to
  [citare#154](https://github.com/codexpublicus/citare/issues/154) and named four patterns
  CourtListener's anchors lack (reporters written with spaces, a volume inside the italic
  case name, `68 id. 553`, a star page inside a citation).
- citare's `docs/divergences.md` lists 17 places where citare differs from eyecite on
  purpose, each with evidence, tests and bench vectors (ruling D22). 16 of the 17 have an
  upstream issue drafted in `docs/eyecite-issue-drafts/` and marked "Not filed". Two issues
  are filed: [eyecite#299](https://github.com/freelawproject/eyecite/issues/299) and
  [eyecite#364](https://github.com/freelawproject/eyecite/issues/364).
- `baselines/citare.known-failures` has 29 vectors citare fails;
  `baselines/eyecite.known-differences` has the divergence, curated and statute vectors
  eyecite fails.
- `vectors/curated/` (5 find, 3 resolve), `vectors/cap-slugs/` (12) and `vectors/statutes/`
  (93; 48 verified, 45 hand-checked) are the only human-checked answers the bench has.

What the bench cannot do today matters for what I'd claim. There is no precision, recall or
F1 for case citations on real opinions, because no corpus has expected answers; the corpus
tier reports agreement between engines. Resolution is scored only on vectors (26 from
eyecite's tests, 3 curated, 43 divergence vectors). The adapters cover two engines, citare
and eyecite. CourtListener's anchors are a data source, not an engine: they are whatever
eyecite version annotated each opinion, filtered by what CourtListener resolved.

## 1. The results report

### Engines

citare at the release tag, and eyecite at the version the adapter pins (2.7.8), which is the
reference engine. The eyecite adapter runs `AhocorasickTokenizer`; eyecite also ships a
Hyperscan tokenizer it documents as faster, and the page has to say which one was timed
(P3). Any other engine joins through the adapter protocol and is named once it is public
(the ruling recorded on [citation-bench#21](https://github.com/codexpublicus/citation-bench/issues/21)).
CourtListener's anchors appear only in the misses report, as a comparison with a dataset.

### Tables

I'd publish six tables per edition, each headed by what kind of number it is.

1. **Conformance with eyecite's tests.** `vectors/eyecite-2.7.8`: 231 find, 26 resolve, 21
   annotate, per request kind. eyecite scores 100% by construction, since these are its own
   tests. The heading says conformance, and the provenance is `engine-tests`.
2. **Accuracy on human-checked answers.** Statutes and court rules by kind of law
   (precision, recall, F1 for finding the citation at the right place, and for getting every
   field right), from `bench/statutes.py`; the curated and cap-slugs sets as pass counts.
   This is the only table I'd call accuracy, and it prints its size (93 + 8 + 12 vectors)
   and how many are `verified` against `hand-checked`.
3. **Documented disagreements.** The divergence set (51 find, 43 resolve) as a list linking
   each entry to its evidence. It is not a score for citare: its expected answers are
   citare's own output.
4. **Agreement on real opinions.** The stare.pub sample (1,000 opinions, pinned by sha256
   in `corpora/stare-pub-v2026.10.22.json`) as the primary corpus; eyecite's comparison
   sample as the secondary, labelled as such (D79). Citations found by both, by one engine
   alone, and by both with different fields, broken down by citation type and by the fields
   that differ. The by-type breakdown is new work in `bench/diff.py`; the rest exists.
5. **Judged samples.** For each engine's unique finds on the primary corpus, a stratified
   sample judged as real and correctly parsed, real but misparsed, or not a citation, with
   Wilson intervals, the way #57 did it. This gives an estimated precision of what each
   engine finds alone, and a pooled recall: each engine's share of the real citations any
   engine found. Pooled recall is bounded by what the pool found, and the table says so.
   Every row names its judge (P4).
6. **Speed.** ms/KB, ms per opinion, median, slowest opinion and cold start on the stare.pub
   sample, for both engines on the same runner. Each is the median of several interleaved
   rounds, printed with the lowest and highest round and the machine's load
   ([`timings/README.md`](../../timings/README.md)).

There is no case-citation F1 in the first edition and no corpus-level resolution accuracy.
The page says both are absent and why. They arrive when the corrections file and the judged
samples give the corpus owner-ruled answers (section 3 and phase 3).

### Pinning and reproduction

Each edition has a `manifest.json` with: the citation-bench commit; citare's tag and commit
(the adapter already reports them in the probe reply); eyecite's version, tokenizer and
`PYTHONHASHSEED=0`; each corpus manifest's sha256; the stored eyecite runs' keys from
`baselines/eyecite/MANIFEST.json`; the sha256 of every saved run; and the runner. The
runner block needs more than it records now. `MANIFEST.json` has the platform string, the
machine and the Python version; I'd add the CPU model, core count, memory, and a statement
that each adapter is one process answering one opinion at a time. The page gives the
commands that reproduce every table from a clean checkout (`corpus:fetch`, `corpus:run`,
`report:citare`), and the saved runs are downloadable so a reader can diff them with
`bench/diff.py` without running anything.

### Keeping the numbers honest

- Agreement and accuracy never share a table or a heading. An engine's output is not ground
  truth, eyecite's included (`docs/protocol.md`, "Vector provenance").
- Every number carries the provenance of its answers (`verified`, `hand-checked`,
  `proposed`, `engine-output`, `engine-tests`) and, for judged samples, who judged: an AI
  agent, or the owner. The 301 judgments in #57 are AI-made and unchecked, and the report
  says that in the table, not in a footnote.
- `baselines/citare.known-failures` is printed in full, with its count per edition, so the
  ratchet is visible: 29 today.
- No single headline accuracy figure, and no overall ranking. The report ranks the engines
  within each chart ([report-redesign.md](report-redesign.md)) and never adds the charts up.
  Each chart and table stands on its own denominator, which is printed.
- Speeds are compared only within one runner. PR reports run on GitHub-hosted runners and
  are never set beside the homelab numbers.
- A standing caveats section, kept current: the stare.pub sample is 500 CAP cases and 500
  CourtListener records, not proportional (D83, with the full scan in
  [citation-bench#42](https://github.com/codexpublicus/citation-bench/issues/42) still
  open); the corpus preparation keeps newlines, which undercounts both engines on plain-text
  opinions ([citare#154](https://github.com/codexpublicus/citare/issues/154)); spans of
  HTML input index each engine's own cleaned text and are not compared.

## 2. The misses report

### Unit of entry

An entry is one reproducible pattern, not one occurrence: `See id.;` is a single entry
however many opinions have it. I'd keep them in `misses/register.ndjson`, one entry a line,
with `schema/miss.schema.json`. "Miss" covers four kinds, because a report of false
negatives alone would flatter engines that over-match: `missed` (a real citation not
returned), `spurious` (a non-citation returned), `misparsed` (returned with wrong fields or
span) and `misresolved`.

| Field | Holds |
|---|---|
| `id` | `M-0001`, sequential, never reused |
| `kind` | `missed`, `spurious`, `misparsed`, `misresolved` |
| `title` | the pattern in one line |
| `input` | a minimal text that reproduces it, as a protocol `find` or `resolve` request |
| `expected` | the citations a correct engine returns for `input` |
| `instances` | at least one real occurrence: the opinion's source (as vectors record it: stare.pub address, sha256, offset), the text, and the court and year |
| `prevalence` | where measured: the count, the corpus, the method, and the interval for a sampled estimate |
| `engines` | one block per engine: name, version tested, what it returned, and a status |
| `found_by` | `corpus-diff`, `anchor-diff`, `cross-engine`, `dataset-review`, `user-report`, `vector-failure` |
| `judged_by` | `agent` or `owner`, with the date |
| `vectors` | the citation-bench vector ids that hold it |
| `links` | citare issues and PRs, upstream issues, the divergence entry, corrections |
| `opened`, `history` | the edition it first appeared in, and every status change with its edition |

Status is per engine, since one pattern can be fixed in citare and open in eyecite:

- `open`
- `fixed`: with the engine version and the PR
- `reported-upstream`: with the issue and the date
- `fixed-upstream`: with the upstream release
- `divergence`: citare differs from eyecite on purpose, documented in `docs/divergences.md`
- `wont-fix`: with the reason
- `exception`: no rule can read it; the known instances have corrections (section 3)
- `not-affected`

An entry judged wrong later is marked `withdrawn` with the reason and stays in the file.

### How entries are found

Five feeds, in the order I'd rely on them:

1. **Corpus diffs at each citare release.** The report already computes what citare gained,
   lost and changed against eyecite and against the last release. A stratified sample of
   each bucket gets judged; patterns among the failures become entries. Citations a new
   release loses are the first thing checked.
2. **Diffs against other labelled data.** CourtListener's anchors (#57), CAP's `cites_to`
   ([citation-bench#9](https://github.com/codexpublicus/citation-bench/issues/9)), and the
   review queue of stare.pub's citation dataset (the citations no tier admits).
3. **The full scan** of stare.pub's text
   ([citation-bench#42](https://github.com/codexpublicus/citation-bench/issues/42)).
4. **Failing vectors.** Every line of `citare.known-failures` and
   `eyecite.known-differences` is a miss by definition and gets an entry, grouped by test.
5. **Reader reports.** stare.pub offers only an email address today. I'd add an issue form
   on citation-bench ("An engine got this citation wrong": the text, where it is from, what
   was expected) and, later, a link from stare.pub's reader that prefills it (P12).

### From entry to vector

An entry isn't admitted without a vector. The vector goes in `vectors/misses/` with the
entry's `input` and `expected`, provenance `proposed` until the owner verifies it (the
A106 process), and it is added to the baseline of every engine that fails it. When citare
fixes the pattern, the existing ratchet reports the vector as newly passing, the baseline
line comes off, and the entry's citare status becomes `fixed` with the version. A check in
`mise run check` fails when an entry has no vector, when a `misses` vector has no entry,
or when an entry says `fixed` while its vector is still in that engine's baseline.

Where the fix makes citare differ from eyecite, D22 applies as it does now: the evidence
goes in `docs/divergences.md`, the vector moves to `vectors/divergences/`, and an upstream
issue is drafted. The register adds one thing to that process: the divergence entry and the
miss entry link to each other, so the 17 existing divergences become 17 register entries
with status `divergence` for citare and `open` or `reported-upstream` for eyecite.

### What an edition shows

Each edition publishes the register as it stood, plus a computed `changes.json` against the
previous edition: entries opened, entries fixed (by engine and version), status changes,
withdrawals. The page leads with what changed, then the open entries grouped by kind and
engine, then a **fixed-in-version history**: every entry ever fixed, under the release that
fixed it, with its vector. A running tally (opened, fixed, open, per engine, per edition)
is the record the owner asked for. Entries are never removed from the published register.

### Seeding the first register

#57's findings give about a dozen entries: five from citare#150 to #154; the four patterns
CourtListener's anchors lack; citare's gap on bare-name references (64 matched, 6,578 only
in CourtListener's data); CourtListener's false positives (`(West 2010)` linked to People
v. West); and citare's two spurious full citations (`21 Hill 1`, `2 A. 485`). The 17
divergences and the grouped known failures bring it to roughly 40.

## 3. Corrections

A rule won't always hold. A misprinted volume, an OCR-damaged reporter or a citation the
court itself garbled has one right answer that no pattern produces, and a pattern that did
produce it would be wrong elsewhere. Those need a manual adjustment that is recorded,
applied, and checked.

### What exists already

Four mechanisms correct things by hand today, each at a different layer:

- **The source-errata register** (D139, D140), kept in the private repository that builds
  stare.pub's data: about 33,600 entries, one NDJSON line each, for errors in CAP's and
  CourtListener's records (a misfiled citation, a wrong court, a page typo). Its id is
  `<source>:<kind>:<subject>`; a build refreshes the fields it owns and never touches the
  reviewed ones; entries keep `first_seen` only, with a list of ids per build. It describes
  an error and what the build does about it. The handling itself is in the build's code.
- **Corrected readings** (D164, `corrected-readings.json`, in the same repository): rules
  that re-read a CourtListener reporter string the build's checks would drop, each with a
  stated basis that never rests on CourtListener's data alone.
- **Key errata** (D102): exemplar's list of corrections to minted court record keys. It is
  empty so far.
- **citare's local reporter data** (`data/reporters-local.json`, `data/laws-local.json`):
  overrides of reporters-db, where the data build reports an entry reporters-db already
  has, so that an override is dropped once upstream catches up.

None of them covers the output of extraction on a particular stretch of an opinion. The
first three are about records and keys; the fourth changes a rule for every text.

### A new file, linked to the errata register

I'd make extraction corrections a new file with its own schema, not new kinds in the
errata register (P7). The register's entries are about a source's record and are not
applied from the file; a correction is applied from the file, by three consumers (stare's
builds, this bench, the citation dataset), two of which are public while the register is
private. And many corrections won't be source errors at all: a court's own misprint is
faithfully transcribed text. Where a correction does exist because the source text is
damaged, it carries the errata entry's id, and the errata register gets a kind for damaged
text, so that the two lists point at each other without merging.

I'd keep the file in citation-bench, as `corrections/corrections.ndjson` with
`schema/correction.schema.json` (P8). The bench already keys vectors to stare.pub's text
by address, sha256 and offset, and `tools/fetch_stare.py check-vectors` already detects
when that text moves. stare and the dataset export would pin citation-bench by commit, the
way citare's CI does with `.github/citation-bench-ref`.

### The record

| Field | Holds |
|---|---|
| `id` | `C-0001`, sequential, never reused |
| `source` | the opinion, as a vector's `source` names it: `cap` with slug, volume, page and case, or `cl` with its ref; the sha256 of the case's JSON when the correction was ruled |
| `span` | `[start, end)` in code points over the opinion text the vectors index |
| `text`, `text_sha256` | the text at `span` with a fixed window either side, and its hash |
| `op` | `add`, `remove` or `replace` |
| `expected` | the citations that are right for the span, in `citation.schema.json` form (empty for `remove`) |
| `engine_output` | what citare returned when the correction was ruled, with the version |
| `class` | `awaiting-rule` or `permanent` |
| `reason` | `misprint`, `ocr-damage`, `garbled-source`, `ambiguous-without-context`, `rule-gap` |
| `issue` | the citare issue; required for `awaiting-rule` |
| `miss` | the misses-register entry |
| `errata` | the source-errata id, where the text itself is damaged |
| `evidence` | what shows the right answer: the scan, the cited case's record, the reporter |
| `ruled` | the owner's ruling and its date |
| `status` | `proposed`, `active`, `stale`, `retired` |
| `retired` | once retired: the date, the citare version and commit that made it redundant, the issue or PR, and the vector id |

Only the owner's ruling makes a correction `active`. An agent can draft one as `proposed`,
and a proposed correction is applied nowhere. That follows the existing rule that ground
truth is a curated label the owner has verified or ruled on (D60, D87's tier 0).

### How it goes stale, visibly

Three checks run in the bench's `check` task and in each consuming build:

1. **The text moved.** If the hash of the text at `span` no longer matches, the correction
   is `stale` and is not applied; the build fails, or flags it in the build report (P10).
   If the same text is found once elsewhere in the opinion, the check proposes the new
   span in its output for a person to accept; it never re-anchors on its own.
2. **citare caught up.** If citare's output over the span equals `expected`, the
   correction is redundant. For `awaiting-rule` that is the intended end: it is retired.
   For `permanent` it is a surprise worth a look, since a rule now reads text that was
   judged unreadable by rule.
3. **citare changed underneath it.** If citare's output over the span is neither
   `engine_output` nor `expected`, a `replace` or `remove` may no longer mean what was
   ruled, and the correction is flagged for review before it is applied again.

### Retiring without forgetting

The file is append-only in history. A retired correction keeps its line, with status
`retired` and the `retired` block filled in; nothing is deleted, and an id is never
reused. Retiring also requires a vector: the correction's text as the input and its
`expected` as the answer, in `vectors/corrections/`, verified by the ruling that made the
correction, with `source.correction` naming the id. From then on a citare regression on
that text fails the bench and citare's CI ratchet, where before the correction would have
hidden it on stare.pub and after retirement nothing would have caught it. The `check` task
fails if a correction is `retired` with no vector, if the vector's input or expected
differs from the correction's, or if a line present at the previous edition's tag is gone
or has a changed id.

The log is the source of truth; the vector is generated from it. The log records what was
ruled, when, on what evidence and what retired it. The vector is the enforcement, written
by a tool from the log's `text` and `expected`. If the two disagree the vector is
regenerated, and a change to the expected answer is a new ruling recorded on the
correction. I'd generate the vector when a correction becomes `active`, not only at
retirement: an active correction's vector sits in `citare.known-failures`, and the ratchet
reporting it as newly passing is the same signal as redundancy check 2, arriving in
citare's own CI.

### Where corrections are applied and used

- **stare's builds.** After citare finds citations and before resolution, so that short
  forms resolve against the corrected full citation. stare.pub's reader runs citare in the
  browser, so the corrections for a case have to reach the client as static data; how
  (a per-case file, or a field in an existing one) is stare's design and I'd settle it in
  phase 3 (P11).
- **The bench.** Engines are scored without corrections; the bench measures engines.
  Corrections are answers: each one is an owner-ruled vector, and they are the start of
  the corpus-level ground truth the results report lacks.
- **The citation dataset.** Each active or retired correction is a `curated` label, which
  the tier rules already place in tier 0.

### Relationship to the misses report

A miss is a pattern and belongs to the engines. A correction is one occurrence and belongs
to the text. An `awaiting-rule` correction always links a miss, and patches stare.pub
while the miss is open. A miss whose status is `exception` must have corrections for its
known instances. When many corrections share one miss, that is the evidence a rule is
warranted after all. Each edition of the misses report prints the corrections' counts
(active by class, proposed, stale) and lists corrections retired since the last edition
inside the fixed-in-version history, under the citare release that made each redundant,
beside the misses that release fixed.

## 4. Cadence, versioning and approval

The schemas (`miss`, `correction`, the results summary) take a SemVer `schema_version`,
since consumers pin them (the precedent is D92's record format). Editions are snapshots
and take CalVer, `vYYYY.MM.DD[.N]`. One edition holds the results, the misses register,
the corrections file and the changes since the last edition (P1), since a miss fixed in a
release and the numbers that moved because of it are the same event.

Every citare release already builds the report. I'd have the same trigger, and a bump of
the pinned eyecite version, open a draft edition as a pull request on citation-bench:
`editions/<version>/` with the manifest, the results, the register snapshot, the
corrections snapshot, `changes.json` and the rendered pages. The owner publishes by
merging it, or closes it to skip that release (P2). citare released seven times between 2026-10-17 and 2026-10-26 and once
in November. Most patch releases would be skipped; a tagged edition per minor release or per
month is the likely rhythm.

Automated: the runs, the report, the register and corrections checks, the changes diff,
the draft pull request, a preview of the pages. Owner-approved, each time: merging an
edition; verifying a vector; ruling a correction; clearing an entry that names another
project's tool; filing anything upstream (the owner posts those himself, D88); any upload
to data.stare.pub or Hugging Face (D92).

## 5. Where it's published, and in what form

The surfaces that exist:

- **codexpublicus.org.** One static page in an assets-only Cloudflare Worker, deployed by
  `wrangler deploy` on every push to `main`. It already introduces citation-bench.
- **stare.pub.** An Astro site on a Worker. Production deploys only by merging stare's
  release pull request. It is a case-law reader, with About, Data and self-hosting pages.
- **data.stare.pub.** An R2 bucket. Datasets live at immutable
  `datasets/<name>/v<version>/` paths with a `latest.json` pointer; `stare-citations`
  v2026.10.24 is there and on Hugging Face under the `codexpublicus` org. Uploads run by
  hand on the owner's go.
- **GitHub releases.** citare's carry the benchmark report and runs. citation-bench has no
  tags or releases yet.

The home is already ruled in outline: a neutral benchmark page at bench.codexpublicus.org
or codexpublicus.org/bench/, naming engines only once they are public
([citation-bench#21](https://github.com/codexpublicus/citation-bench/issues/21)). I'd take
bench.codexpublicus.org as its own assets-only Worker, built from citation-bench (P5).
The edition directories in git are the canonical record; the site is a static rendering of
them, generated by a small script here, with its own stylesheet and the shared
footer. Deploying on merge of an edition pull request makes the owner's merge the publish
step.

Formats per edition: the pages (the report, details, errors, corrections, changes); `results.json`,
`misses.ndjson`, `corrections.ndjson`, `changes.json`, `manifest.json` at stable URLs
under `/editions/<version>/` with a `latest.json`; the saved runs and judged samples as
assets of a GitHub release on citation-bench tagged with the edition. I wouldn't make the
register a dataset of its own in the first editions. Corrections reach the citation
dataset through its tier 0 on that dataset's next release (P6).

Licensing and attribution facts the decision needs (P9):

- citation-bench's code, schemas and protocol are under PolyForm Shield 1.0.0. The vectors
  exported from eyecite's tests keep BSD 2-Clause, © Free Law Project (`NOTICE`).
- Entries and corrections quote opinion text. CAP's case files are CC0 1.0. CourtListener
  records carry the Public Domain Mark 1.0 and credit CourtListener (Free Law Project).
  #57's excerpts come from CourtListener's bulk export of 2026-09-30.
- Entries quote engine output: citare's, and eyecite's (BSD 2-Clause software).
- stare.pub's citation dataset publishes its labels as CC BY-NC-ND 4.0 (D93), and the key
  ledger and its errata are BY-NC-ND "for now" (D127).
- The register entries, the judgments, the corrections and the report text are new data
  the project creates, and no terms are stated for them yet.

## 6. Fairness to eyecite and CourtListener

The reports name another project's misses in public. citare exists because eyecite does:
eyecite is the reference engine, its tests are the conformance tier, and its reporters-db
and courts-db are the data both engines read. The report names who makes each engine at the
top, and has the acknowledgement below the charts.

What I'd hold the reports to:

- **Upstream first.** An entry that says eyecite or CourtListener gets something wrong is
  not published until an upstream issue exists and is linked (P13). That makes the 16
  unfiled drafts the gate on the first edition's eyecite entries; the owner files them,
  in batches, and each draft already has a repro. CourtListener's data errors go the way
  D139 planned for the errata register: reported in batches.
- **Reproducible or absent.** Every entry has an input a reader can paste and the exact
  version tested. A claim without a repro isn't an entry.
- **Version-pinned wording.** "eyecite 2.7.8 returns no citation for this input", never
  "eyecite can't". The weekly check that already opens an issue when PyPI has a newer
  eyecite also re-runs every entry, and an upstream fix is recorded as `fixed-upstream`
  with the release, as promptly and as visibly as a citare fix.
- **The same treatment for citare.** citare's misses are listed in the same format, first,
  with its known failures in full. Where the other side is ahead the report says so in the
  same table: CourtListener's data has thousands of bare-name references citare doesn't
  find.
- **eyecite is not CourtListener's data.** A missing anchor is not an eyecite miss: the
  anchors come from whichever eyecite annotated the opinion, and CourtListener keeps a
  short cite or supra only when it resolves. #57 draws that line and the report keeps it.
- **Owner-checked before naming.** An agent's judgment can open an entry about citare.
  An entry about another project's tool is published only after the owner has checked it
  (P4).
- **A way to answer.** Each entry links its upstream thread, and the page says where to
  dispute an entry (an issue on citation-bench). A disputed entry is marked as disputed
  while it is open.

## 7. Phasing

**Phase 0: land what is in flight.** #57 and
[citation-bench#56](https://github.com/codexpublicus/citation-bench/pull/56) are merged. What
remains is the owner's spot-check of #57's judgments (P14) and filing the first batch of
upstream issues.

**Phase 1: the first edition.** The smallest one worth publishing:

- Results: tables 1, 2, 3, 4 and 6 for citare's current release and eyecite 2.7.8, from
  the existing `report:citare` output, with the manifest, the hardware block and the
  caveats. Table 5 carries #57's judged sample only if P14 clears it.
- Misses: the register seeded from #57, the divergences and the known failures, each with
  a vector; entries naming eyecite or CourtListener included only where an upstream issue
  is filed.
- Corrections: the schema and the checks, with an empty file.
- A single static page per report at the chosen home, and the JSON beside it.

New code for phase 1: the two schemas; the register and corrections checks; the changes
diff; an edition builder that assembles `editions/<version>/` from `reports/citare/`; the
static renderer; the runner's hardware in the run metadata. Everything else exists.

**Phase 2: the loop.** Draft editions opened automatically on each citare release; the
by-type agreement breakdown; judged samples of the release diffs feeding the register;
the issue form; the fixed-in-version history as editions accumulate; eyecite re-runs on
each eyecite release.

**Phase 3: corrections in use.** The first owner-ruled corrections; stare applying them
after citare; the dataset export taking them as tier-0 labels; pooled recall and
case-citation precision in the results report from the judged and ruled answers;
resolution accuracy on the same text.

**Phase 4: wider.** The full scan (#42); CAP `cites_to` as a feed (#9); the reader's
report link; other engines by adapter; a dataset release of the register if P6 goes that
way.

## 8. Decisions

**Ruled 2026-12-29:** go ahead with the first edition on the recommendations below, at
bench.codexpublicus.org (P5). P11 is decided in phase 3, as
recommended.

**Ruled 2026-12-31:** the report, the register, the judgments and the corrections are
CC BY-NC-ND 4.0 (P9). The full register stays in this repository as a working file; the site
and the edition files hold back what isn't reported upstream (P13). A second agent's check of
88 of the 301 CourtListener judgments, the 30 on the sheet among them, stands in for the
owner's (P14): the counts are published and labelled as judged by AI agents.

Each decision is kept as it was put, with its options and the recommendation.

**P1. One edition or two?** (a) One CalVer edition holding results, misses and
corrections; (b) the results per citare release and the misses report on its own
schedule. I recommend (a): the misses fixed by a release and the numbers that moved are
read together, and one manifest pins both.

**P2. What triggers an edition?** (a) Every citare release opens a draft the owner merges
or closes; (b) a monthly schedule; (c) only by hand. I recommend (a), with the expectation
that most patch releases are closed unpublished and an edition lands about monthly or at
each minor release.

**P3. Which eyecite tokenizer is timed?** (a) `AhocorasickTokenizer` only, as now, stated
on the page; (b) both it and the Hyperscan tokenizer, each in its own row. I recommend
(b): publishing a speed ratio against the slower of eyecite's two tokenizers, without the
other beside it, is the first objection a reader from Free Law Project would raise.

**P4. Who has to judge before a number or an entry is published?** (a) AI-judged samples
are published, labelled as such, for every engine; (b) AI-judged is enough for claims
about citare, and anything about another project's tool needs the owner's check of the
entry or of a stated share of the sample; (c) nothing AI-judged is published. I recommend
(b), with the share for samples set at 10% and the owner's disagreements published with
the sample.

**P5. Where does it live?** (a) bench.codexpublicus.org, its own static Worker built from
citation-bench; (b) codexpublicus.org/bench/, built into the umbrella site; (c) a section
of stare.pub. I recommend (a): it deploys from the public repository that holds the
editions, on the owner's merge, and it keeps the benchmark apart from both citare and
stare.pub, which the ruling on citation-bench#21 asked for.

**P6. Is the register also a dataset?** (a) Files on the bench site and GitHub releases
only, with corrections reaching the citation dataset through tier 0; (b) also a
`data.stare.pub/datasets/` release mirrored to Hugging Face. I recommend (a) until the
register has a few hundred entries.

**P7. Corrections: a new file, or new kinds in the source-errata register?** (a) A new
file with its own schema, cross-linked to errata entries where the source text is
damaged; (b) an extension of the errata register. I recommend (a), for the reasons in
section 3: a different subject, applied from the file, and needed by public consumers
while the register is private.

**P8. Where does the corrections file live?** (a) citation-bench, pinned by commit from
stare and the dataset export; (b) the private data-build repository beside the errata
register, exported to the bench; (c) a repository of its own. I recommend (a).

**P9. What terms do the register, the judgments, the corrections and the report text
carry?** The facts are in section 5. The options I can see are the repository's PolyForm
Shield, CC BY-NC-ND as for the citation dataset's labels, or something more permissive
for corrections so that other projects can apply them. No recommendation; this is the
owner's call.

**P10. What does a stale correction do to a build?** (a) Fail the build; (b) skip the
correction, flag it in the build report and fail only the bench's `check`. I recommend
(b) for stare.pub's builds, since a text change upstream shouldn't block a release, and
(a) in citation-bench, where it blocks the next edition until someone looks.

**P11. How do corrections reach stare.pub's reader?** (a) Applied in the browser from a
small static file per affected case; (b) deferred until the reader's citations are
precomputed at build time, if that is planned. I recommend deciding this in phase 3 with
stare's design in hand; it doesn't block the file, the checks or the bench's use.

**P12. How do readers report a miss?** (a) An issue form on citation-bench now, and a
prefilled link from stare.pub's reader in phase 4; (b) the form only; (c) email only, as
today. I recommend (a).

**P13. Is an upstream issue required before naming eyecite's or CourtListener's miss?**
(a) Yes, a hard gate per entry; (b) publish with a "not yet reported" label and file
later; (c) a gate with a deadline, publishing unreported entries after 30 days. I
recommend (a). It ties the first edition's eyecite entries to how many of the 16 drafts
are filed, which is the right pressure.

**P14. What happens to #57's judgments?** (a) Merge as written, labelled AI-judged, and
publish only citare-side findings from it until the owner has spot-checked a share; (b)
hold the merge until the owner has checked a sample; (c) re-judge all 301 by hand. I
recommend (a), with a 30-judgment check covering every CourtListener-only stratum before
its CourtListener-side numbers are published.

**P15. Is an entry a pattern or an occurrence?** (a) A pattern, with instances and a
prevalence estimate, and occurrences handled as corrections; (b) every occurrence its own
entry. I recommend (a): #57 alone has 31,818 citare-only finds, and the report has to be
readable.

**P16. Are corrections' vectors generated at activation or at retirement?** (a) At
activation, sitting in `citare.known-failures` until citare catches up; (b) only when the
correction is retired. Retirement requires the vector either way. I recommend (a): the
ratchet then reports redundancy from citare's own CI, and the vector exists before anyone
has to remember to write it.
