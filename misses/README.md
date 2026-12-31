# The misses register

`register.ndjson` lists what the engines get wrong, one pattern a line, in the form
[`schema/miss.schema.json`](../schema/miss.schema.json) sets. "Miss" covers four kinds: a real
citation not returned (`missed`), a non-citation returned (`spurious`), a citation returned
with wrong fields or a wrong span (`misparsed`), and one grouped with the wrong authority or
with none (`misresolved`).

This is the working register. It includes entries about eyecite and CourtListener that
haven't been reported to those projects yet; editions and the site leave those out until they
have.

An entry has a minimal input anyone can paste, the answer a correct engine gives, real
occurrences, and one block per engine with the version tested, what it returned and a status.
`returned` and `correct` are written by running the engine:

```sh
mise run bench:misses citare --write
mise run bench:misses eyecite --write
```

Without `--write` the task compares: it fails when the version the register names answers
differently, and says which entries another version now gets right.

`mise run check` runs `bench/misses.py check`, which fails when:

- an entry doesn't match the schema, or the ids aren't M-0001, M-0002, ... in order;
- an entry's first vector doesn't hold its input and expected answer;
- a vector in `vectors/misses/` has no entry;
- an entry says `fixed` while one of its vectors is still in that engine's baseline;
- a line of `baselines/citare.known-failures` or `baselines/eyecite.known-differences` has no
  entry;
- a status contradicts the recorded answer.

## Adding an entry

Add the vector to `vectors/misses/` (or name one from another set), add the line with the next
id, run both engines with `--write`, and add the vector to the baseline of each engine that
fails it (`bench/run.py --update-known-failures`). Leave `opened` null and `history` empty: the
edition builder fills them in each edition's copy, from the edition before it. Entries stay in
the file. One that turns out wrong gets a `withdrawn` block with the reason.

`judged_by` says who decided that the expected answer is right: `agent` is an AI agent, `owner`
is the project's owner.

## What an edition prints

An edition leaves out any block that says another project's tool or data gets something wrong
until an upstream issue is linked, and leaves out an entry that is only about that tool with it.
Counts marked `held` stay out too. `uv run bench/misses.py list --gate` prints what would be
left out. Entries that name another project's tool also need the owner's check (`judged_by.who`
is `owner`) before anything but a draft edition can be built.
