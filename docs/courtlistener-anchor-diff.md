# citare against CourtListener's own citation anchors

I measured how often citare finds a citation that CourtListener's citation data doesn't
have, and the reverse, on eyecite's comparison sample (the ten-percent file, 7,632
opinions, `corpora/courtlistener-10pct.json`). CourtListener's side is the set of
`<span class="citation ...">` anchors it puts in each opinion's `html_with_citations`,
which its own eyecite run generates.

The judgments of the sampled finds below were made by an AI agent reading each
find in its surrounding text, not by a person. On 2026-12-31 a second agent judged 88 of
the 301 again, without seeing the first answers and with the full opinions, most of them from
stare.pub: every id. and supra, and the rest of the 30 in
[`data/cl-anchor-diff/owner-check.md`](../data/cl-anchor-diff/owner-check.md). 22 came out
differently, all of them id. Each of the 22 was then read again in its opinion, also by an agent, and changed
([Second check](#second-check)). The other 213 have been judged once. Every judgment is in
[`data/cl-anchor-diff/judgments.jsonl`](../data/cl-anchor-diff/judgments.jsonl) with its
context and, where it isn't a plain "correct", a note, so they can be spot-checked.

## Sources

- **CourtListener's anchors.** The sample's CSV has no `html_with_citations` column, so I
  took it from CourtListener's 2026-09-30 bulk export (`opinions-2026-09-30.csv.bz2`).
  `tools/extract_cl_opinions.py` streamed the 10.5 million opinion records once and kept the
  sample's ids.
  7,579 of the 7,632 opinions are in that export; the other 53 are gone from it (deleted or
  merged since the sample was drawn). Five of the 7,579 have no `html_with_citations`. I
  didn't use the CourtListener API. The export has no opinions-cited table, so the
  comparison is with the anchors alone.
- **citare.** citare-core 0.7.6 at `3605d09` (citare `main` on 2026-11-30), built with
  `CITARE_PATH=... mise run build-citare`.

## Method

`tools/cl_anchor_diff.py prepare` turns each `html_with_citations` into plain text by
citare's own HTML rules (`clean::html` in `crates/citare-core/src/clean.rs`): text directly
inside `<page-number>` and star-pagination spans is dropped, and a space goes in at block
boundaries, around footnote marks and where any other element opens. Then every run of
whitespace, newlines included, becomes one space, which is what eyecite's `all_whitespace`
step does and what CourtListener runs before it annotates. The anchors are recorded as
spans over that same text, so citare, given the text as `plain` with no clean steps, reports
spans in the same coordinates and no HTML offset mapping is needed. I first tried a simpler
tag stripper and it manufactured differences: it left star-page numbers in the text
(`361 *148 N.E.2d 155`) and glued words to citations where an element opened, and citare
in HTML mode handles both.

`compare` pairs citare's citations with anchors that overlap them, largest overlap first,
one to one. A citation with no partner is citare-only; an anchor with no partner is
CourtListener-only. citare-only and matched finds take citare's citation type. A
CourtListener-only anchor gets its form from its text: no digits means a reference (a bare
case name), and `id.`, `supra`, `at`, statute and journal patterns are recognized.

On this text citare finds 156,976 citations in the 7,574 opinions. On the sample's own
columns, prepared as citation-bench always prepares it, the same build finds 164,085 in all
7,632; the difference is the 58 opinions and the source column (CourtListener builds
`html_with_citations` from its best text, which isn't always the column the sample's
preparation picks).

## What CourtListener anchors

| citare form | both | citare only | CourtListener only |
|---|---:|---:|---:|
| full case | 93,164 | 1,885 | 4 |
| short case | 13,951 | 1,714 | 48 |
| id. | 8,385 | 4,675 | 43 |
| supra | 2,154 | 2,726 | 6 |
| reference (bare case name) | 64 | 26 | 6,578 |
| statute or rule (`full_law`) | 7,313 | 9,112 | 0 |
| journal | 127 | 153 | 0 |
| unknown (a bare `§ 17.15.1` and the like) | 0 | 11,527 | 18 |
| **all** | 125,158 | 31,818 | 6,697 |

The CourtListener-only column sorts anchors by the anchor's own text, and that isn't always
the citation's form. The 4 in the full case row are the anchors whose text reads as a full case
citation. Others are anchors on part of one, filed under the form that part looks like:

| judgment | filed as | anchor text | the full case citation in the opinion |
|---|---|---|---|
| L005 | id. | `id., 210` | `State v. McNally, 34 id., 210` (34 Me. 210) |
| L018 | id. | `Id. 487` | `1 S. & R. 144; 3 Id. 487` (3 Serg. & Rawle 487) |
| L027 | id. | `Id. 386` | `3 East 548; 6 Id. 386` (6 East 386) |
| L028 | id. | `ibid.` | `Thigpen v. Leigh, 93 N.C. 47; Lawrence v. Hester, ibid., 79` (93 N.C. 79) |
| L031 | id. | `id. 317` | `City of Chicago v. Kluever, 257 id. 317` (257 Ill. 317) |
| L044 | reference | `Southern Pacific Railroad` | `People v. Southern Pacific Railroad, 105 California, 576` |
| L089 | unknown | `17 S.E.2` | `17 S.E.2 d 810` |

L100 is the same kind of thing for an annotation: `7 A.L.R.3`, filed as unknown, is the start of
`7 A.L.R.3 d 414`. I found these by reading the 100 judged anchors. All 18 unknown anchors were
judged, but only 30 of the 43 id. anchors and 22 of the 6,578 references were, so there are
likely more in those two rows. All five id. rows are judged misparsed: the anchor drops the
volume, and the four that are linked go to another case.

The anchor classes show what CourtListener attempts. Full case citations are anchored
whether or not CourtListener resolves them (82,210 linked, 5,885 `no-link`, 5,011
`multiple-matches` among the matched ones). Short cites, supras and references are anchored
only when they resolve to a case: every matched one is a linked `citation`, never `no-link`.
Id. is anchored either way (1,252 of the matched 8,385 are `no-link`). Statutes and journals
are anchored as `no-link`, but only those eyecite's laws and journals tables know. A bare
section with no code isn't anchored at all.

So the headline comparison is full case citations, the one form both sides find and anchor
unconditionally. Short cites, supras and references are a fair count of what CourtListener's
data lacks, but not of what its eyecite failed to find, since an unresolved one leaves no
trace.

## Sampling and judging

`sample --seed 20261130` drew 201 citare-only finds and 100 CourtListener-only anchors,
stratified by form and, within a form, by reporter (the 12 most common reporters of full
case citations, 6 for short cites and statutes, 3 for journals, the rest pooled), with
proportional allocation inside each form. Every CourtListener-only full case, supra and
unknown anchor is in the sample. The strata, their populations and allocations are in
[`data/cl-anchor-diff/strata.json`](../data/cl-anchor-diff/strata.json). I judged each find
as a real citation correctly parsed, a real citation misparsed (wrong volume, reporter or
page, or a piece missing), or not a citation. The judgments read the citation as written;
I didn't check volumes and pages against the reporters themselves.

Shares are stratified estimates over a form's strata. The 95% intervals are Wilson intervals
on Kish's effective sample size, which equals the sample size wherever every stratum came
out unanimous. `stats` reproduces them ([`stats.json`](../data/cl-anchor-diff/stats.json)).

### Second check

The first agent judged id. from the text around it and called 43 of the 45 correct. The second
looked for what each id. refers to:

- 11 point at something that isn't legal authority: a complaint, a brief or its appendix, a
  transcript, an agency's filing in the case, a committee's report in the proceeding, an
  agreement, or an earlier part of the same opinion. An id. to one of those is judged "not a
  citation", as a supra to a note in the same opinion already was. 7 are citare's and 4
  CourtListener's.
- 11 are real, and CourtListener links them to the wrong case. In opinion 3375736 four
  footnotes citing Jackson-Shaw are linked to Bannon, a case Jackson-Shaw cited. In opinion
  2427296 the id. is to Conway v. Wilhoit and the link is to Pulido v. Bennett, which Conway
  was quoting.

An id. to a published report outside the case counts as a citation (C175, a National Research
Council report), and so does one to a committee report or an agency order (L029, L030). None of
the 21 supras changed. Both answers, what each find refers to and the evidence are in
[`second-check.jsonl`](../data/cl-anchor-diff/second-check.jsonl).

## Results

citare-only finds:

| form | population | judged | real, parsed correctly | estimated real finds |
|---|---:|---:|---|---:|
| full case | 1,885 | 110 | 98.2% (93.6 to 99.5) | 1,850 (1,764 to 1,875) |
| short case | 1,714 | 29 | 100% (88.3 to 100) | 1,714 (1,514 to 1,714) |
| statute or rule | 9,112 | 25 | 100% (86.7 to 100) | 9,112 (7,898 to 9,112) |
| id. | 4,675 | 15 | 53.3% (29.5 to 75.8) | 2,493 (1,378 to 3,541) |
| supra | 2,726 | 15 | 60% (35.1 to 80.6) | 1,636 (956 to 2,198) |
| journal | 153 | 7 | 100% (64.6 to 100) | 153 (99 to 153) |

None of the 201 was a real citation misparsed; the 15 failures are all "not a citation".

**Headline.** Of citare's 95,049 full case citations, 1,850 (95% interval 1,764 to 1,875)
are real citations that CourtListener's anchors don't have: **19.5 per 1,000** (18.6 to
19.7). Counting short cites too, it's 3,564 of 110,714, or 32.2 per 1,000 (29.6 to 32.4,
from the two forms' bounds added together). Across every judged form, about 17,000 of
citare's 156,976 citations (13,600 to 18,600) are real and absent from CourtListener's
anchors, 108 per 1,000. Most of that is statutes (9,112, which CourtListener anchors only
where eyecite's laws table knows the code) and id. (2,493). The 11,527 bare-section citations aren't judged or counted here.

CourtListener-only anchors:

| form | population | judged | real, parsed correctly | real but misparsed | not a citation |
|---|---:|---:|---:|---:|---:|
| full case | 4 | 4 | 0 | 2 | 2 |
| reference | 6,578 | 22 | 21 | 1 | 0 |
| id. | 43 | 30 | 13 | 13 | 4 |
| short case | 48 | 20 | 20 | 0 | 0 |
| supra | 6 | 6 | 6 | 0 | 0 |
| unknown | 18 | 18 | 9 | 3 | 6 |

Of the four anchors whose text reads as a full case citation, two aren't citations at all and
two are garbled in the source. That isn't the count of full case citations citare misses: seven
more of the 100 judged anchors sit on part of one (the table under
[What CourtListener anchors](#what-courtlistener-anchors)), and citare finds none of the seven.
One of the seven is among the 22 judged references. That stratum has 6,578 anchors, and 1 in 22
of them is anywhere from about 50 to 1,400 (95% Wilson interval), so the sample is too small to
say how many there are. The larger gap
on CourtListener's side is references, which citare's `reference` type barely covers (64
matched, 6,578 missed).

## Patterns in the citare-only finds

- **Reporter abbreviations written with spaces.** 1,000 of the 1,885 citare-only full case
  citations spell the reporter with internal spaces (`L. R. A.`, `N. H.`, `A. L. R.`,
  `B. T. A.`, `R. I.`, `N. J. L.`), against 711 compact. Of all spaced-form full citations
  citare finds, CourtListener lacks 11.5%; of compact ones, 0.8%. The reporters CourtListener
  misses most are the old ones that are usually spaced: L.R.A. (105 of 138 citare finds
  missing), N.H. (105 of 144), N.J.L. (60 of 90), B.T.A. (73 of 119), R.I. (72 of 141),
  A.L.R. (101 of 277). Examples: opinion 1876699, `Peck Bros. & Co. v. Peck Bros. Co.
  (C. C. A.) 113 F. 291, 62 L. R. A. 81`; opinion 2302245, `O'Brien v. Company, 95 N. H. 79,
  81`.
- **The volume inside the italic case name.** In Harvard-sourced opinions the italic element
  often runs to the volume: `<em>United States v. Scurlock, 52</em> F.3d 531` (opinion
  63801), `<em>See E.E.O.C. v. Total Sys. Servs. Inc., 221</em> F.3d 1171` (opinion
  3207813). CourtListener doesn't anchor these; citare does. A rough markup check puts about
  320 of the citare-only full citations, and about 107 short cites, in this shape. These are
  ordinary federal citations, which is why F.2d, S. Ct., U.S. and F.3d show up among the
  citare-only reporters at all (114, 89, 66 and 46 finds, each 1 to 2% of that reporter).
- **The reporter given as id.** Nineteenth-century string cites repeat the reporter as `id.`:
  `Young v. Bradley, 68 id. 553` after `13 Ill. 610` (opinion 6968282), and `Mills v.
  Husson, 140 id. 99; Cochrane v. Schell, Id. 516` (opinion 5220028), where citare reads the
  second as 140 N.Y. 516. 174 of the citare-only full citations have this form.
- **A star page inside the citation.** `266 Ind. 134, 361 *148 N.E.2d 155` (opinion
  2045779): citare drops the star page and finds 361 N.E.2d 155; CourtListener anchors
  nothing. This is rarer (about 10).
- **What citare gets wrong.** Two full case finds are numbers that look like citations: `21
  Hill 1` in a table of patent numbers and dates (opinion 4592091) and `2 A. 485` from a
  record cite, `A.R. 485`, after footnote number 2 (opinion 7241826). The supra failures are
  all internal cross-references, which citare reports as supra citations: `See supra notes
  16-18` (opinion 1834597), `the authorities cited supra` (opinion 1628750), `discussed supra
  at n. 2` (opinion 533636). Six of 15 sampled supras are of this kind, so roughly 40% of
  citare-only supras (19 to 65%) aren't citations. 7 of the 15 sampled id. are the same kind of
  miss: citare reports `Id. ¶¶ 4, 198` (opinion 2377644), which points at the complaint, as a
  citation.

## Patterns in the CourtListener-only anchors

- **References.** CourtListener links a later bare mention of a case name to the case:
  `the Supreme Court requires courts evaluating Bivens causes of action` (opinion 4106467),
  `the Growers have met the three requirements under Lujan` (opinion 213293). All 22 sampled
  are real and 21 are linked to the right case; this is the one form where CourtListener's data has thousands of
  citations citare's output lacks.
- **Id. that citare drops.** By a rough text check, three shapes account for 37 of the 43
  id. anchors citare misses. An id. followed by a semicolon, `See id.; Armstrong v. Benavides, ...` (opinion
  2906123): citare finds `See id. Foo` but not `See id.; Foo`. An id. in parentheses, `(
  Ibid.)` (opinion 2245762): citare finds `Ibid.` but not `(Ibid.)`. And id. between
  footnote numbers, `17 Id. 18 Id. 19 Id.` (opinion 3375736), where citare reads `18 Id. 19`
  as a full case citation (volume 18, reporter Id., page 19) and loses the id. on each side.
- **CourtListener false positives.** Dates and publishers matched as references or linked
  to cases named after them: `725 ILCS 5/122-1(a)(1) (West 2010)` linked to People v. West
  (opinion 4582959), `the August 6, 2012 family court order` linked to Delta Air Lines v.
  August (opinion 4025615), `May 2011` (opinion 2705502). Docket numbers read as full
  citations: `No. 93 LA 11` (opinion 2131580), `2020-026030-CA-01 Div. 30` (opinion 6328098).
  Those are 8 of the 100 sampled anchors; 4 more are id. to a record document.
- **Garbled source text that only CourtListener partly reads.** `1 07 Cal. 629` anchored as
  `07 Cal. 629` (opinion 5448598), `7 A.L.R.3 d 414` anchored as `7 A.L.R.3` (opinion
  2323890), `2007 7 Pursuant ... VT 31` anchored as `7 VT 31` (opinion 4268604). citare finds
  nothing in any of them. I judged these "real but misparsed" on CourtListener's side.

## Line breaks

4,697 of the matched anchors (2,088 of them full case citations) crossed a line break in the
source, mostly in plain-text opinions CourtListener wraps in `<pre>`. citare finds them here
because the text has had all whitespace collapsed. citation-bench's corpus preparation uses
the clean steps `html` and `inline_whitespace`, which keep newlines, and under those citare
doesn't read a citation across a line break: `448 U.S.\n56` gives no citation with
`inline_whitespace` and a full case citation with `all_whitespace`. That is a difference
between how citation-bench and CourtListener prepare text, not something this comparison
counts against either side, but it likely means the `corpus-10pct` runs undercount citare on
plain-text opinions.

## Reproducing

```sh
# extract the sample's opinions from the export (cl10-ids.txt holds the sample's opinion ids)
uv run python tools/extract_cl_opinions.py cl10-ids.txt opinions-2026-09-30.csv.bz2 cl10-opinions.jsonl
# then, with cl10-opinions.jsonl copied to .cache/cl-anchor-diff/
d=.cache/cl-anchor-diff
uv run python tools/cl_anchor_diff.py prepare $d/cl10-opinions.jsonl $d
uv run bench/run.py --adapter target/release/citare-bench-adapter --vectors $d/find.jsonl --save $d/citare.json
uv run python tools/cl_anchor_diff.py compare $d $d/citare.json
uv run python tools/cl_anchor_diff.py sample $d --seed 20261130
uv run python tools/cl_anchor_diff.py stats $d data/cl-anchor-diff/judgments.jsonl
```

The extraction took about 75 minutes on a 32-core Linux machine, bounded by Python's CSV parsing.
