# Report redesign

Status: waiting for approval, 2026-12-31. Size: one pull request.

bench.codexpublicus.org opens on a list of editions, and the results sit two clicks away in long
tables between paragraphs. More engines are coming, and the tables are written for two.

## What changes

One page of small bar charts, about one screen with two engines, with every engine ranked in every
chart. It's the first thing a visitor sees.

```
Citation engine benchmark          1,000 opinions  22,091 citations  2 engines  7 rounds  2026.12.31
Engines     Speed (lower is better)
  citare      Per KB          Slowest opinion   Start-up
  eyecite   Found in opinions (share of what any engine found; unchecked)
Overlap       All types       Full case         Statute          Id.
  [=====|]    Short case      Supra             Name only        Journal
Failed      Known answers (share right)
  0 / 2       State statute   Court rule        Other law        eyecite's tests
citare is made by this project... Accuracy on real opinions isn't measured yet.   Details   Errors
```

### Pages

| Address | Now | After |
|---|---|---|
| `/` | List of editions | The newest published edition's report, then the list of editions |
| `/editions/<v>/` | What was run | That edition's report |
| `/editions/<v>/results.html` | Results | "Details": the same tables, with "What was run" and the data files moved here |
| Misses, corrections, changes | | The same content in the new type and colors |

Every address that works today keeps working, and so do the JSON files. No published edition's data
changes; its pages are rendered again from the same files.

### The numbers

- **Speed:** medians, one bar per engine and setup, so eyecite has two. Hovering shows the lowest and
  highest round.
- **Found in opinions:** for each type, the citations an engine found divided by the citations any
  engine found, on the primary corpus. Bare section signs are left out and the page says so. It's
  unchecked, so a wrong find counts and a new engine can move every other engine's share. The page
  never calls it accuracy or recall.
- **Known answers:** state statutes, court rules, the other three kinds together (9 vectors), and
  eyecite's own 278 tests. The heading says the first three favor citare and the last is eyecite's own.
- **Overlap:** one split bar for two engines, a grid of pairs from three on.
- A share under 100% never rounds up to 100%.

### More engines

- Every chart takes any number of engines, up to eight. Each engine has a fixed color, set by name, so
  a new one never recolors the others. The colors are checked for color blindness in light and dark,
  and every bar is also labelled by name.
- `results.json` counts agreement for one pair. The report can work out what any engine found from
  that with two engines, but not with three. The third engine's pull request has to add per-engine and
  any-engine counts to `results.json`; the report reads them when they're there. I'd leave writing them
  to that pull request, and test the page here with a made-up six-engine edition that is never published.

### How it's built

- `bench/render.py` writes the charts as inline SVG with widths as attributes. The site's rules stay as
  they are: no scripts, no inline styles, nothing loaded from another host.
- Pointing at an engine in the list dims the others in every chart, in CSS alone. Everything can be
  read without it.
- The type is Source Sans 3, served from `site/fonts` with its license, on every page.
- On a phone the charts stack in one column and the engine list comes first.
- Each chart has a text equivalent for screen readers, and the full tables are on Details.

## Not in this change

New measurements, a new engine, a single overall score, sorting controls, and any change to a published
edition's data.

## Approaches

I drew six designs with this edition's numbers.

1. **A written report or an error browser.** Rejected: too much reading, and built around two engines.
2. **One table row per engine.** It takes new engines easily, but comparing one test means reading down
   a column of numbers.
3. **A shaded grid, tests by engines.** Compact, but the columns get tight past six engines.
4. **Small ranked bar charts, tightened to four across (chosen).** Each test shows its own ranking. An
   engine's results are spread over the charts, which the fixed colors and the highlight answer.

## Checks before merging

- The existing renderer tests pass, including the ones that forbid scripts and inline styles.
- New tests cover each share against `results.json`, the rounding rule, fixed colors, the six-engine
  edition, old addresses, and "accuracy" never describing the unchecked shares.
- I look at the page at desktop and phone width, light and dark, with two and six engines.
- Merging deploys the site, so the owner sees screenshots of the finished pages first.
