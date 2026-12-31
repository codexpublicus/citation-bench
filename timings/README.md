# Timings

One file per citare release: citare and eyecite timed side by side on the benchmark runner
by [`bench/timings.py`](../bench/timings.py). An edition's speed table comes from the file
for its release and from nothing else.

The runner is shared and never idle, and two eyecite runs there have differed by 9 to 24%.
One run is not enough to publish. The job does this:

- It times three configurations on the stare.pub sample: citare, eyecite with
  `AhocorasickTokenizer` (its default) and eyecite with `HyperscanTokenizer`.
- A round runs each of them once, one at a time, as one process that answers one opinion at
  a time. There are 7 rounds, and each starts with a different configuration than the one
  before it.
- Before each round it waits up to 90 seconds for the one-minute load average to fall below
  8, half the machine's 16 cores. The average takes 71 seconds to decay from 26, the highest
  recorded there, to 8. If it doesn't fall, the round is timed anyway, marked
  (`load_dropped`) and counted like the others.
- It records the load at the start and end of every run.
- Each adapter is started once before the first round. Installing eyecite's packages isn't
  part of any cold start.

The published number is the median of the rounds, with the lowest and highest beside it.

A file has every round's numbers and the machine, but no answers, only a sha256 of them.
The job fails if citare's answers aren't the ones in its release asset, if
`AhocorasickTokenizer`'s aren't the ones in `baselines/eyecite/`, or if any configuration's
change between rounds. The edition builder checks the same again. Hyperscan's answers have
no stored run to compare with.

## Making one

The job is part of the [eyecite baselines](../.github/workflows/eyecite-baseline.yml)
workflow and runs only on a dispatch from `main`, for 20 to 30 minutes, depending on the load:

```bash
gh workflow run eyecite-baseline.yml --ref main -f timing=true -f citare_tag=v0.7.6
```

Download the result here and commit it. `gh` won't overwrite a file that is already there;
delete an old one first.

```bash
gh run download RUN_ID -n citare-v0.7.6-timings -D timings
uv run bench/timings.py show timings/citare-v0.7.6.json
```

`mise run bench:timing --tag v0.7.6 --citare-path ../citare` runs the same rounds on any
machine. Its file doesn't name a workflow run, and only a draft edition takes it.
